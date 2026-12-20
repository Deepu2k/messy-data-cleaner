# What I found

The Ask a Manager 2021 salary survey has 26,232 responses and 18 columns. Here are the three
worst problems I ran into, what I did about each, and what I left alone. The numbers come from
`python -m cleaner` (see `outputs/cleaning_report.json`).

## 1. Nobody agrees on how to spell their country

The survey let people type their country instead of picking it from a list. The result: 294
different answers for 91 countries.

"United States" alone shows up 77 ways. `USA`, `U.S.`, `usa`, `UnitedStates`, `U. S`, `America`,
a 🇺🇸 emoji, and typos like `Uniyed states`, `Untied States` and `United Statues`. The UK is
`UK`, `England`, `Scotland`, `England, UK.`, `Wales (United Kingdom)`, and `United Kindom`. Some
people wrote a US state, and a few wrote whole sentences, like "I am located in Canada but I work
for a company in the US".

If you grouped salaries by country without fixing this, the US would be split into dozens of
little groups.

What I did (`src/cleaner/countries.py`): first check for exact names and known nicknames
("USA", "England", "Brasil"). Then, for answers like "UK, remote", check whether all the parts
point to the same country. Only after that, use fuzzy matching to catch typos, and only on
answers at least six letters long, because short ones are too risky ("US" is one letter away from
"UK"). Anything still unclear is left blank, and the original answer is kept so nothing is lost.

That brought 294 answers down to 91 countries. Fuzzy matching fixed 90 rows (I checked every one
by hand), splitting fixed 33, and I left 47 rows (0.2%) blank on purpose.

## 2. Salaries in the wrong units or the wrong currency

The salary column goes from 0 to 870,000,000. Three separate things are going on in there:

- **People typing in thousands.** 85 salaries are under 1,000. There's a Quality Assurance Lead
  making "58" a year and a Chief Data Scientist making "130". They almost certainly meant 58,000
  and 130,000, but that's my guess, not something the data tells me. So I flagged these instead of
  multiplying them.
- **Picking the wrong currency.** Six people chose one currency from the list and then typed a
  different one in the "other currency" box. The 102,000,000 "US dollar" salary has `COP` typed
  next to it, so it's Colombian pesos. A 640,000 "US dollar" salary turns out to be Danish kroner.
- **Huge numbers that are actually fine.** The two biggest salaries, 870 million and 180 million,
  are Indonesian rupiah, and the Korean won salaries in the tens of millions are normal pay too.
  They only look wrong before you convert them, which taught me to convert currencies before
  looking for outliers, not after.

What I did (`src/cleaner/money.py`): read whatever people typed in the currency box ("Dkk",
"BRL (R$)", "Indian rupees", "ILS/NIS"), go with the typed currency when it disagrees with the
dropdown, figure out the "AUD/NZD" option from the person's country (354 Australian, 103 New
Zealand), and convert everything to US dollars using the Federal Reserve's 2021 averages. Anything
under $5,000 or over $2,000,000 a year gets flagged, but stays in the file.

In the end, 25,933 salaries can be compared in US dollars. 151 are flagged: 98 too low, 2 too
high, 42 in currencies the Fed table doesn't cover (shekels, koruna, Philippine pesos and a few
others), and 9 where I couldn't tell what currency was meant.

## 3. Missing answers written as "NA"

This one is sneaky. The file has almost no empty cells, because blank answers were saved as the
letters `NA` (plus a few `N/A`, `None` and `-`). So a quick check says these columns are complete
when they're mostly empty:

| Column | Empty cells | Actually missing |
| --- | ---: | ---: |
| `currency_other` | 0.0% | 99.4% |
| `additional_context_on_income` | 0.0% | 89.1% |
| `additional_context_on_job_title` | 0.0% | 74.2% |
| `other_monetary_comp` | 0.0% | 25.9% |
| `state` | 0.0% | 17.9% |

It also breaks the math: you can't add up a column of numbers that has the word "NA" in it.

What I did (`src/cleaner/profile.py`, and `clean_text` in `src/cleaner/clean.py`): one definition
of "missing" that the profile and every cleaning step share, so blanks are real blanks in the
clean file.

## Smaller things I fixed along the way

- **148 duplicate submissions.** Rows that match an earlier row on all 17 answers, free-text job
  title and city included, with only the timestamp different. I kept the first one.
- **Categories written two ways.** Experience shows up as `5-7 years` and `11 - 20 years`. One
  person picked `Prefer not to answer` when the form's option was `Other or prefer not to answer`.
  Industries, cities and job titles that only differed by capital letters or spacing are merged
  (industry went from 1,068 versions to 955).
- **Dates.** Timestamps like `4/27/2021 9:02:10` are now `2021-04-27T09:02:10`. All 26,232 parsed.
- **More than one state.** 96 people listed several states (`Massachusetts, Rhode Island`), so I
  split those. I didn't split the race column, because one of its options has commas in its name.

## What I didn't fix

- Job titles are still free text: 11,414 different ones. Matching "Sr. Software Engineer" with
  "Senior Software Engineer" needs a proper list of job titles, not a few string rules.
- Cities with different names for the same place, like "NYC" and "New York", are still separate.
- Salaries I flagged as too low are left as they are. Whoever uses the data can decide what to do
  with them.
