"""Write notebooks/walkthrough.ipynb from the cells below, then execute it in place.

    python scripts/build_notebook.py

Kept as a script so the notebook's source is reviewable in a normal diff.
"""

import subprocess
import sys
from pathlib import Path

import nbformat as nbf

ROOT = Path(__file__).resolve().parent.parent
md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell

cells = [
    md(
        "# Cleaning a messy salary survey in pure Python\n\n"
        "The [Ask a Manager 2021 salary survey](https://www.askamanager.org/) asked people to type "
        "most answers into free-text boxes. This notebook profiles the raw file, shows what is wrong "
        "with it, cleans it with the functions in `src/cleaner/` (standard library only: `csv`, `re`, "
        "`datetime`, `difflib`; no pandas), and compares before and after.\n\n"
        "Run it top to bottom. It downloads the raw file on first run and checks its SHA-256."
    ),
    code(
        "import sys\n"
        "from collections import Counter\n"
        "from pathlib import Path\n\n"
        "ROOT = next(p for p in [Path.cwd(), *Path.cwd().parents] if (p / 'pyproject.toml').exists())\n"
        "sys.path.insert(0, str(ROOT / 'src'))\n\n"
        "from cleaner.data import download, read_rows\n"
        "from cleaner.profile import profile, format_profile\n"
        "from cleaner.pipeline import clean_rows\n"
        "from cleaner.charts import save_charts\n\n"
        "raw = read_rows(download())\n"
        "print(f'{len(raw):,} rows, {len(raw[0])} columns')"
    ),
    md(
        "## 1. Profile the raw data\n\n"
        "Row count, missing values, distinct values and value ranges per column."
    ),
    code("print(format_profile(profile(raw), 'Raw data'))"),
    md(
        "### Missing values are hiding\n\n"
        "Missing answers are stored as the text `NA`, not as empty cells. A first look that only counts "
        "empty cells says almost every column is complete:"
    ),
    code(
        "naive, real = profile(raw, naive=True)['columns'], profile(raw)['columns']\n"
        "for col in ['currency_other', 'additional_context_on_income', 'other_monetary_comp', 'state']:\n"
        "    print(f\"{col:32} empty cells only: {naive[col]['missing_pct']:5.1f}%   "
        "counting 'NA' too: {real[col]['missing_pct']:5.1f}%\")"
    ),
    md("## 2. What is wrong with it\n\n### Country is free text"),
    code(
        "countries = Counter(r['country'].strip() for r in raw)\n"
        "print(len(countries), 'distinct answers. The 25 most common:')\n"
        "for name, n in countries.most_common(25):\n"
        "    print(f'{n:6,}  {name}')"
    ),
    md("### Salaries that cannot be right"),
    code(
        "usd = sorted((int(r['annual_salary']), r['job_title'], r['currency'], r['currency_other']) "
        "for r in raw if r['annual_salary'].isdigit())\n"
        "print('Lowest:')\n"
        "for row in usd[10:18]: print('  ', row)\n"
        "print('Highest:')\n"
        "for row in usd[-6:]: print('  ', row)"
    ),
    md(
        "A Quality Assurance Lead earning $58 a year typed their salary in thousands. The 102,000,000 "
        '"USD" salary has `COP` in the other-currency box: Colombian pesos.'
    ),
    md("### Currency answers typed by hand"),
    code(
        "other = Counter(r['currency_other'] for r in raw if r['currency'] == 'Other')\nprint(sorted(other))"
    ),
    md("## 3. Clean\n\nEach step is a function in `src/cleaner/` with its own tests in `tests/`."),
    code(
        "cleaned, report = clean_rows(raw)\n"
        "for key, value in report.items():\n"
        "    if key != 'unmapped_countries':\n"
        "        print(f'{key:24} {value}')\n"
        "print(f\"{'unmapped_countries':24} {sum(report['unmapped_countries'].values())} rows, e.g. \""
        "f\"{list(report['unmapped_countries'])[:3]}\")"
    ),
    md(
        "### Before and after, row by row\n\n"
        "`response_id` is the row number in the raw file, so every cleaned value can be traced back."
    ),
    code(
        "by_id = {c['response_id']: c for c in cleaned}\n"
        "picked = ('Uniyed states', '🇺🇸', 'England, UK.')\n"
        "examples = [i for i, r in enumerate(raw, 1) if r['country'] in picked\n"
        "            or r['currency_other'] in ('COP', 'Dkk') or r['annual_salary'] == '58'][:6]\n"
        "fields = [('country', 'country'), ('annual_salary', 'salary_usd'), ('currency', 'currency'),\n"
        "          ('currency_other', 'salary_flag')]\n"
        "for i in examples:\n"
        "    r, c = raw[i - 1], by_id[i]\n"
        "    print(f'row {i}: ' + ' | '.join(f'{a}={r[a]!r} -> {b}={c[b]!r}' for a, b in fields))"
    ),
    md("## 4. Profile the cleaned data"),
    code("print(format_profile(profile(cleaned), 'Cleaned data'))"),
    md("## 5. Before and after charts"),
    code(
        "from IPython.display import Image, display\n\n"
        "for path in save_charts(raw, cleaned, ROOT / 'outputs' / 'charts'):\n"
        "    display(Image(filename=str(path), width=720))"
    ),
    md(
        "## The three dirtiest problems\n\n"
        "Written up in [FINDINGS.md](../FINDINGS.md): free-text countries, salaries in the wrong unit "
        "or currency, and missing values stored as text."
    ),
]

nb = nbf.v4.new_notebook(
    cells=cells, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3"}}
)
out = ROOT / "notebooks" / "walkthrough.ipynb"
nbf.write(nb, out)
subprocess.run(
    [sys.executable, "-m", "nbconvert", "--to", "notebook", "--execute", "--inplace", str(out)],
    check=True,
    cwd=out.parent,
)
print(f"wrote and executed {out.relative_to(ROOT)}")
