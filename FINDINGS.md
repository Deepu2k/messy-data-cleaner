# The three dirtiest problems

From cleaning the Ask a Manager 2021 salary survey: 26,232 responses, 18 columns.
All numbers come from `python -m cleaner` (see `outputs/cleaning_report.json`).

## 1. Country is free text: 294 answers for 91 countries

People typed their country instead of picking it from a list. "United States" alone appears
77 different ways: `USA`, `U.S.`, `Usa`, `united states`, `UnitedStates`, `U. S`, `America`, a 🇺🇸
emoji, and typos such as `Uniyed states`, `Untied States` and `United Statues`. The UK shows up as
`UK`, `England`, `Scotland`, `England, UK.`, `Wales (United Kingdom)` and `United Kindom`. Some
answers are US states or sentences ("I am located in Canada but I work for a company in the US").

Grouping by country without fixing this would split the US into dozens of small groups.

**Fix** (`src/cleaner/countries.py`): exact names and known aliases first, then answers with parts
("UK, remote") when all the parts agree, then fuzzy matching for typos, but only for answers of six
letters or more, so `US` is never "corrected" to `UK`. Anything still unclear stays blank, and the
original answer is kept in `country_raw`.

**Result:** 294 → 91 countries. 90 rows fixed by fuzzy matching (I checked every one), 33 by their
parts, 47 rows (0.2%) left unmapped on purpose.

## 2. Salaries in the wrong unit or the wrong currency

The `annual_salary` column ranges from 0 to 870,000,000. Three different problems hide in it:

- **Typed in thousands.** 85 salaries are under 1,000, such as a Quality Assurance Lead earning
  "58" and a Chief Data Scientist earning "130". These are almost certainly 58,000 and 130,000, but
  that is a guess, so I flag them (`too_low`) instead of multiplying by 1,000.
- **The wrong currency box.** Six people picked one currency from the list and typed another in the
  "other" box. The 102,000,000 "USD" salary has `COP` typed next to it: Colombian pesos, not
  dollars. A 640,000 "USD" salary is Danish kroner.
- **Big numbers that are fine.** The two largest values, 870,000,000 and 180,000,000, are
  Indonesian rupiah, and the Korean won salaries in the tens of millions are normal pay. They only
  look like errors before conversion, so outlier checks have to come after converting currency.

**Fix** (`src/cleaner/money.py`): read the free-text currency box ("Dkk", "BRL (R$)",
"Indian rupees", "ILS/NIS"), trust it over the list when they disagree, split `AUD/NZD` by country
(354 AUD, 103 NZD), convert to US dollars with the Federal Reserve's 2021 average rates, and flag
salaries under $5,000 or over $2,000,000 instead of deleting the rows.

**Result:** 25,933 salaries usable in 2021 US dollars. 151 flagged: 98 too low, 2 too high, 42 in
currencies the Fed table does not cover (shekels, koruna, pesos and others), 9 with no
identifiable currency.

## 3. Missing values stored as the text "NA"

The file has almost no empty cells. Missing answers are the two-letter text `NA`, plus a few `N/A`,
`None` and `-`. A quick profile that counts empty cells reports these columns as complete:

| column                            | empty cells | really missing |
| --------------------------------- | ----------: | -------------: |
| `currency_other`                  |        0.0% |          99.4% |
| `additional_context_on_income`    |        0.0% |          89.1% |
| `additional_context_on_job_title` |        0.0% |          74.2% |
| `other_monetary_comp`             |        0.0% |          25.9% |
| `state`                           |        0.0% |          17.9% |

Worse, a numeric column holding the text "NA" cannot be summed or averaged without crashing or
silently dropping rows.

**Fix** (`src/cleaner/profile.py` and `clean_text` in `src/cleaner/clean.py`): one definition of
"missing" used by both the profiler and every cleaning function, so blanks are real blanks in the
cleaned file.

## Also fixed

- **148 resubmissions:** rows identical to an earlier one on all 17 answers, including free-text job
  title and city, with only the timestamp different. The earliest is kept.
- **Inconsistent categories:** experience bands written as both `5-7 years` and `11 - 20 years`;
  `Prefer not to answer` next to the offered `Other or prefer not to answer`; industries, cities and
  job titles that differ only in case or spacing (industry: 1,068 → 955 distinct).
- **Dates:** timestamps in US order with no zero padding (`4/27/2021 9:02:10`), converted to ISO 8601
  (`2021-04-27T09:02:10`). All 26,232 parse.
- **Multi-value answers:** 96 people work in more than one state (`Massachusetts, Rhode Island`).
  States are split; race is not, because one of its options contains commas.

## Not fixed

- Job titles stay free text (11,414 distinct). Grouping "Sr. Software Engineer" with "Senior
  Software Engineer" needs a title taxonomy, not string rules.
- Cities with different names for the same place ("NYC", "New York") are not merged.
- Salaries flagged `too_low` are not corrected; whoever uses the data decides.
