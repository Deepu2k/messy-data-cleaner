"""Getting the raw data, reading and writing CSV. Standard library only."""

import csv
import hashlib
import urllib.request
from pathlib import Path

# Ask a Manager "How much money do you make?" survey, 2021, as published by TidyTuesday
# (2021-05-18). Pinned by checksum so every run cleans exactly the same file.
DATA_URL = (
    "https://raw.githubusercontent.com/rfordatascience/tidytuesday/master/data/2021/2021-05-18/survey.csv"
)
DATA_SHA256 = "d359572d94981a18502f5f5859ea24d4c85c0de553a0a4ee58584b7bad009734"

ROOT = Path(__file__).resolve().parents[2]
RAW_PATH = ROOT / "data" / "raw" / "survey.csv"


class ChecksumMismatch(Exception):
    pass


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def download(path: Path = RAW_PATH, url: str = DATA_URL, expected_sha256: str = DATA_SHA256) -> Path:
    """Download the raw CSV once, and refuse a file that is not the one this project was built on."""
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".part")
        urllib.request.urlretrieve(url, tmp)  # noqa: S310 - fixed https URL
        tmp.replace(path)
    actual = sha256_of(path)
    if actual != expected_sha256:
        raise ChecksumMismatch(
            f"{path} has sha256 {actual}, expected {expected_sha256}. "
            "The upstream file changed; delete it to re-download, and review the cleaning rules."
        )
    return path


def read_rows(path: Path) -> list[dict[str, str]]:
    # newline="" lets the csv module handle line breaks inside quoted answers.
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_rows(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: "" if row.get(k) is None else row[k] for k in fieldnames})
