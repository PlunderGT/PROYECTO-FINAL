"""
Endpoints Módulo 7 — Caché con Redis
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import Any, Optional
from app.db.database import get_db
from app.services.cache_service import (
    cache_set, cache_get, cache_delete, cache_flush_pattern,
    cache_ttl, simulate_cache_activity, get_cache_stats, get_cache_history
)

router = APIRouter()


class SetRequest(BaseModel):
    key:         str
    value:       Any
    ttl_seconds: int = 300
    db_id:       Optional[int] = None


class GetRequest(BaseModel):
    key:   str
    db_id: Optional[int] = None


class FlushRequest(BaseModel):
    pattern: str   # ej: "metrics:*"


# ── Operaciones Redis ──────────────────────────────────────────────────────

@router.post("/set")
async def set_cache(req: SetRequest, db: AsyncSession = Depends(get_db)):
    """Guarda un valor en Redis con TTL"""
    return await cache_set(db, req.key, req.value, req.ttl_seconds, req.db_id)


@router.get("/get/{key}")
async def get_cache(key: str, db_id: Optional[int] = None,
                    db: AsyncSession = Depends(get_db)):
    """Obtiene un valor de Redis y registra hit/miss"""
    return await cache_get(db, key, db_id)


@router.delete("/delete/{key}")
async def delete_cache(key: str):
    """Elimina una clave específica de Redis"""
    return await cache_delete(key)


@router.post("/flush")
async def flush_cache(req: FlushRequest):
    """
    Elimina todas las claves que coincidan con un patrón.
    Ejemplo de patrón: 'metrics:*', 'health:*'
    """
    return await cache_flush_pattern(req.pattern)


@router.get("/ttl/{key}")
async def get_ttl(key: str):
    """Consulta el tiempo de vida restante de una clave"""
    return await cache_ttl(key)


# ── Métricas y simulación ──────────────────────────────────────────────────

@router.get("/stats")
async def estadisticas_cache(limit: int = 100, db: AsyncSession = Depends(get_db)):
    """Hit ratio, top claves y duración promedio"""
    return await get_cache_stats(db, limit=limit)


@router.get("/history")
async def historial_cache(limit: int = 50, db: AsyncSession = Depends(get_db)):
    """Historial de operaciones de caché registradas"""
    return await get_cache_history(db, limit=limit)


@router.post("/simulate/{db_id}")
async def simular_cache(db_id: int, n: int = 20,
                        db: AsyncSession = Depends(get_db)):
    """Genera actividad simulada de caché (hits/misses) para demostración"""
    metrics = await simulate_cache_activity(db, db_id, n=n)
    return {"message": f"{len(metrics)} operaciones de caché simuladas", "count": len(metrics)}
