import pytest

from cleaner.clean import clean_text, normalize_band, parse_amount, parse_timestamp


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("  Software  Engineer ", "Software Engineer"), ("NA", None), ("n/a", None), ("", None), (None, None)],
)
def test_clean_text(raw, expected):
    assert clean_text(raw) == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("4/27/2021 11:02:10", "2021-04-27T11:02:10"),
        ("4/27/2021 9:02:10", "2021-04-27T09:02:10"),  # no zero padding on the hour
        ("12/1/2021 23:59:59", "2021-12-01T23:59:59"),
        ("2021-05-03 08:00:00", "2021-05-03T08:00:00"),
        ("27/4/2021 11:02:10", None),  # day first is not this file's format
        ("yesterday", None),
        ("NA", None),
    ],
)
def test_parse_timestamp(raw, expected):
    assert parse_timestamp(raw) == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("55000", 55000),
        ("55,000", 55000),
        (" $55,000.00 ", 55000),
        ("0", 0),
        ("55k", None),
        ("4000/month", None),
        ("NA", None),
        ("-5", None),
    ],
)
def test_parse_amount(raw, expected):
    assert parse_amount(raw) == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("11 - 20 years", "11-20 years"), ("5-7 years", "5-7 years"), ("1 year or less", "1 year or less")],
)
def test_normalize_band(raw, expected):
    assert normalize_band(raw) == expected
