"""
Endpoints Módulo 4 — Concurrencia y Deadlocks
"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession # pyright: ignore[reportMissingImports]
from app.db.database import get_db
from app.services.concurrency_service import (
    simulate_concurrent_users, get_deadlocks, get_tx_summary
)

router = APIRouter()

@router.post("/simulate/{conn_id}")
async def simular_concurrencia(conn_id: int, usuarios: int = 100):
    """Simula N usuarios concurrentes — detecta deadlocks"""
    result = await simulate_concurrent_users(conn_id, usuarios)
    return result

@router.get("/deadlocks")
async def listar_deadlocks(db: AsyncSession = Depends(get_db)):
    """Lista deadlocks detectados"""
    return await get_deadlocks(db)

@router.get("/summary")
async def resumen_concurrencia(db: AsyncSession = Depends(get_db)):
    """Resumen de transacciones y tasa de deadlocks"""
    return await get_tx_summary(db)