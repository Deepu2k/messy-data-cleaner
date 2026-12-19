from cleaner.clean import find_resubmissions, normalize_gender, split_states, unify_spellings


def test_normalize_gender():
    assert normalize_gender("Prefer not to answer") == "Other or prefer not to answer"
    assert normalize_gender("Woman") == "Woman"
    assert normalize_gender("NA") is None


def test_split_states():
    assert split_states("Massachusetts, Rhode Island") == ["Massachusetts", "Rhode Island"]
    assert split_states("California") == ["California"]
    assert split_states("NA") == []


def test_unify_spellings_picks_most_common():
    mapping = unify_spellings(["Boston", "Boston", "boston", "BOSTON.", "Boston ", "NYC", "New York", None])
    assert mapping["boston"] == mapping["BOSTON."] == mapping["Boston"] == "Boston"
    assert mapping["NYC"] == "NYC"  # different words are not merged
    assert mapping["New York"] == "New York"


def test_unify_spellings_tie_is_deterministic():
    assert unify_spellings(["nonprofits", "Nonprofits"])["nonprofits"] == "Nonprofits"


def row(ts, title="Librarian", salary="55000"):
    return {"timestamp": ts, "job_title": title, "annual_salary": salary}


def test_resubmission_keeps_earliest():
    rows = [row("4/27/2021 11:05:00"), row("4/27/2021 11:02:10"), row("4/27/2021 11:03:00", title="Editor")]
    assert find_resubmissions(rows) == {0}  # row 1 is earlier, so row 0 is the repeat


def test_resubmission_ignores_whitespace_and_na_spelling():
    rows = [row("4/27/2021 11:02:10", title="Librarian"), row("4/27/2021 11:09:00", title=" Librarian ")]
    assert find_resubmissions(rows) == {1}


def test_different_answers_are_not_duplicates():
    rows = [row("4/27/2021 11:02:10"), row("4/27/2021 11:02:10", salary="56000")]
    assert find_resubmissions(rows) == set()  # same second, different person
