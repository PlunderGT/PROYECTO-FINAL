"""
Módulo 7 — Caché con Redis
Gestiona hit/miss de caché, TTL, invalidación y métricas en PostgreSQL
"""
import json
import random
from datetime import datetime
from typing import Any
import redis.asyncio as aioredis
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, func
from app.core.config import settings
from app.models.cache_metric import CacheMetric


# ── Conexión Redis ─────────────────────────────────────────────────────────

_redis_client: aioredis.Redis | None = None

async def get_redis() -> aioredis.Redis:
    global _redis_client
    if _redis_client is None:
        _redis_client = aioredis.from_url(
            settings.REDIS_URL,
            encoding="utf-8",
            decode_responses=True,
        )
    return _redis_client


# ── Operaciones de caché ──────────────────────────────────────────────────

async def cache_set(db: AsyncSession, key: str, value: Any,
                    ttl_seconds: int = 300, db_id: int | None = None) -> dict:
    """Guarda un valor en Redis y registra la métrica"""
    r = await get_redis()
    serialized = json.dumps(value) if not isinstance(value, str) else value
    await r.setex(key, ttl_seconds, serialized)

    # Registrar operación en PostgreSQL
    metric = CacheMetric(
        db_id       = db_id,
        cache_key   = key,
        hit         = False,   # SET no es hit
        duration_ms = random.randint(1, 5),
        ttl_seconds = ttl_seconds,
    )
    db.add(metric)
    await db.commit()
    return {"action": "SET", "key": key, "ttl": ttl_seconds}


async def cache_get(db: AsyncSession, key: str,
                    db_id: int | None = None) -> dict:
    """Obtiene un valor de Redis y registra hit/miss"""
    r = await get_redis()
    start = datetime.utcnow()
    value = await r.get(key)
    duration_ms = max(1, int((datetime.utcnow() - start).microseconds / 1000))
    is_hit = value is not None

    metric = CacheMetric(
        db_id       = db_id,
        cache_key   = key,
        hit         = is_hit,
        duration_ms = duration_ms,
        ttl_seconds = await r.ttl(key) if is_hit else None,
    )
    db.add(metric)
    await db.commit()

    return {
        "key":   key,
        "hit":   is_hit,
        "value": json.loads(value) if value else None,
        "duration_ms": duration_ms,
    }


async def cache_delete(key: str) -> dict:
    """Elimina una clave de Redis (invalidación)"""
    r = await get_redis()
    deleted = await r.delete(key)
    return {"key": key, "deleted": bool(deleted)}


async def cache_flush_pattern(pattern: str) -> dict:
    """Elimina todas las claves que coincidan con un patrón (ej: 'metrics:*')"""
    r = await get_redis()
    keys = await r.keys(pattern)
    if keys:
        await r.delete(*keys)
    return {"pattern": pattern, "keys_deleted": len(keys)}


async def cache_ttl(key: str) -> dict:
    """Consulta el TTL restante de una clave"""
    r = await get_redis()
    ttl = await r.ttl(key)
    return {"key": key, "ttl_seconds": ttl, "exists": ttl > 0}


# ── Simulación de métricas ────────────────────────────────────────────────

async def simulate_cache_activity(db: AsyncSession, db_id: int,
                                   n: int = 20) -> list[CacheMetric]:
    """Genera actividad simulada de caché para demostración"""
    keys = [
        "metrics:conn_1", "metrics:conn_2", "health:status",
        "queries:slow", "connections:list", "alerts:active",
        "replication:lag", "dashboard:summary",
    ]
    metrics = []
    for _ in range(n):
        key  = random.choice(keys)
        hit  = random.random() < 0.75   # 75% hit ratio
        m = CacheMetric(
            db_id       = db_id,
            cache_key   = key,
            hit         = hit,
            duration_ms = random.randint(1, 50),
            ttl_seconds = random.randint(60, 600) if hit else None,
        )
        db.add(m)
        metrics.append(m)
    await db.commit()
    return metrics


# ── Estadísticas ──────────────────────────────────────────────────────────

async def get_cache_stats(db: AsyncSession, limit: int = 100) -> dict:
    """Hit ratio global y top claves más consultadas"""
    result = await db.execute(
        select(CacheMetric).order_by(desc(CacheMetric.captured_at)).limit(limit)
    )
    metrics = result.scalars().all()

    if not metrics:
        return {"total": 0, "hit_ratio_pct": 0, "top_keys": []}

    hits   = sum(1 for m in metrics if m.hit)
    misses = len(metrics) - hits
    ratio  = round(hits / len(metrics) * 100, 2)

    key_counts: dict[str, int] = {}
    for m in metrics:
        key_counts[m.cache_key] = key_counts.get(m.cache_key, 0) + 1
    top_keys = sorted(key_counts.items(), key=lambda x: x[1], reverse=True)[:5]

    return {
        "total":         len(metrics),
        "hits":          hits,
        "misses":        misses,
        "hit_ratio_pct": ratio,
        "avg_duration_ms": round(sum(m.duration_ms for m in metrics) / len(metrics), 2),
        "top_keys":      [{"key": k, "count": v} for k, v in top_keys],
    }


async def get_cache_history(db: AsyncSession, limit: int = 50) -> list[CacheMetric]:
    result = await db.execute(
        select(CacheMetric).order_by(desc(CacheMetric.captured_at)).limit(limit)
    )
    return result.scalars().all()
