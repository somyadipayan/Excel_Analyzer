from __future__ import annotations

import hashlib
import io
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from app.config import settings


@dataclass
class WorkbookData:
    file_id: str
    filename: str
    sheets: dict[str, pd.DataFrame]
    summaries: dict[str, dict[str, Any]]
    workbook_overview: dict[str, Any]


def _safe_value(value: Any) -> Any:
    if isinstance(value, (np.integer, np.floating)):
        return value.item()
    if pd.isna(value):
        return None
    return value


def _sheet_summary(df: pd.DataFrame) -> dict[str, Any]:
    numeric = df.select_dtypes(include=["number"])
    numeric_summary: dict[str, dict[str, float | int | None]] = {}
    for col in numeric.columns:
        series = numeric[col].dropna()
        if series.empty:
            numeric_summary[col] = {"min": None, "max": None, "mean": None, "sum": None}
            continue
        numeric_summary[col] = {
            "min": _safe_value(series.min()),
            "max": _safe_value(series.max()),
            "mean": _safe_value(round(float(series.mean()), 4)),
            "sum": _safe_value(round(float(series.sum()), 4)),
        }

    top_values: dict[str, list[dict[str, Any]]] = {}
    for col in df.columns[: min(8, len(df.columns))]:
        counts = (
            df[col]
            .astype("string")
            .fillna("<NULL>")
            .value_counts(dropna=False)
            .head(5)
            .reset_index()
        )
        counts.columns = ["value", "count"]
        top_values[col] = counts.to_dict(orient="records")

    return {
        "row_count": int(df.shape[0]),
        "column_count": int(df.shape[1]),
        "columns": [str(col) for col in df.columns],
        "numeric_summary": numeric_summary,
        "top_values": top_values,
        "missing_counts": {str(c): int(df[c].isna().sum()) for c in df.columns},
    }


def parse_workbook(file_bytes: bytes, filename: str) -> WorkbookData:
    suffix = filename.lower().split(".")[-1]
    file_hash = hashlib.sha256(file_bytes).hexdigest()[:24]
    file_id = f"{file_hash}:{filename}"

    sheets: dict[str, pd.DataFrame] = {}

    if suffix == "csv":
        csv_df = pd.read_csv(io.BytesIO(file_bytes))
        sheets["Sheet1"] = csv_df
    elif suffix in {"xlsx", "xls"}:
        parsed = pd.read_excel(io.BytesIO(file_bytes), sheet_name=None)
        sheets = {sheet_name: df for sheet_name, df in parsed.items()}
    else:
        raise ValueError("Unsupported file type. Allowed: .xlsx, .xls, .csv")

    summaries = {sheet_name: _sheet_summary(df) for sheet_name, df in sheets.items()}

    workbook_overview = {
        "sheet_count": len(sheets),
        "total_rows": int(sum(summary["row_count"] for summary in summaries.values())),
        "total_columns": int(sum(summary["column_count"] for summary in summaries.values())),
        "sheet_names": list(sheets.keys()),
    }

    return WorkbookData(
        file_id=file_id,
        filename=filename,
        sheets=sheets,
        summaries=summaries,
        workbook_overview=workbook_overview,
    )


def build_preview(data: WorkbookData) -> dict[str, list[dict[str, Any]]]:
    preview: dict[str, list[dict[str, Any]]] = {}
    for sheet_name, df in data.sheets.items():
        rows = df.head(settings.max_preview_rows).replace({np.nan: None}).to_dict(orient="records")
        preview[sheet_name] = rows
    return preview


def compact_context(data: WorkbookData, preferred_sheet: str | None = None) -> dict[str, Any]:
    ordered_sheets = data.workbook_overview["sheet_names"]
    if preferred_sheet and preferred_sheet in ordered_sheets:
        ordered_sheets = [preferred_sheet] + [s for s in ordered_sheets if s != preferred_sheet]

    sheets_context: dict[str, Any] = {}
    for sheet_name in ordered_sheets:
        df = data.sheets[sheet_name]
        summary = data.summaries[sheet_name]
        sample_rows = min(settings.max_preview_rows, len(df))
        include_raw_rows = len(df) <= settings.max_rows_for_raw_context
        payload: dict[str, Any] = {
            "schema": summary["columns"],
            "row_count": summary["row_count"],
            "column_count": summary["column_count"],
            "numeric_summary": summary["numeric_summary"],
            "top_values": summary["top_values"],
        }
        if include_raw_rows:
            payload["sample_rows"] = df.head(sample_rows).replace({np.nan: None}).to_dict(orient="records")
        sheets_context[sheet_name] = payload

    return {
        "filename": data.filename,
        "overview": data.workbook_overview,
        "sheets": sheets_context,
    }


def from_cached_payload(payload: dict[str, Any]) -> WorkbookData:
    return WorkbookData(
        file_id=payload.get("file_id", "cached"),
        filename=payload["filename"],
        sheets=payload["sheets"],
        summaries=payload["summaries"],
        workbook_overview=payload["overview"],
    )
