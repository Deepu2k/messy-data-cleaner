"""Cleaning functions. Each fixes one kind of mess and is tested on its own in tests/.

Standard library only: re, datetime, difflib, collections. No pandas.
"""

import re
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
