# Data

`python -m cleaner` downloads the raw file to `data/raw/survey.csv` and checks its SHA-256
before using it. Nothing in `data/raw/` is committed.

| | |
| --- | --- |
| Dataset | Ask a Manager "How much money do you make?" salary survey, 2021 |
| Collected by | Alison Green, [Ask a Manager](https://www.askamanager.org/), via a public Google Form |
| File used | TidyTuesday's copy, 2021-05-18: `data/2021/2021-05-18/survey.csv` in [rfordatascience/tidytuesday](https://github.com/rfordatascience/tidytuesday) |
| Size | 26,232 responses, 18 columns, 5.1 MB |
| SHA-256 | `d359572d94981a18502f5f5859ea24d4c85c0de553a0a4ee58584b7bad009734` |

Respondents typed most answers into free-text boxes, which is why the file is messy.
The answers are anonymous self-reports.
