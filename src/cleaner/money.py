"""Currencies, conversion to US dollars, and flags for salaries that cannot be right."""

import re

from cleaner.clean import clean_text
from cleaner.countries import compact

# Federal Reserve G.5A, annual average exchange rates for 2021 (released 2022-01-03).
# The Fed quotes most currencies as units per US dollar, and four (marked) as US dollars per unit.
# https://www.federalreserve.gov/releases/g5a/20220103/
_UNITS_PER_USD = {
    "BRL": 5.3958, "CAD": 1.2533, "CNY": 6.4508, "DKK": 6.2897, "HKD": 7.7727, "INR": 73.9351,
    "JPY": 109.8429, "MYR": 4.1439, "MXN": 20.2844, "NOK": 8.5955, "SGD": 1.3438, "ZAR": 14.7751,
    "KRW": 1144.8911, "SEK": 8.5812, "CHF": 0.9144,
}  # fmt: skip
_USD_PER_UNIT = {"AUD": 0.7515, "EUR": 1.1830, "NZD": 0.7074, "GBP": 1.3764}
USD_PER_UNIT = {"USD": 1.0, **_USD_PER_UNIT, **{k: 1 / v for k, v in _UNITS_PER_USD.items()}}

# Codes people typed in the "other currency" box. Some have no rate above: those salaries get the
# flag "no_fx_rate" instead of a made-up conversion.
KNOWN_CODES = set(USD_PER_UNIT) | {
    "ARS", "BDT", "COP", "CZK", "IDR", "ILS", "KWD", "LKR", "PHP", "PLN", "SAR", "THB", "TRY", "TTD", "TWD",
}  # fmt: skip

# Names and symbols, matched on the compact form (lowercase letters only).
CURRENCY_NAMES = {
    "rupee": "INR", "pesoargentino": "ARS", "argentin": "ARS", "mexicanpeso": "MXN",
    "philippinepeso": "PHP", "czechcrown": "CZK", "zloty": "PLN", "shekel": "ILS", "nis": "ILS",
    "taiwanesedollar": "TWD", "ntd": "TWD", "americandollar": "USD", "usdollar": "USD", "rmb": "CNY",
    "yuan": "CNY", "koreanwon": "KRW", "baht": "THB", "norwegiankrone": "NOK", "danishkrone": "DKK",
    "euro": "EUR", "australian": "AUD", "canadian": "CAD",
}  # fmt: skip
WHOLE_ANSWER = {"rm": "MYR", "br": "BRL", "r": "BRL"}  # "RM", "BR$", "R$"


def parse_currency_text(value: str | None) -> str | None:
    """Find one currency in a free-text answer: 'Dkk', 'BRL (R$)', 'Indian rupees' -> code.

    Returns None when there is no currency, or more than one ('AUD & NZD are not the same...').
    A three-letter code counts only if typed in capitals or as the whole answer, so the English
    word "try" is not read as Turkish lira.
    """
    text = clean_text(value)
    if text is None:
        return None
    found = set()
    key = compact(text)
    if key in WHOLE_ANSWER:
        found.add(WHOLE_ANSWER[key])
    for name, code in CURRENCY_NAMES.items():
        if name in key:
            found.add(code)
    if text.upper() in KNOWN_CODES:
        found.add(text.upper())
    found |= {tok for tok in re.findall(r"\b[A-Z]{3}\b", text) if tok in KNOWN_CODES}
    return found.pop() if len(found) == 1 else None


def resolve_currency(
    currency: str | None, currency_other: str | None, country: str | None
) -> tuple[str | None, str]:
    """Return (ISO code or None, how it was decided)."""
    listed = (clean_text(currency) or "").upper()
    typed = parse_currency_text(currency_other)
    if listed == "OTHER":
        return (typed, "typed") if typed else (None, "unknown")
    if listed == "AUD/NZD":
        if typed in ("AUD", "NZD"):
            return typed, "typed"
        by_country = {"Australia": "AUD", "New Zealand": "NZD"}.get(country or "")
        return (by_country, "from_country") if by_country else (None, "unknown")
    if typed and typed != listed:
        # Picked one currency from the list but typed another: e.g. "USD" with "COP" for a
        # 102,000,000 salary. The typed one is the deliberate answer.
        return typed, "typed_over_listed"
    return (listed, "listed") if listed else (None, "unknown")


def to_usd(amount: int | float | None, code: str | None) -> float | None:
    if amount is None or code not in USD_PER_UNIT:
        return None
    return round(amount * USD_PER_UNIT[code], 2)


# A full-time annual salary below $5,000 was almost certainly typed in thousands ("58" for 58,000)
# or per month; above $2,000,000 it is far outside every job title in the survey. Flagged, not
# deleted: the row's other answers are still useful.
SALARY_MIN_USD = 5_000
SALARY_MAX_USD = 2_000_000


def salary_flag(amount: int | None, code: str | None, usd: float | None) -> str | None:
    if amount is None:
        return "missing"
    if code is None:
        return "unknown_currency"
    if usd is None:
        return "no_fx_rate"
    if usd < SALARY_MIN_USD:
        return "too_low"
    if usd > SALARY_MAX_USD:
        return "too_high"
    return None
