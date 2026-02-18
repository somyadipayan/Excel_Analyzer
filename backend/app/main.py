from __future__ import annotations

import hashlib
from typing import AsyncGenerator

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from app.models.schemas import AskRequest, UploadResponse
from app.services.cache import qa_cache, workbook_cache
from app.services.llm_service import build_prompt, llm_service
from app.services.query_service import detect_question_type, try_python_answer
from app.services.workbook_service import build_preview, compact_context, from_cached_payload, parse_workbook

app = FastAPI(title="Excel Analyzer API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/upload", response_model=UploadResponse)
async def upload_file(file: UploadFile = File(...)) -> UploadResponse:
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename is required")

    content = await file.read()
    try:
        workbook_data = parse_workbook(content, file.filename)
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err)) from err
    except Exception as err:  # pragma: no cover - defensive parsing branch
        raise HTTPException(status_code=500, detail=f"Failed to parse file: {err}") from err

    workbook_cache[workbook_data.file_id] = {
        "file_id": workbook_data.file_id,
        "filename": workbook_data.filename,
        "sheets": workbook_data.sheets,
        "summaries": workbook_data.summaries,
        "overview": workbook_data.workbook_overview,
    }

    return UploadResponse(
        file_id=workbook_data.file_id,
        filename=workbook_data.filename,
        sheets=list(workbook_data.sheets.keys()),
        preview=build_preview(workbook_data),
    )


@app.post("/ask")
async def ask_question(request: AskRequest) -> StreamingResponse:
    cached = workbook_cache.get(request.file_id)
    if not cached:
        raise HTTPException(status_code=404, detail="Workbook not found or expired from cache")

    question_hash = hashlib.sha256(
        f"{request.file_id}:{request.preferred_sheet}:{request.question.strip().lower()}".encode()
    ).hexdigest()

    if question_hash in qa_cache:
        cached_answer = qa_cache[question_hash]

        async def cached_stream() -> AsyncGenerator[bytes, None]:
            yield cached_answer.encode("utf-8")

        return StreamingResponse(cached_stream(), media_type="text/plain")

    sheets = cached["sheets"]
    python_answer = try_python_answer(request.question, sheets)
    if python_answer:
        answer = (
            f"{python_answer['answer']}\n\n"
            f"References:\n- Sheet: {python_answer['sheet']}\n- Columns: {', '.join(python_answer['columns'])}"
        )
        qa_cache[question_hash] = answer

        async def computed_stream() -> AsyncGenerator[bytes, None]:
            yield answer.encode("utf-8")

        return StreamingResponse(computed_stream(), media_type="text/plain")

    question_type = detect_question_type(request.question)
    workbook_context = compact_context(
        data=from_cached_payload(cached),
        preferred_sheet=request.preferred_sheet,
    )
    prompt = build_prompt(request.question, workbook_context, question_type)

    async def llm_stream() -> AsyncGenerator[bytes, None]:
        buffer: list[str] = []
        async for token in llm_service.stream_completion(prompt):
            buffer.append(token)
            yield token.encode("utf-8")
        if buffer:
            qa_cache[question_hash] = "".join(buffer)

    return StreamingResponse(llm_stream(), media_type="text/plain")
