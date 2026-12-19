"""The whole run: raw rows in, cleaned rows and a report of every change out."""

from collections import Counter

from cleaner.clean import (
    clean_text,
    find_resubmissions,
    normalize_band,
    normalize_gender,
    parse_amount,
    parse_timestamp,
    split_states,
    unify_spellings,
)
from cleaner.countries import normalize_country
from cleaner.money import resolve_currency, salary_flag, to_usd

CLEAN_COLUMNS = [
    "response_id", "submitted_at", "age_range", "industry", "job_title", "job_title_context",
    "annual_salary", "other_comp", "currency", "currency_source", "salary_usd", "other_comp_usd",
    "salary_flag", "income_context", "country", "country_raw", "country_match", "state", "state_count",
    "city", "years_experience_overall", "years_experience_field", "education", "gender", "race",
]  # fmt: skip

UNIFY_COLUMNS = ("industry", "city", "job_title")


def clean_rows(raw: list[dict[str, str]]) -> tuple[list[dict], dict]:
    """Clean every row. Returns (cleaned rows, report counters)."""
    duplicates = find_resubmissions(raw)
    kept = [(i, r) for i, r in enumerate(raw) if i not in duplicates]
    spellings = {col: unify_spellings([r.get(col) for _, r in kept]) for col in UNIFY_COLUMNS}

    counts = {k: Counter() for k in ("country_match", "currency_source", "salary_flag")}
    unparsed_timestamps = 0
    unmapped_countries: Counter = Counter()

    def unified(row: dict, col: str) -> str | None:
        text = clean_text(row.get(col))
        return spellings[col].get(text, text) if text else None

    cleaned = []
    for i, r in kept:
        submitted = parse_timestamp(r.get("timestamp"))
        unparsed_timestamps += submitted is None
        country, match = normalize_country(r.get("country"))
        if country is None and clean_text(r.get("country")):
            unmapped_countries[r["country"].strip()] += 1
        code, source = resolve_currency(r.get("currency"), r.get("currency_other"), country)
        salary = parse_amount(r.get("annual_salary"))
        other = parse_amount(r.get("other_monetary_comp"))
        usd = to_usd(salary, code)
        flag = salary_flag(salary, code, usd)
        states = split_states(r.get("state"))

        counts["country_match"][match] += 1
        counts["currency_source"][source] += 1
        counts["salary_flag"][flag or "ok"] += 1

        cleaned.append(
            {
                "response_id": i + 1,  # row number in the raw file, so any value can be traced back
                "submitted_at": submitted,
                "age_range": clean_text(r.get("how_old_are_you")),
                "industry": unified(r, "industry"),
                "job_title": unified(r, "job_title"),
                "job_title_context": clean_text(r.get("additional_context_on_job_title")),
                "annual_salary": salary,
                "other_comp": other,
                "currency": code,
                "currency_source": source,
                "salary_usd": usd,
                "other_comp_usd": to_usd(other, code),
                "salary_flag": flag,
                "income_context": clean_text(r.get("additional_context_on_income")),
                "country": country,
                "country_raw": clean_text(r.get("country")),
                "country_match": match,
                "state": "; ".join(states) or None,
                "state_count": len(states),
                "city": unified(r, "city"),
                "years_experience_overall": normalize_band(r.get("overall_years_of_professional_experience")),
                "years_experience_field": normalize_band(r.get("years_of_experience_in_field")),
                "education": clean_text(r.get("highest_level_of_education_completed")),
                "gender": normalize_gender(r.get("gender")),
                "race": clean_text(r.get("race")),
            }
        )

    report = {
        "rows_in": len(raw),
        "resubmissions_removed": len(duplicates),
        "rows_out": len(cleaned),
        "timestamps_unparsed": unparsed_timestamps,
        "country_match": dict(counts["country_match"].most_common()),
        "unmapped_countries": dict(unmapped_countries.most_common()),
        "currency_source": dict(counts["currency_source"].most_common()),
        "salary_flag": dict(counts["salary_flag"].most_common()),
        "multi_state_rows": sum(1 for c in cleaned if c["state_count"] > 1),
    }
    return cleaned, report
