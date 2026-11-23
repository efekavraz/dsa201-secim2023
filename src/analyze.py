"""Audit link filtering against the composition of the same source roster."""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from roster import DATAVERSE, DATAVERSE_CHECKSUM, ROOT, load_roster

SEED = 2023
SIMULATIONS = 99_999
POSITIVE = "#17766b"
NEGATIVE = "#aa492d"
INK = "#16263a"
MUTED = "#526278"


def compare_shares(roster, keep):
    """Use the input rows as the denominator before applying the given filter."""
    groups = pd.crosstab(roster["group"], keep).reindex(
        columns=[False, True], fill_value=0
    )
    counts = pd.DataFrame({
        "roster_rows": groups.sum(axis=1),
        "retained_rows": groups[True],
    })
    total = counts["roster_rows"].sum()
    retained = counts["retained_rows"].sum()
    counts["excluded_rows"] = counts["roster_rows"] - counts["retained_rows"]
    counts["retention_pct"] = 100 * counts["retained_rows"] / counts["roster_rows"]
    counts["roster_share_pct"] = 100 * counts["roster_rows"] / total
    counts["retained_share_pct"] = 100 * counts["retained_rows"] / retained
    counts["share_shift_pp"] = counts["retained_share_pct"] - counts["roster_share_pct"]
    counts["expected_excluded_uniform"] = counts["roster_rows"] * (total - retained) / total
    return counts.sort_values("share_shift_pp", ascending=True, kind="stable")


def total_variation(counts):
    """Return total variation between the two compositions in percentage points."""
    return float(counts["share_shift_pp"].abs().sum() / 2)


def uniform_filter_benchmark(counts):
    """Remove the same number of rows uniformly without replacement."""
    sizes = counts["roster_rows"].to_numpy()
    total = int(sizes.sum())
    removed = int(counts["excluded_rows"].sum())
    rng = np.random.default_rng(SEED)
    removed_by_group = rng.multivariate_hypergeometric(sizes, removed, size=SIMULATIONS)
    after = (sizes - removed_by_group) / (total - removed)
    before = sizes / total
    distances = 100 * np.abs(after - before).sum(axis=1) / 2
    observed = total_variation(counts)
    tail_count = int(np.count_nonzero(distances >= observed - 1e-12))
    return distances, {
        "seed": SEED,
        "draws": SIMULATIONS,
        "median_tv_pp": float(np.median(distances)),
        "percentile_95_tv_pp": float(np.quantile(distances, 0.95)),
        "tail_count": tail_count,
        "monte_carlo_p": (tail_count + 1) / (SIMULATIONS + 1),
    }


