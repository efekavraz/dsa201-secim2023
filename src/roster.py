"""Fetch the pinned public roster and parse its original account field."""
from hashlib import sha256
from pathlib import Path
import re
from urllib.request import Request, urlopen

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
REVISION = "15acfc24a56a0d36e4a0b23d1a219611b8e1561b"
SOURCE = (
    "https://raw.githubusercontent.com/ViralLab/Secim2023_Dataset/"
    f"{REVISION}/dataset/TwitterAccountList.csv"
)
CHECKSUM = "00979abc6d308c6e8638faa90fdf33c0db7b53edbe5014ec824e47c2e9b4ccce"
DATAVERSE = "https://dataverse.harvard.edu/api/access/datafile/6770164?format=original"
DATAVERSE_CHECKSUM = "ade99287a670daa3c77277496e4525f612e9f8ff9ddb4efe7489c43926c748b5"
RAW = ROOT / "data" / "raw"
ACCOUNT_URL = re.compile(
    r"\A(?:https?://)?(?:(?:www|mobile)\.)?(?:twitter\.com|x\.com)"
    r"/@?([a-z0-9_]{1,15})/?(?:\?[^#]*)?(?:#.*)?\Z",
    re.IGNORECASE | re.ASCII,
)


def verify_source(payload, checksum, filename):
    if sha256(payload).hexdigest() != checksum:
        raise ValueError(f"Source SHA-256 mismatch for {filename}.")


def load_roster(url=SOURCE, checksum=CHECKSUM, filename="TwitterAccountList.csv"):
    cache = RAW / filename
    if cache.exists():
        verify_source(cache.read_bytes(), checksum, filename)
    else:
        request = Request(url, headers={"User-Agent": "DSA201-roster-audit/1.0"})
        with urlopen(request, timeout=45) as response:
            payload = response.read()
        verify_source(payload, checksum, filename)
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_bytes(payload)

    source = pd.read_csv(cache, dtype=str, keep_default_na=False)
    expected = ["Full Name", "Political Party", "Party Short", "Twitter", "Notes"]
    if source.columns.tolist()[:len(expected)] != expected:
        raise ValueError(f"Unexpected columns in source CSV: {source.columns.tolist()}")

    url = source["Twitter"].str.strip()
    return pd.DataFrame({
        "group": source["Party Short"].str.strip(),
        "link_recorded": url.ne(""),
        "has_scheme": url.str.lower().str.startswith(("http://", "https://")),
        "handle": url.str.extract(ACCOUNT_URL, expand=False).str.lower(),
    })
