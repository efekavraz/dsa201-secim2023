# Who disappears from the #Seçim2023 roster?

**DSA201 course project · Efe Kavraz**

Removing rows without a usable Twitter profile link changed the political-group composition of the public #Seçim2023 account roster. The group labelled **GELECEK fell from 9.33% to 8.30%** of the roster, while **CHP rose from 16.26% to 17.04%**. Across all 17 source labels, the composition moved by **2.15 percentage points of total variation**. The 95th percentile under uniform removal was **1.14 points**.

## Research question

How much does keeping only records with a usable Twitter profile link change the distribution of political-group labels in the published roster? The working hypothesis was that this filter would shift the distribution more than discarding the same number of roster rows uniformly at random. The project audits the effect of an upstream cleaning decision before a downstream analysis of social media activity.

## What was measured?

The analysis uses the public `TwitterAccountList.csv` from the #Seçim2023 lab's reproduction repository, pinned to commit `15acfc24a56a0d36e4a0b23d1a219611b8e1561b`. The source has 1,574 roster rows. The primary comparison uses the 1,501 rows with a nonblank `Party Short` value, covering 17 source labels, including BAĞIMSIZ. The 73 unlabelled rows are included as a separate category in one sensitivity check.

Each row counts once in the main analysis. Source party codes are used after trimming whitespace. One row combines the short code DSP with the long label “Saadet Partisi”. Because the public file does not resolve this discrepancy, its short code is retained and documented. Reassigning this linked row to the existing SAADET group would combine two equal-direction positive shifts and leave total variation unchanged.

A usable link is a field that can be parsed as a Twitter/X profile URL using its host and a 1–15 character handle. Parsing accepts bare domains and mobile hosts, removes query strings and fragments from the handle, and normalizes handle case. It checks the recorded format. Current account existence, ownership and activity were outside the scope. Among labelled rows, 104 fields were blank after trimming and all nonblank fields were parseable. Of the 1,397 usable links, 232 omitted the URL scheme.

[Source roster](https://github.com/ViralLab/Secim2023_Dataset/blob/15acfc24a56a0d36e4a0b23d1a219611b8e1561b/dataset/TwitterAccountList.csv) · [Dataset DOI](https://doi.org/10.7910/DVN/QJA1ZW) · [Research article](https://doi.org/10.1038/s41598-024-58006-w)

## Results

![Diverging bars showing the change in each label's roster share. GELECEK has the largest loss and CHP has the largest gain.](figures/representation-shifts.png)

| Source label | All labelled rows | Usable links | Original share | Share after filtering | Change |
| --- | ---: | ---: | ---: | ---: | ---: |
| GELECEK | 140 | 116 | 9.33% | 8.30% | −1.02 pp |
| DEVA | 92 | 79 | 6.13% | 5.65% | −0.47 pp |
| ZAFER | 61 | 51 | 4.06% | 3.65% | −0.41 pp |
| AKP | 560 | 531 | 37.31% | 38.01% | +0.70 pp |
| CHP | 244 | 238 | 16.26% | 17.04% | +0.78 pp |

The table shows the five groups with the largest absolute changes. Party share divides each group's count by the total rows in the relevant roster. The overall distance is **total variation**, one-half of the sum of absolute share changes. This expresses the amount of share redistributed across groups and avoids counting the same shift as both a loss and a gain.

### How much shift would random filtering produce?

The benchmark fixes the original group counts and the total of 104 excluded rows. Each draw selects 104 rows uniformly without replacement, implemented as a multivariate hypergeometric draw for the group counts. The median distance across 99,999 draws was **0.77 pp**, and the 95th percentile was **1.14 pp**. Zero draws reached the observed 2.15 pp. The add-one Monte Carlo estimate was **0.00001** (1/100,000), at the resolution of this simulation. This tests the uniform-removal benchmark within the published roster. It gives no evidence about the cause of any individual missing link.

![Histogram of total variation under uniform removal, with the 95th percentile at 1.14 pp and the observed distance at 2.15 pp.](figures/uniform-removal.png)

### Sensitivity to cleaning rules and source version

| Analysis rule | Rows before | Rows retained | Total variation | Largest loss |
| --- | ---: | ---: | ---: | --- |
| Main analysis | 1,501 | 1,397 | 2.15 pp | GELECEK, −1.02 pp |
| One row per recorded handle within each label | 1,395 | 1,291 | 2.20 pp | GELECEK, −1.05 pp |
| Include unlabelled rows as a separate group | 1,574 | 1,470 | 2.12 pp | GELECEK, −1.00 pp |
| Require an explicit HTTP(S) scheme | 1,501 | 1,165 | 12.58 pp | GELECEK, −5.98 pp |
| Harvard Dataverse V8 roster | 1,506 | 1,415 | 2.38 pp | GELECEK, −1.10 pp |

The handle check retains every row with no usable link and removes 106 extra occurrences of the same handle within a source label before calculating baseline shares. Eight handles span multiple labels and are retained under each listed label because the source does not establish which label should take precedence. The largest gain changes from CHP to AKP after within-label deduplication. The strict-URL check shows how a formatting requirement alone can amplify the measured shift.

The lab also distributes a different copy of the roster through Harvard Dataverse. The V8 file has 1,588 total rows and 19 nonblank source labels, including one non-party role label. Applying the same inclusion and parsing rules gave 2.38 pp of total variation versus the reference 95th percentile of 1.06 pp. GELECEK had the largest loss in both copies, while the largest gain in the Dataverse file belonged to AKP (+0.89 pp). The versions share much of their content and this check measures sensitivity to the source version. [Dataverse source file](https://dataverse.harvard.edu/file.xhtml?fileId=6770164)

## Scope and takeaways

The lab curated this roster for research. It may overrepresent some political roles, and some labels contain only one or two records. Percentages refer to this archived file and describe the composition of roster rows. They cannot be interpreted as voting shares, population-wide adoption, which party is more active, or the causes of the missing entries. The uniform-removal benchmark treats rows as exchangeable under its hypothetical rule. Repeated handles and the file's curation process limit inferences about individuals. The sensitivity checks show which conclusions persist under alternatives available in the data.

When this roster supplies the denominator for a downstream comparison, record the counts before and after link filtering and parse schemeless profile links before dropping records.

## Reproduce

Tested with Python 3.12. Run from the repository root:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python src/analyze.py
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`. The first analysis run downloads both pinned CSVs and verifies their SHA-256 hashes. Later runs reuse the verified local copies. No Twitter/X API credentials are needed. The repository contains aggregate outputs.

- [Group metrics CSV](results/group_metrics.csv) includes all 17 source labels, denominators and expected exclusions under uniform removal.
- [Summary JSON](results/summary.json) contains the data audit, sensitivity results and the simulation settings and output.
- [Analysis code](src/analyze.py) and [data loading and normalization](src/roster.py) generate all outputs.

**Citations.** Najafi, A., Mugurtay, N., Zouzou, Y., Demirci, E., Demirkiran, S., Karadeniz, H. A. & Varol, O. (2024). *First public dataset to study 2023 Turkish general election*. Scientific Reports, 14, 8794. [Article](https://doi.org/10.1038/s41598-024-58006-w) · [Najafi et al., #Secim2023 dataset, Harvard Dataverse](https://doi.org/10.7910/DVN/QJA1ZW).
