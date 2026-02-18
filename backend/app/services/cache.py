from __future__ import annotations

from cachetools import TTLCache

from app.config import settings


workbook_cache: TTLCache[str, dict] = TTLCache(maxsize=128, ttl=settings.cache_ttl_seconds)
qa_cache: TTLCache[str, str] = TTLCache(maxsize=512, ttl=settings.cache_ttl_seconds)
