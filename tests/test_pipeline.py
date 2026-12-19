from pathlib import Path

import pytest

from cleaner.data import read_rows
from cleaner.pipeline import CLEAN_COLUMNS, clean_rows

SAMPLE = Path(__file__).parent / "fixtures" / "messy_sample.csv"


@pytest.fixture(scope="module")
def result():
    return clean_rows(read_rows(SAMPLE))


def by_id(rows, response_id):
    return next(r for r in rows if r["response_id"] == response_id)


def test_resubmission_removed(result):
    rows, report = result
    assert (report["rows_in"], report["resubmissions_removed"], report["rows_out"]) == (9, 1, 8)
    assert 2 not in {r["response_id"] for r in rows}  # the second, later copy of row 1


def test_every_column_present(result):
    rows, _ = result
    assert all(list(r) == CLEAN_COLUMNS for r in rows)


def test_row_three(result):
    r = by_id(result[0], 3)
    assert r["submitted_at"] == "2021-04-27T09:15:00"
    assert r["country"] == "United States"
    assert r["annual_salary"] == 120000
    assert r["job_title"] == "Software Engineer"
    assert r["state"] == "California; Oregon" and r["state_count"] == 2
    assert r["years_experience_overall"] == "11-20 years"
    assert r["race"] == "Hispanic, Latino, or Spanish origin, White"  # not split on commas


def test_spelling_unified_across_rows(result):
    assert by_id(result[0], 3)["industry"] == "Computing or Tech"  # 'computing or tech' joins the majority


def test_salary_typed_in_thousands_is_flagged(result):
    r = by_id(result[0], 4)
    assert (r["country"], r["salary_flag"], r["gender"]) == (
        "United States",
        "too_low",
        "Other or prefer not to answer",
    )


def test_other_currency(result):
    r = by_id(result[0], 5)
    assert (r["country"], r["currency"], r["currency_source"]) == ("Denmark", "DKK", "typed")
    assert r["salary_usd"] == pytest.approx(60000 / 6.2897, abs=0.01)


def test_peso_salary_not_counted_as_dollars(result):
    r = by_id(result[0], 6)
    assert (r["currency"], r["salary_usd"], r["salary_flag"]) == ("COP", None, "no_fx_rate")


def test_aud_nzd_resolved_by_country(result):
    r = by_id(result[0], 7)
    assert (r["country"], r["currency"], r["other_comp_usd"]) == ("New Zealand", "NZD", 3537.0)


def test_unmapped_country_kept_for_review(result):
    rows, report = result
    r = by_id(rows, 9)
    assert r["country"] is None
    assert r["country_raw"].startswith("I am located in Canada")
    assert report["unmapped_countries"] == {r["country_raw"]: 1}


def test_report_counts(result):
    _, report = result
    assert report["timestamps_unparsed"] == 0
    assert report["salary_flag"] == {"ok": 6, "too_low": 1, "no_fx_rate": 1}
    assert report["multi_state_rows"] == 1
