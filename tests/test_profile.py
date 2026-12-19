from cleaner.profile import format_profile, is_missing, profile

ROWS = [
    {"salary": "55000", "country": "USA", "note": "NA", "when": "2021-04-27T11:02:10"},
    {"salary": "1,200", "country": "US", "note": "", "when": "2021-05-01T09:00:00"},
    {"salary": "NA", "country": "USA", "note": "hi", "when": "2021-04-30T00:00:00"},
]


def test_missing_tokens():
    assert is_missing("NA") and is_missing(" n/a ") and is_missing("") and is_missing(None)
    assert not is_missing("Namibia")
    assert not is_missing("NA", naive=True)
    assert is_missing("  ", naive=True)


def test_row_count_and_missing_pct():
    p = profile(ROWS)
    assert p["row_count"] == 3
    assert p["columns"]["note"]["missing"] == 2
    assert p["columns"]["note"]["missing_pct"] == 66.7


def test_naive_profile_misses_text_na():
    assert profile(ROWS, naive=True)["columns"]["note"]["missing"] == 1


def test_numeric_range_ignores_missing_and_commas():
    r = profile(ROWS)["columns"]["salary"]["range"]
    assert (r["min"], r["max"], r["median"]) == (1200.0, 55000.0, 28100.0)


def test_date_range():
    r = profile(ROWS)["columns"]["when"]["range"]
    assert (r["min"], r["max"]) == ("2021-04-27T11:02:10", "2021-05-01T09:00:00")


def test_distinct_and_top():
    c = profile(ROWS)["columns"]["country"]
    assert c["distinct"] == 2
    assert c["top"][0] == ("USA", 2)


def test_format_profile_mentions_every_column():
    text = format_profile(profile(ROWS), "Raw")
    assert text.startswith("Raw: 3 rows")
    assert all(col in text for col in ROWS[0])


def test_empty_dataset():
    assert profile([]) == {"row_count": 0, "columns": {}}
