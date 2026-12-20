# Messy data cleaner

[![CI](https://github.com/Deepu2k/messy-data-cleaner/actions/workflows/ci.yml/badge.svg)](https://github.com/Deepu2k/messy-data-cleaner/actions/workflows/ci.yml)

I wanted to clean a dataset that was messy for real, not a tutorial file with a few planted
nulls. The [Ask a Manager 2021 salary survey](https://www.askamanager.org/) was perfect: 26,232
people typed their job, salary, currency and country into free-text boxes, and it shows.

I cleaned it with plain Python (`csv`, `re`, `datetime`, `difflib`), no pandas, so every fix is
something I wrote and tested myself. matplotlib only draws the charts.

The short version of what I found is in **[FINDINGS.md](FINDINGS.md)**.

![Country: 294 spellings → 91 countries](outputs/charts/before_after_country.png)

## Running it

You need Python 3.10 or newer.

```bash
pip install -e ".[dev]"
python -m cleaner
```

It downloads the survey (and checks it's the exact file I worked with), cleans it, and puts
everything in `outputs/`:

- `cleaned_survey.csv`: the clean data
- `profile_raw.txt` and `profile_clean.txt`: row counts, missing values and ranges, before and after
- `cleaning_report.json`: how many rows each fix touched
- `charts/`: the charts on this page

If you'd rather read along, the notebook [`notebooks/walkthrough.ipynb`](notebooks/walkthrough.ipynb)
goes through the same steps with the output showing.

Tests:

```bash
pytest
```

There are 137, they take about a second, and they don't need the internet.

## Before and after

| | Before | After |
| --- | ---: | ---: |
| Rows | 26,232 | 26,084 (148 duplicate submissions removed) |
| Different country answers | 294 | 91 countries |
| Salaries | 0 to 870,000,000, in a mix of currencies | 5,100 to 1,900,000 in US dollars (flagged rows set aside) |
| Salaries I couldn't trust | not marked | 151 flagged |
| `currency_other` missing | 0% (if you only count empty cells) | 99.4% (once "NA" counts as missing) |
| Dates | `4/27/2021 9:02:10` | `2021-04-27T09:02:10` |

![Salary before and after](outputs/charts/before_after_salary.png)

![Missing values hide as the text NA](outputs/charts/before_after_missing.png)

## How I approached it

Each problem got its own small function and its own tests, so I could change one fix without
breaking the others.

| Problem | Where the fix lives | Tests |
| --- | --- | --- |
| "NA", "N/A" and "-" typed as text | `profile.is_missing`, `clean.clean_text` | `test_profile.py`, `test_basic_values.py` |
| Dates in US order with no zero padding | `clean.parse_timestamp` | `test_basic_values.py` |
| Amounts with commas or dollar signs | `clean.parse_amount` | `test_basic_values.py` |
| "5-7 years" next to "11 - 20 years" | `clean.normalize_band` | `test_basic_values.py` |
| 294 ways of writing 91 countries | `countries.normalize_country` | `test_countries.py` |
| Currencies typed by hand, or picked wrong | `money.parse_currency_text`, `money.resolve_currency` | `test_money.py` |
| Salaries in different currencies | `money.to_usd` | `test_money.py` |
| Salaries typed in thousands, or impossible | `money.salary_flag` | `test_money.py` |
| "Boston" vs "boston" vs "BOSTON." | `clean.unify_spellings` | `test_categories_and_duplicates.py` |
| People listing two states | `clean.split_states` | `test_categories_and_duplicates.py` |
| The same form submitted twice | `clean.find_resubmissions` | `test_categories_and_duplicates.py` |
| Everything together | `pipeline.clean_rows` | `test_pipeline.py`, `test_run.py` |

A few rules I stuck to:

- **When in doubt, flag it.** Someone who wrote "58" as their salary probably meant 58,000, but I
  can't know that, so the row gets flagged instead of changed. Same with countries: "Canada and
  USA" stays blank rather than getting a wrong answer.
- **Keep the original.** Every cleaned row keeps its row number from the raw file, and the
  original country answer is kept next to the cleaned one, so you can always check my work.
- **Don't trust fuzzy matching blindly.** It only runs on answers six letters or longer (so "US"
  never turns into "UK"), and I read through all 90 matches it made.

## What's where

```
src/cleaner/
  data.py        downloading and reading the CSV
  profile.py     the before/after profile
  clean.py       text, dates, amounts, categories, duplicates
  countries.py   country names and the matching rules
  money.py       currencies, conversion to dollars, salary flags
  pipeline.py    runs all the fixes and counts what changed
  charts.py      the charts
  __main__.py    what runs when you type python -m cleaner
notebooks/       the walkthrough (built by scripts/build_notebook.py)
tests/           tests for each fix, plus a full run on a small messy sample file
outputs/         charts, profiles and report from the latest run
```

## Data

The survey is Ask a Manager's 2021 "How much money do you make?", using the copy published by
[TidyTuesday](https://github.com/rfordatascience/tidytuesday) on 2021-05-18. More detail is in
[data/README.md](data/README.md). For currency conversion I used the Federal Reserve's 2021
average exchange rates ([G.5A](https://www.federalreserve.gov/releases/g5a/20220103/)).
