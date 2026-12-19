"""Run everything: python -m cleaner [--input survey.csv] [--out outputs]"""

import argparse
import json
from pathlib import Path

from cleaner.charts import save_charts
from cleaner.data import ROOT, download, read_rows, write_rows
from cleaner.pipeline import CLEAN_COLUMNS, clean_rows
from cleaner.profile import format_profile, profile


def main(argv: list[str] | None = None) -> dict:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input", type=Path, help="raw CSV (default: download the pinned survey file)")
    ap.add_argument("--out", type=Path, default=ROOT / "outputs")
    args = ap.parse_args(argv)

    raw_path = args.input or download()
    raw = read_rows(raw_path)
    print(f"1/4 read {len(raw):,} rows from {raw_path}")

    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    (out / "profile_raw.txt").write_text(format_profile(profile(raw), "Raw data") + "\n")

    cleaned, report = clean_rows(raw)
    kept, dropped = report["rows_out"], report["resubmissions_removed"]
    print(f"2/4 cleaned: {kept:,} rows kept, {dropped} resubmissions removed")

    write_rows(out / "cleaned_survey.csv", cleaned, CLEAN_COLUMNS)
    (out / "profile_clean.txt").write_text(format_profile(profile(cleaned), "Cleaned data") + "\n")
    (out / "cleaning_report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"3/4 wrote cleaned_survey.csv, profile_raw.txt, profile_clean.txt, cleaning_report.json to {out}")

    charts = save_charts(raw, cleaned, out / "charts")
    print(f"4/4 wrote {len(charts)} charts to {out / 'charts'}")
    return report


if __name__ == "__main__":
    main()
