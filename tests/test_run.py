import csv
import json
from pathlib import Path

from cleaner.__main__ import main

SAMPLE = Path(__file__).parent / "fixtures" / "messy_sample.csv"


def test_full_run_writes_every_output(tmp_path):
    report = main(["--input", str(SAMPLE), "--out", str(tmp_path)])
    assert report["rows_out"] == 8
    with open(tmp_path / "cleaned_survey.csv", newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 8
    assert json.loads((tmp_path / "cleaning_report.json").read_text())["resubmissions_removed"] == 1
    assert (tmp_path / "profile_raw.txt").read_text().startswith("Raw data: 9 rows")
    assert (tmp_path / "profile_clean.txt").read_text().startswith("Cleaned data: 8 rows")
    charts = sorted(p.name for p in (tmp_path / "charts").iterdir())
    assert charts == ["before_after_country.png", "before_after_missing.png", "before_after_salary.png"]
    assert all((tmp_path / "charts" / c).read_bytes().startswith(b"\x89PNG") for c in charts)
