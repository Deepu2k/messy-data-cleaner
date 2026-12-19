"""Cleaning functions. Each fixes one kind of mess and is tested on its own in tests/.

Standard library only: re, datetime, difflib, collections. No pandas.
"""

import re
from collections import Counter, defaultdict
from datetime import datetime

from cleaner.profile import is_missing

# --- Basic values -------------------------------------------------------------------------------


def clean_text(value: str | None) -> str | None:
    """Trim, collapse inner whitespace, and turn "NA" / "n/a" / "" into None."""
    if is_missing(value):
        return None
    return re.sub(r"\s+", " ", str(value)).strip()


def parse_timestamp(value: str | None) -> str | None:
    """'4/27/2021 9:02:10' (US order, no zero padding) -> '2021-04-27T09:02:10'. Garbage -> None."""
    text = clean_text(value)
    if text is None:
        return None
    for fmt in ("%m/%d/%Y %H:%M:%S", "%m/%d/%Y %H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.strptime(text, fmt).isoformat()
        except ValueError:
            continue
    return None


def parse_amount(value: str | None) -> int | None:
    """'55000', '55,000', ' $55,000.00 ' -> 55000. Anything that is not a plain amount -> None.

    Deliberately does not guess at '55k' or '4000/month': those need a person to decide.
    """
    text = clean_text(value)
    if text is None:
        return None
    text = text.replace(",", "").replace("$", "").strip()
    if not re.fullmatch(r"\d+(\.\d+)?", text):
        return None
    return round(float(text))


def normalize_band(value: str | None) -> str | None:
    """Experience bands are spelled '5-7 years' and '11 - 20 years'. Make them all '11-20 years'."""
    text = clean_text(value)
    return None if text is None else re.sub(r"\s*-\s*", "-", text)


# --- Categories ---------------------------------------------------------------------------------

GENDER_ALIASES = {"Prefer not to answer": "Other or prefer not to answer"}


def normalize_gender(value: str | None) -> str | None:
    """The form offered 'Other or prefer not to answer'; one answer says 'Prefer not to answer'."""
    text = clean_text(value)
    return GENDER_ALIASES.get(text, text) if text else None


def split_states(value: str | None) -> list[str]:
    """'Massachusetts, Rhode Island' -> ['Massachusetts', 'Rhode Island'] (people who work in two states).

    Only for states: race answers can't be split on commas, because one option is
    'Hispanic, Latino, or Spanish origin'.
    """
    text = clean_text(value)
    return [] if text is None else [s.strip() for s in text.split(",") if s.strip()]


def _spelling_key(text: str) -> str:
    return re.sub(r"[\s.]+$", "", re.sub(r"\s+", " ", text)).strip().casefold()


def unify_spellings(values: list[str | None]) -> dict[str, str]:
    """Map variants that differ only in case, spacing or a trailing dot to the most common spelling.

    ['Boston', 'boston', 'Boston ', 'BOSTON.'] -> each maps to 'Boston'. Different words are left
    alone: 'NYC' and 'New York' stay separate, because merging those needs a lookup, not a rule.
    """
    groups: dict[str, Counter] = defaultdict(Counter)
    for v in values:
        text = clean_text(v)
        if text:
            groups[_spelling_key(text)][text] += 1
    mapping = {}
    for counts in groups.values():
        best = min(counts.items(), key=lambda kv: (-kv[1], kv[0]))[0]
        for variant in counts:
            mapping[variant] = best
    return mapping


# --- Duplicates ---------------------------------------------------------------------------------


def find_resubmissions(rows: list[dict], *, time_field: str = "timestamp") -> set[int]:
    """Indexes of rows whose every answer repeats an earlier row; only the timestamp differs.

    Someone pressed submit twice, or came back and filled in the form again. Identical answers on
    all 17 questions, free-text job title and city included, are not a coincidence. The earliest
    submission is kept.
    """
    order = sorted(range(len(rows)), key=lambda i: (parse_timestamp(rows[i].get(time_field)) or "", i))
    seen: set[tuple] = set()
    duplicates = set()
    for i in order:
        key = tuple((k, clean_text(v) or "") for k, v in sorted(rows[i].items()) if k != time_field)
        if key in seen:
            duplicates.add(i)
        else:
            seen.add(key)
    return duplicates
