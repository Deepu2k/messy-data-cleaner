import pytest

from cleaner.money import parse_currency_text, resolve_currency, salary_flag, to_usd


@pytest.mark.parametrize(
    ("raw", "code"),
    [
        # Real answers from the "other currency" box.
        ("MYR", "MYR"),
        ("Dkk", "DKK"),
        ("Php", "PHP"),
        ("BRL (R$)", "BRL"),
        ("BR$", "BRL"),
        ("RM", "MYR"),
        ("Indian rupees", "INR"),
        ("PLN (Polish zloty)", "PLN"),
        ("Polish Złoty", "PLN"),
        ("ILS/NIS", "ILS"),
        ("NIS (new Israeli shekel)", "ILS"),
        ("Norwegian kroner (NOK)", "NOK"),
        ("RMB (chinese yuan)", "CNY"),
        ("American Dollars", "USD"),
        ("Taiwanese dollars", "TWD"),
        ("THAI  BAHT", "THB"),
        ("AUD Australian", "AUD"),
        ("czech crowns", "CZK"),
        ("COP", "COP"),
    ],
)
def test_parse_currency_text(raw, code):
    assert parse_currency_text(raw) == code


@pytest.mark.parametrize(
    "raw",
    [
        "AUD & NZD are not the same currency...",  # two currencies
        "$76,302.34",
        "Base plus Commission",
        "I try to work overtime",  # "try" is not Turkish lira
        "Rs",  # Indian, Pakistani or Sri Lankan rupee?
        "N/A",
        None,
    ],
)
def test_parse_currency_text_none(raw):
    assert parse_currency_text(raw) is None


@pytest.mark.parametrize(
    ("currency", "other", "country", "expected"),
    [
        ("USD", "NA", "United States", ("USD", "listed")),
        ("Other", "Dkk", "Denmark", ("DKK", "typed")),
        ("Other", "Equity", None, (None, "unknown")),
        ("AUD/NZD", "NA", "New Zealand", ("NZD", "from_country")),
        ("AUD/NZD", "NA", "Australia", ("AUD", "from_country")),
        ("AUD/NZD", "NZD", "Australia", ("NZD", "typed")),
        ("AUD/NZD", "NA", "Canada", (None, "unknown")),
        ("USD", "COP", "Colombia", ("COP", "typed_over_listed")),
        ("USD", "Converted mine into USD for your easyness", None, ("USD", "listed")),
    ],
)
def test_resolve_currency(currency, other, country, expected):
    assert resolve_currency(currency, other, country) == expected


def test_to_usd():
    assert to_usd(100_000, "USD") == 100_000
    assert to_usd(100_000, "GBP") == 137_640  # Fed quotes GBP as dollars per pound
    assert to_usd(100_000, "CAD") == pytest.approx(100_000 / 1.2533, abs=0.01)
    assert to_usd(100_000, "COP") is None  # no rate: never guessed
    assert to_usd(None, "USD") is None


@pytest.mark.parametrize(
    ("amount", "code", "usd", "flag"),
    [
        (58, "USD", 58.0, "too_low"),  # typed in thousands
        (0, "USD", 0.0, "too_low"),
        (3_000_000, "USD", 3_000_000.0, "too_high"),
        (102_000_000, "COP", None, "no_fx_rate"),
        (55_000, None, None, "unknown_currency"),
        (None, "USD", None, "missing"),
        (76_000, "USD", 76_000.0, None),
    ],
)
def test_salary_flag(amount, code, usd, flag):
    assert salary_flag(amount, code, usd) == flag
