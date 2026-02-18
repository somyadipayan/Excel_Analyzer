from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class UploadResponse(BaseModel):
    file_id: str
    filename: str
    sheets: list[str]
    preview: dict[str, list[dict[str, Any]]]


class AskRequest(BaseModel):
    file_id: str
    question: str
    preferred_sheet: str | None = None


class SheetStats(BaseModel):
    row_count: int
    column_count: int
    numeric_summary: dict[str, dict[str, float | int | None]]
    top_values: dict[str, list[dict[str, Any]]]


class WorkbookSummary(BaseModel):
    filename: str
    sheets: dict[str, SheetStats]