def shift_plot(counts, directory):
    fig, ax = plt.subplots(figsize=(9, 6.9), layout="constrained")
    labels = [f"{party}  (n={size})" for party, size in counts["roster_rows"].items()]
    shifts = counts["share_shift_pp"].to_numpy()
    y = np.arange(len(shifts))
    ax.barh(y, shifts, color=np.where(shifts >= 0, POSITIVE, NEGATIVE), height=0.64)
    ax.axvline(0, color=INK, linewidth=1)
    ax.set_yticks(y, labels)
    ax.set(xlim=(-1.56, 1.22), xlabel="Share with usable link minus original roster share (pp)")
    ax.grid(axis="x", color="#e2e7eb", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.set_title("Link filtering changes the roster's composition", loc="left", pad=14)
    for position, shift in zip(y, shifts):
        offset = 0.035 if shift >= 0 else -0.035
        value = f"{shift:+.3f}" if abs(shift) < 0.005 else f"{shift:+.2f}"
        ax.text(shift + offset, position, value, va="center",
                ha="left" if shift >= 0 else "right", fontsize=8, color=INK)
    fig.savefig(directory / "representation-shifts.png", dpi=170)
    plt.close(fig)


def benchmark_plot(distances, benchmark, observed, directory):
    fig, ax = plt.subplots(figsize=(8.5, 4.2), layout="constrained")
    ax.hist(distances, bins=40, color="#537caa", alpha=0.85, label="Uniform row removal")
    upper = benchmark["percentile_95_tv_pp"]
    ax.axvline(upper, color=MUTED, linestyle="--", label=f"95th percentile · {upper:.2f} pp")
    ax.axvline(observed, color=NEGATIVE, linewidth=2, label=f"Observed · {observed:.2f} pp")
    ax.legend(frameon=False, loc="upper right", bbox_to_anchor=(0.91, 1), fontsize=9)
    ax.set(xlabel="Total variation in roster composition (pp)", ylabel="Simulations", xlim=(0, None))
    ax.set_title("Observed shift exceeds the uniform-removal benchmark", loc="left", pad=14)
    fig.savefig(directory / "uniform-removal.png", dpi=170)
    plt.close(fig)


def variant_summary(roster, keep):
    counts = compare_shares(roster, keep)
    return {
        "roster_rows": len(roster),
        "retained_rows": int(keep.sum()),
        "tv_pp": total_variation(counts),
        "largest_gain": str(counts.index[-1]),
        "largest_gain_pp": float(counts["share_shift_pp"].iloc[-1]),
        "largest_loss": str(counts.index[0]),
        "largest_loss_pp": float(counts["share_shift_pp"].iloc[0]),
    }


def main():
    roster = load_roster()
    labelled = roster.loc[roster["group"].ne("")].copy()
    linked = labelled["handle"].notna()
    counts = compare_shares(labelled, linked)
    observed = total_variation(counts)
    distances, benchmark = uniform_filter_benchmark(counts)

    duplicate = linked & labelled.duplicated(["group", "handle"])
    unique_within_group = labelled.loc[~duplicate]
    with_unlabelled = roster.assign(group=roster["group"].replace("", "(unlabelled)"))
    dataverse = load_roster(DATAVERSE, DATAVERSE_CHECKSUM, "DataverseV8_6770164.csv")
    dataverse_labelled = dataverse.loc[dataverse["group"].ne("")]
    dataverse_linked = dataverse_labelled["handle"].notna()
    dataverse_counts = compare_shares(dataverse_labelled, dataverse_linked)
    _, dataverse_benchmark = uniform_filter_benchmark(dataverse_counts)
    variants = {
        "main": variant_summary(labelled, linked),
        "unique_within_group": variant_summary(
            unique_within_group, unique_within_group["handle"].notna()
        ),
        "include_unlabelled": variant_summary(with_unlabelled, with_unlabelled["handle"].notna()),
        "require_scheme": variant_summary(labelled, linked & labelled["has_scheme"]),
        "dataverse_v8": variant_summary(dataverse_labelled, dataverse_linked),
    }
    shared_handles = labelled.loc[linked].groupby("handle")["group"].nunique().gt(1)
    summary = {
        "source_rows": len(roster),
        "unlabelled_rows": int(roster["group"].eq("").sum()),
        "groups": len(counts),
        "missing_links": int((~labelled["link_recorded"]).sum()),
        "nonblank_unparseable_links": int((labelled["link_recorded"] & ~linked).sum()),
        "usable_schemeless_links": int((linked & ~labelled["has_scheme"]).sum()),
        "duplicate_link_rows_within_group": int(duplicate.sum()),
        "handles_linked_to_multiple_groups": int(shared_handles.sum()),
        "dataset_variants": variants,
        "uniform_removal_benchmark": benchmark,
        "dataverse_v8": {
            "source_rows": len(dataverse),
            "groups": len(dataverse_counts),
            "uniform_removal_benchmark": dataverse_benchmark,
        },
    }
    results = ROOT / "results"
    figures = ROOT / "figures"
    results.mkdir(exist_ok=True)
    figures.mkdir(exist_ok=True)
    counts.to_csv(results / "group_metrics.csv", float_format="%.6f")
    (results / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
                                          encoding="utf-8")

    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.labelcolor": INK,
        "axes.titlecolor": INK,
        "xtick.color": INK,
        "ytick.color": INK,
    })
    shift_plot(counts, figures)
    benchmark_plot(distances, benchmark, observed, figures)


if __name__ == "__main__":
    main()
