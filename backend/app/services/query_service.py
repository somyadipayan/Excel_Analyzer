from __future__ import annotations

import re
from typing import Any

import pandas as pd


AGG_PATTERNS = {
    "sum": [r"\btotal\b", r"\bsum\b"],
    "avg": [r"\baverage\b", r"\bmean\b"],
    "max": [r"\bmax\b", r"\bhighest\b", r"\blargest\b"],
    "min": [r"\bmin\b", r"\blowest\b", r"\bsmallest\b"],
    "count": [r"\bcount\b", r"\bhow many\b"],
}


def detect_question_type(question: str) -> str:
    lowered = question.lower()
    if any(re.search(pattern, lowered) for pattern in [r"\bcompare\b", r"\bversus\b", r"\bdifference\b"]):
        return "comparison"
    if any(re.search(pattern, lowered) for pattern in [r"\bwhere\b", r"\bfilter\b", r"\bonly\b"]):
        return "filter"
    if any(re.search(pattern, lowered) for patterns in AGG_PATTERNS.values() for pattern in patterns):
        return "aggregation"
    return "explanation"


def _match_column(df: pd.DataFrame, question: str) -> str | None:
    lowered = question.lower()
    for col in df.columns:
        if str(col).lower() in lowered:
            return str(col)
    numeric_cols = df.select_dtypes(include=["number"]).columns
    return str(numeric_cols[0]) if len(numeric_cols) > 0 else None


def try_python_answer(question: str, sheets: dict[str, pd.DataFrame]) -> dict[str, Any] | None:
    q_type = detect_question_type(question)
    if q_type not in {"aggregation", "comparison"}:
        return None

    lowered = question.lower()
    for sheet_name, df in sheets.items():
        col = _match_column(df, question)
        if not col or col not in df.columns:
            continue
        series = df[col]
        if not pd.api.types.is_numeric_dtype(series):
            continue
        clean = series.dropna()
        if clean.empty:
            continue

        if any(re.search(p, lowered) for p in AGG_PATTERNS["sum"]):
            value = float(clean.sum())
            return {"answer": f"Total {col} in {sheet_name}: {value:,.4f}", "sheet": sheet_name, "columns": [col]}
        if any(re.search(p, lowered) for p in AGG_PATTERNS["avg"]):
            value = float(clean.mean())
            return {"answer": f"Average {col} in {sheet_name}: {value:,.4f}", "sheet": sheet_name, "columns": [col]}
        if any(re.search(p, lowered) for p in AGG_PATTERNS["max"]):
            value = float(clean.max())
            return {"answer": f"Maximum {col} in {sheet_name}: {value:,.4f}", "sheet": sheet_name, "columns": [col]}
        if any(re.search(p, lowered) for p in AGG_PATTERNS["min"]):
            value = float(clean.min())
            return {"answer": f"Minimum {col} in {sheet_name}: {value:,.4f}", "sheet": sheet_name, "columns": [col]}
        if any(re.search(p, lowered) for p in AGG_PATTERNS["count"]):
            value = int(clean.count())
            return {"answer": f"Non-null count of {col} in {sheet_name}: {value:,}", "sheet": sheet_name, "columns": [col]}

    return None
