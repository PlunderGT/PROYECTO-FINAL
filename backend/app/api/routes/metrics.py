"""
Endpoints Módulo 2 — Health Check
"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from app.db.database import get_db
from app.models.db_metric import DbMetric
from app.models.connection import Connection
from app.services.health_check_service import run_health_check

router = APIRouter()

@router.get("/")
async def get_metrics(db: AsyncSession = Depends(get_db)):
    """Últimas métricas de cada motor"""
    result = await db.execute(
        select(DbMetric).order_by(desc(DbMetric.capture_time)).limit(50)
    )
    metrics = result.scalars().all()
    return metrics

@router.get("/status")
async def get_status(db: AsyncSession = Depends(get_db)):
    """Estado actual de todas las conexiones"""
    result = await db.execute(select(Connection))
    connections = result.scalars().all()
    return [{"id": c.id, "nombre": c.nombre, "motor": c.motor, "status": c.status} for c in connections]

@router.post("/run")
async def trigger_health_check():
    """Ejecuta el health check manualmente"""
    await run_health_check()
    return {"message": "Health check ejecutado"}