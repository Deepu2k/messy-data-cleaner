import pytest

from cleaner.countries import compact, normalize_country


def test_compact():
    assert compact("U. S.") == "us"
    assert compact("México") == "mexico"
    assert compact("United  States") == "unitedstates"
    assert compact("Złoty") == "zloty"  # ł does not decompose to l + accent


@pytest.mark.parametrize(
    ("raw", "country", "method"),
    [
        # Real answers from the survey.
        ("United States", "United States", "exact"),
        ("UNITED STATES", "United States", "exact"),
        ("UnitedStates", "United States", "exact"),
        ("U.S.", "United States", "alias"),
        ("U. S", "United States", "alias"),
        ("usa", "United States", "alias"),
        ("U.S.A.", "United States", "alias"),
        ("America", "United States", "alias"),
        ("US of A", "United States", "alias"),
        ("California", "United States", "alias"),
        ("Uniyed states", "United States", "fuzzy"),
        ("Untied States", "United States", "fuzzy"),
        ("United Statesp", "United States", "fuzzy"),
        ("United States of Americas", "United States", "fuzzy"),
        ("🇺🇸", "United States", "flag"),
        ("UK", "United Kingdom", "alias"),
        ("England", "United Kingdom", "alias"),
        ("United Kindom", "United Kingdom", "fuzzy"),
        ("England, UK.", "United Kingdom", "split"),
        ("Wales (United Kingdom)", "United Kingdom", "split"),
        ("UK, remote", "United Kingdom", "split"),
        ("Canadw", "Canada", "fuzzy"),
        ("Csnada", "Canada", "fuzzy"),
        ("Canda", "Canada", "alias"),
        ("Canada, Ottawa, ontario", "Canada", "split"),
        ("Australi", "Australia", "fuzzy"),
        ("Austria", "Austria", "exact"),  # not confused with Australia
        ("México", "Mexico", "exact"),
        ("Brasil", "Brazil", "alias"),
        ("The Netherlands", "Netherlands", "alias"),
        ("NZ", "New Zealand", "alias"),
        ("Luxemburg", "Luxembourg", "fuzzy"),
    ],
)
def test_maps(raw, country, method):
    assert normalize_country(raw) == (country, method)


@pytest.mark.parametrize(
    "raw",
    [
        "I am located in Canada but I work for a company in the US",  # two countries
        "Canada and USA",
        "United States- Puerto Rico",  # parts disagree
        "IS",  # Iceland's code, or a typo of US? Too short to guess.
        "UA",
        "Y",
        "USD",
        "Remote",
        "Global",
        "$2,175.84/year is deducted for benefits",
        "",
        None,
    ],
)
def test_ambiguous_answers_stay_unmapped(raw):
    assert normalize_country(raw) == (None, "unmapped")
