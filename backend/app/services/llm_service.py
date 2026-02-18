from __future__ import annotations

import asyncio
from typing import Any, AsyncGenerator

import httpx
import orjson

from app.config import settings

OPENROUTER_CHAT_URL = "https://openrouter.ai/api/v1/chat/completions"


class LLMService:
    def __init__(self) -> None:
        self.timeout = httpx.Timeout(timeout=settings.openrouter_timeout)

    async def stream_completion(self, prompt: str) -> AsyncGenerator[str, None]:
        if not settings.openrouter_api_key:
            yield "[OpenRouter API key missing. Configure OPENROUTER_API_KEY in backend/.env]"
            return

        payload = {
            "model": settings.openrouter_model,
            "temperature": 0,
            "stream": True,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are a precise data analyst. Answer only from the workbook context. "
                        "Mention referenced sheet and columns when available."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
        }

        headers = {
            "Authorization": f"Bearer {settings.openrouter_api_key}",
            "Content-Type": "application/json",
        }

        attempts = settings.openrouter_max_retries + 1
        for attempt in range(1, attempts + 1):
            try:
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    async with client.stream("POST", OPENROUTER_CHAT_URL, headers=headers, json=payload) as response:
                        response.raise_for_status()
                        async for line in response.aiter_lines():
                            if not line.startswith("data:"):
                                continue
                            chunk = line.replace("data:", "", 1).strip()
                            if chunk == "[DONE]":
                                break
                            try:
                                parsed = orjson.loads(chunk)
                                delta = parsed.get("choices", [{}])[0].get("delta", {}).get("content", "")
                                if delta:
                                    yield delta
                            except orjson.JSONDecodeError:
                                continue
                return
            except (httpx.RequestError, httpx.HTTPStatusError) as err:
                if attempt >= attempts:
                    yield f"[LLM request failed: {err}]"
                    return
                await asyncio.sleep(0.75 * attempt)


llm_service = LLMService()


def build_prompt(question: str, context: dict[str, Any], question_type: str) -> str:
    serialized_context = orjson.dumps(context).decode("utf-8")
    return (
        f"Question type: {question_type}\n"
        f"Question: {question}\n"
        "Workbook context (JSON):\n"
        f"{serialized_context}\n\n"
        "Instructions:\n"
        "1) If unsure, say what data is missing.\n"
        "2) Keep answer concise and factual.\n"
        "3) Include a section 'References' with sheet names and columns used."
    )
