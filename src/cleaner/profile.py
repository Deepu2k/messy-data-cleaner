"""Dataset profiling: row count, missing values, distinct values and value ranges per column."""

import statistics
from collections import Counter
from datetime import datetime

# Spellings of "no answer" found in this file. Note "NA" is text, not an empty cell.
MISSING_TOKENS = frozenset({"", "na", "n/a", "none", "null", "nan", "-"})


def is_missing(value: object, *, naive: bool = False) -> bool:
    """True for an empty cell, or (unless naive) for a token such as "NA" that means no answer."""
    if value is None:
        return True
    text = str(value).strip()
    return text == "" if naive else text.casefold() in MISSING_TOKENS


def as_number(value: object) -> float | None:
    if isinstance(value, int | float) and not isinstance(value, bool):
        return float(value)
    try:
        return float(str(value).replace(",", "").strip())
    except ValueError:
        return None


def _as_datetime(value: object) -> datetime | None:
    try:
        return datetime.fromisoformat(str(value))
    except ValueError:
        return None


def profile(rows: list[dict], columns: list[str] | None = None, *, naive: bool = False) -> dict:
    """Profile each column. naive=True counts only empty cells as missing, like a quick first look would."""
    columns = columns or (list(rows[0].keys()) if rows else [])
    result = {"row_count": len(rows), "columns": {}}
    for col in columns:
        values = [r.get(col) for r in rows]
        present = [v for v in values if not is_missing(v, naive=naive)]
        info = {
            "missing": len(values) - len(present),
            "missing_pct": round(100 * (len(values) - len(present)) / len(values), 1) if values else 0.0,
            "distinct": len({str(v) for v in present}),
            "top": Counter(str(v) for v in present).most_common(5),
        }
        numbers = [n for n in (as_number(v) for v in present) if n is not None]
        if present and len(numbers) >= 0.95 * len(present):
            info["range"] = {
                "min": min(numbers),
                "median": statistics.median(numbers),
                "max": max(numbers),
                "non_numeric": len(present) - len(numbers),
            }
        else:
            dates = [d for d in (_as_datetime(v) for v in present) if d is not None]
            if present and len(dates) == len(present):
                info["range"] = {"min": min(dates).isoformat(), "max": max(dates).isoformat()}
        result["columns"][col] = info
    return result


def _fmt_num(x) -> str:
    if isinstance(x, str):
        return x
    return f"{x:,.0f}" if abs(x) >= 100 else f"{x:,.2f}"


def format_profile(p: dict, title: str = "Profile") -> str:
    lines = [f"{title}: {p['row_count']:,} rows", ""]
    lines.append(f"{'column':42} {'missing':>9} {'distinct':>9}  range / most common")
    lines.append("-" * 110)
    for col, info in p["columns"].items():
        if "range" in info:
            r = info["range"]
            detail = f"{_fmt_num(r['min'])} .. {_fmt_num(r['max'])}"
            if "median" in r:
                detail += f" (median {_fmt_num(r['median'])})"
        else:
            detail = ", ".join(f"{v[:20]} ({n:,})" for v, n in info["top"][:3])
        lines.append(f"{col[:42]:42} {info['missing_pct']:>8.1f}% {info['distinct']:>9,}  {detail}")
    return "\n".join(lines)
