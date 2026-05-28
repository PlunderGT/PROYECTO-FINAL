"""
Endpoints Módulo 8 — Business Intelligence
Vistas Power BI / Grafana: disponibilidad, slow queries, backups SLA, heatmap
"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.database import get_db
from app.services.bi_service import (
    get_availability, get_top_slow_queries, get_backup_sla,
    get_metrics_timeline, get_activity_heatmap, get_full_dashboard
)

router = APIRouter()


@router.get("/dashboard")
async def dashboard_completo(db: AsyncSession = Depends(get_db)):
    """
    Dashboard consolidado con todos los KPIs en una sola llamada.
    Disponibilidad, top queries, SLA de backups y heatmap de actividad.
    """
    return await get_full_dashboard(db)


@router.get("/availability")
async def disponibilidad(db: AsyncSession = Depends(get_db)):
    """
    Porcentaje de disponibilidad por motor — objetivo 99.9%.
    Fuente: vista vw_availability
    """
    return await get_availability(db)


@router.get("/slow-queries")
async def top_slow_queries(db: AsyncSession = Depends(get_db)):
    """
    Top 10 consultas con mayor duración promedio.
    Fuente: vista vw_top_slow_queries
    """
    return await get_top_slow_queries(db)


@router.get("/backup-sla")
async def backup_sla(db: AsyncSession = Depends(get_db)):
    """
    Historial de backups con cumplimiento de SLA, RPO y RTO.
    Fuente: vista vw_backup_sla
    """
    return await get_backup_sla(db)


@router.get("/timeline")
async def timeline_metricas(hours: int = 24,
                             db: AsyncSession = Depends(get_db)):
    """
    Métricas de CPU, conexiones y bloqueos agrupadas por hora.
    Parámetro: hours (default 24) — ventana temporal configurable.
    """
    return await get_metrics_timeline(db, hours=hours)


@router.get("/heatmap")
async def heatmap_actividad(db: AsyncSession = Depends(get_db)):
    """
    Densidad de operaciones por hora y día de la semana.
    Identifica picos de carga y ventanas de mantenimiento óptimas.
    """
    return await get_activity_heatmap(db)
