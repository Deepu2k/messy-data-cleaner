"""Before / after charts. matplotlib only draws; every number comes from the pure-Python steps."""

import math
from collections import Counter
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from cleaner.money import SALARY_MAX_USD, SALARY_MIN_USD  # noqa: E402
from cleaner.profile import is_missing  # noqa: E402

BEFORE, AFTER, INK, MUTED = "#b0b7c3", "#2563eb", "#1f2937", "#6b7280"


def _style(ax, title: str, subtitle: str) -> None:
    ax.set_title(title, loc="left", fontsize=12, fontweight="bold", color=INK, pad=22)
    ax.text(0, 1.02, subtitle, transform=ax.transAxes, fontsize=9, color=MUTED, va="bottom")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.tick_params(colors=MUTED, labelsize=8)


def draw_country(ax, raw: list[dict], cleaned: list[dict]) -> None:
    us_spellings = Counter(r["country"].strip() for r in raw)
    cleaned_by_raw = {c["country_raw"]: c["country"] for c in cleaned}
    top = [(k, n) for k, n in us_spellings.most_common() if cleaned_by_raw.get(k) == "United States"][:12]
    total_us = sum(n for k, n in us_spellings.items() if cleaned_by_raw.get(k) == "United States")
    n_us_variants = sum(1 for k in us_spellings if cleaned_by_raw.get(k) == "United States")
    labels = [k for k, _ in top][::-1]
    ax.barh(labels, [n for _, n in top][::-1], color=BEFORE)
    ax.barh(["→ United States"], [total_us], color=AFTER)
    for y, v in enumerate([n for _, n in top][::-1] + [total_us]):
        ax.text(v, y, f" {v:,}", va="center", fontsize=8, color=INK)
    ax.set_xlim(0, total_us * 1.18)
    ax.set_xlabel("responses", fontsize=8, color=MUTED)
    n_before = len(us_spellings)
    n_after = len({c["country"] for c in cleaned if c["country"]})
    _style(
        ax,
        f"Country: {n_before} spellings → {n_after} countries",
        f"The 12 most common of {n_us_variants} ways people wrote “United States”",
    )


def _log_hist(ax, values, label, bins, **style):
    """Histogram on a log x axis, counted in pure Python; matplotlib only draws the steps."""
    lo, step, n = bins
    counts = Counter(min(max(math.floor((math.log10(v) - lo) / step), 0), n - 1) for v in values)
    edges = [10 ** (lo + i * step) for i in range(n + 1)]
    ax.stairs([counts.get(i, 0) for i in range(n)], edges, label=label, **style)


def draw_salary(ax, raw: list[dict], cleaned: list[dict]) -> None:
    typed = [float(r["annual_salary"]) for r in raw if r["annual_salary"].strip().isdigit()]
    before = [v for v in typed if v > 0]
    zeros = len(typed) - len(before)
    after = [c["salary_usd"] for c in cleaned if c["salary_flag"] is None]
    bins = (0, 0.1, 90)  # 1 .. 1e9 in tenth-of-a-decade steps
    _log_hist(
        ax, before, f"as typed, mixed currencies ({len(before):,}; plus {zeros} zeros)", bins,
        fill=True, color=BEFORE,
    )  # fmt: skip
    _log_hist(
        ax, after, f"cleaned, in 2021 USD, flags removed ({len(after):,})", bins, color=AFTER, linewidth=1.6
    )
    for x, text in ((SALARY_MIN_USD, "flagged below $5k "), (SALARY_MAX_USD, " flagged above $2M")):
        ax.axvline(x, color=INK, linestyle="--", linewidth=0.8)
        ax.text(x, 250, text, fontsize=8, color=INK, ha="right" if x < 1e5 else "left")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(1, 1e9)
    ax.set_ylim(0.8, 8000)
    ax.set_xlabel("annual salary (log scale)", fontsize=8, color=MUTED)
    ax.set_ylabel("responses (log scale)", fontsize=8, color=MUTED)
    ax.legend(fontsize=8, frameon=False, loc="upper left")
    _style(
        ax,
        f"Salary: {max(typed):,.0f} as the maximum → {max(after):,.0f}",
        "Typed-in-thousands answers (“58”), pesos labelled as dollars and other currencies fixed or flagged",
    )


def draw_missing(ax, raw: list[dict], columns: list[str]) -> None:
    naive = [100 * sum(is_missing(r[c], naive=True) for r in raw) / len(raw) for c in columns]
    real = [100 * sum(is_missing(r[c]) for r in raw) / len(raw) for c in columns]
    ys = range(len(columns))
    ax.barh([y + 0.2 for y in ys], naive, height=0.4, color=BEFORE, label="counting only empty cells")
    ax.barh([y - 0.2 for y in ys], real, height=0.4, color=AFTER, label="counting “NA”, “N/A”, “-” too")
    for y, v, n in zip(ys, real, naive, strict=True):
        ax.text(v, y - 0.2, f" {v:.1f}%", va="center", fontsize=8, color=INK)
        ax.text(n, y + 0.2, f" {n:.1f}%", va="center", fontsize=8, color=MUTED)
    ax.set_yticks(list(ys), columns)
    ax.set_xlim(0, 115)
    ax.set_xlabel("% of responses missing", fontsize=8, color=MUTED)
    ax.legend(fontsize=8, frameon=False, loc="lower right")
    _style(ax, "Missing values hide as the text “NA”", "A quick look says these columns are complete")


MISSING_COLUMNS = [
    "currency_other",
    "additional_context_on_income",
    "additional_context_on_job_title",
    "other_monetary_comp",
    "state",
    "highest_level_of_education_completed",
]


def save_charts(raw: list[dict], cleaned: list[dict], out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, draw, size in (
        ("country", lambda ax: draw_country(ax, raw, cleaned), (8, 5)),
        ("salary", lambda ax: draw_salary(ax, raw, cleaned), (8, 4.5)),
        ("missing", lambda ax: draw_missing(ax, raw, MISSING_COLUMNS[::-1]), (8, 4)),
    ):
        fig, ax = plt.subplots(figsize=size, dpi=150)
        draw(ax)
        fig.tight_layout()
        path = out_dir / f"before_after_{name}.png"
        fig.savefig(path)
        plt.close(fig)
        paths.append(path)
    return paths
