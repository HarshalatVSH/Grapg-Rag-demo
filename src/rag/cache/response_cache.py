"""LLM response cache backed by Redis."""

import hashlib
import redis.asyncio as aioredis
from src.core.config import settings

_redis: aioredis.Redis | None = None  # type: ignore[type-arg]


def _get_redis() -> aioredis.Redis:  # type: ignore[type-arg]
    global _redis
    if _redis is None:
        _redis = aioredis.from_url(settings.redis_url, decode_responses=True)
    return _redis


def _cache_key(question: str, context: str) -> str:
    payload = f"{question}::{context}"
    return "rag:" + hashlib.sha256(payload.encode()).hexdigest()


async def get(question: str, context: str) -> str | None:
    return await _get_redis().get(_cache_key(question, context))


async def set(question: str, context: str, response: str, ttl: int = 3600) -> None:
    await _get_redis().setex(_cache_key(question, context), ttl, response)
