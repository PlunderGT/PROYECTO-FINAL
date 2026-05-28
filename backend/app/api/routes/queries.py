"""
Endpoints Módulo 3 y 4 — Slow Queries + Concurrencia
"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.database import get_db
from app.models.connection import Connection
from app.services.concurrency_service import (
    simulate_concurrent_users, get_deadlocks, get_tx_summary
)

router = APIRouter()

@router.get("/")
async def listar_queries(db: AsyncSession = Depends(get_db)):
    from app.services.query_service import get_all_queries
    return await get_all_queries(db)

@router.get("/slow")
async def top_slow_queries(db: AsyncSession = Depends(get_db)):
    from app.services.query_service import get_top_slow_queries
    return await get_top_slow_queries(db, limit=10)

@router.post("/capture/{conn_id}")
async def capturar_queries(conn_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Connection).where(Connection.id == conn_id))
    conn = result.scalar_one_or_none()
    if not conn:
        return {"error": "Conexión no encontrada"}
    from app.services.query_service import capture_slow_queries
    await capture_slow_queries(db, conn)
    return {"message": f"Queries capturadas de {conn.nombre}"}

@router.post("/simulate/{conn_id}")
async def simular_queries(conn_id: int, db: AsyncSession = Depends(get_db)):
    from app.services.query_service import simulate_and_save
    await simulate_and_save(db, conn_id)
    return {"message": "Queries simuladas generadas correctamente"}

@router.post("/concurrency/simulate/{conn_id}")
async def simular_concurrencia(conn_id: int, usuarios: int = 100):
    result = await simulate_concurrent_users(conn_id, usuarios)
    return result

@router.get("/concurrency/deadlocks")
async def listar_deadlocks(db: AsyncSession = Depends(get_db)):
    return await get_deadlocks(db)

@router.get("/concurrency/summary")
async def resumen_concurrencia(db: AsyncSession = Depends(get_db)):
    return await get_tx_summary(db)