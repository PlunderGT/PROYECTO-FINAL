"""
Módulo 8 — Business Intelligence
Expone las vistas del schema (vw_availability, vw_top_slow_queries, vw_backup_sla)
y genera el dashboard consolidado de KPIs para Power BI / Grafana
"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text


async def get_availability(db: AsyncSession) -> list[dict]:
    """
    Vista vw_availability — disponibilidad por motor (objetivo 99.9%)
    """
    result = await db.execute(text("SELECT * FROM vw_availability ORDER BY availability_pct ASC"))
    rows = result.mappings().all()
    return [dict(r) for r in rows]


async def get_top_slow_queries(db: AsyncSession) -> list[dict]:
    """
    Vista vw_top_slow_queries — top 10 consultas más lentas
    """
    result = await db.execute(text("SELECT * FROM vw_top_slow_queries"))
    rows = result.mappings().all()
    return [dict(r) for r in rows]


async def get_backup_sla(db: AsyncSession) -> list[dict]:
    """
    Vista vw_backup_sla — estado de backups y cumplimiento de SLA
    """
    result = await db.execute(text("SELECT * FROM vw_backup_sla LIMIT 50"))
    rows = result.mappings().all()
    return [dict(r) for r in rows]


async def get_metrics_timeline(db: AsyncSession, hours: int = 24) -> list[dict]:
    """
    Rendimiento temporal — CPU, conexiones y bloqueos por hora
    Alimenta el gráfico de línea temporal del dashboard
    """
    sql = text("""
        SELECT
            DATE_TRUNC('hour', m.capture_time)  AS hora,
            c.nombre                             AS db_nombre,
            c.motor,
            ROUND(AVG(m.cpu)::numeric, 2)        AS avg_cpu,
            ROUND(AVG(m.memory)::numeric, 2)     AS avg_memory,
            SUM(m.connections)                   AS total_connections,
            SUM(m.locks)                         AS total_locks,
            SUM(m.deadlocks)                     AS total_deadlocks
        FROM db_metrics m
        JOIN connections c ON c.id = m.db_id
        WHERE m.capture_time >= NOW() - INTERVAL ':hours hours'
        GROUP BY 1, 2, 3
        ORDER BY 1 DESC
    """).bindparams(hours=hours)
    result = await db.execute(sql)
    rows = result.mappings().all()
    return [dict(r) for r in rows]


async def get_activity_heatmap(db: AsyncSession) -> list[dict]:
    """
    Heatmap de actividad — densidad de operaciones por hora y día de semana
    """
    sql = text("""
        SELECT
            EXTRACT(DOW  FROM capture_time)::int AS dia_semana,   -- 0=Dom, 6=Sab
            EXTRACT(HOUR FROM capture_time)::int AS hora_dia,
            COUNT(*)                              AS total_ops,
            ROUND(AVG(connections)::numeric, 1)  AS avg_conexiones
        FROM db_metrics
        GROUP BY 1, 2
        ORDER BY 1, 2
    """)
    result = await db.execute(sql)
    rows = result.mappings().all()
    return [dict(r) for r in rows]


async def get_full_dashboard(db: AsyncSession) -> dict:
    """
    Dashboard consolidado — todos los KPIs en una sola llamada
    Ideal para el panel principal de Power BI / Grafana
    """
    availability  = await get_availability(db)
    slow_queries  = await get_top_slow_queries(db)
    backup_sla    = await get_backup_sla(db)
    heatmap       = await get_activity_heatmap(db)

    # KPI resumen rápido
    avg_avail = (
        sum(float(r.get("availability_pct") or 0) for r in availability) / len(availability)
        if availability else 0
    )
    sla_ok    = sum(1 for b in backup_sla if b.get("sla_met"))
    sla_total = len(backup_sla)

    return {
        "kpis": {
            "disponibilidad_promedio_pct": round(avg_avail, 3),
            "objetivo_disponibilidad_pct": 99.9,
            "cumple_objetivo":             avg_avail >= 99.9,
            "backups_sla_ok":              sla_ok,
            "backups_total":               sla_total,
            "sla_cumplimiento_pct":        round(sla_ok / sla_total * 100, 2) if sla_total else 0,
        },
        "disponibilidad_por_motor": availability,
        "top_slow_queries":         slow_queries,
        "backup_sla":               backup_sla[:10],
        "heatmap_actividad":        heatmap,
    }
