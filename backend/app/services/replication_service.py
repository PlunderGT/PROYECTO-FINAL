"""
Módulo 6 — Replicación Distribuida
Monitorea nodos PRIMARY/REPLICA y registra el lag de replicación
"""
import random
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from app.models.replication import ReplicationNode, ReplicationLag


# ── Clasificación de lag ───────────────────────────────────────────────────

def classify_lag(lag_seconds: float) -> str:
    """
    Umbrales del documento:
      < 5s  → ACCEPTABLE
      5-30s → WARNING
      > 30s → CRITICAL
    """
    if lag_seconds < 5:
        return "ACCEPTABLE"
    elif lag_seconds <= 30:
        return "WARNING"
    else:
        return "CRITICAL"


# ── Gestión de nodos ──────────────────────────────────────────────────────

async def register_node(db: AsyncSession, db_id: int, role: str,
                         host: str, port: int,
                         primary_id: int | None = None) -> ReplicationNode:
    """Registra un nodo PRIMARY o REPLICA"""
    node = ReplicationNode(
        db_id      = db_id,
        role       = role,
        primary_id = primary_id,
        host       = host,
        port       = port,
        is_active  = True,
    )
    db.add(node)
    await db.commit()
    await db.refresh(node)
    return node


async def get_nodes(db: AsyncSession, db_id: int | None = None) -> list[ReplicationNode]:
    query = select(ReplicationNode).where(ReplicationNode.is_active == True)
    if db_id:
        query = query.where(ReplicationNode.db_id == db_id)
    result = await db.execute(query)
    return result.scalars().all()


async def deactivate_node(db: AsyncSession, node_id: int) -> ReplicationNode | None:
    result = await db.execute(
        select(ReplicationNode).where(ReplicationNode.id == node_id)
    )
    node = result.scalar_one_or_none()
    if node:
        node.is_active = False
        await db.commit()
        await db.refresh(node)
    return node


# ── Captura de lag ────────────────────────────────────────────────────────

async def capture_replication_lag(db: AsyncSession, node_id: int,
                                   lag_seconds: float | None = None) -> ReplicationLag:
    """
    Captura el lag de replicación de un nodo.
    Si no se provee lag_seconds, simula un valor realista.
    """
    if lag_seconds is None:
        lag_seconds = round(random.uniform(0.1, 45.0), 2)

    lag = ReplicationLag(
        node_id     = node_id,
        lag_seconds = lag_seconds,
        lag_status  = classify_lag(lag_seconds),
        captured_at = datetime.utcnow(),
    )
    db.add(lag)
    await db.commit()
    await db.refresh(lag)
    return lag


async def simulate_lag_for_all_nodes(db: AsyncSession) -> list[ReplicationLag]:
    """Captura lag simulado para todos los nodos REPLICA activos"""
    result = await db.execute(
        select(ReplicationNode).where(
            ReplicationNode.role == "REPLICA",
            ReplicationNode.is_active == True
        )
    )
    nodes = result.scalars().all()
    captured = []
    for node in nodes:
        lag = await capture_replication_lag(db, node.id)
        captured.append(lag)
    return captured


async def get_lag_history(db: AsyncSession, node_id: int,
                           limit: int = 20) -> list[ReplicationLag]:
    result = await db.execute(
        select(ReplicationLag)
        .where(ReplicationLag.node_id == node_id)
        .order_by(desc(ReplicationLag.captured_at))
        .limit(limit)
    )
    return result.scalars().all()


async def get_replication_summary(db: AsyncSession) -> dict:
    """Estado global de la replicación"""
    nodes_result = await db.execute(
        select(ReplicationNode).where(ReplicationNode.is_active == True)
    )
    nodes = nodes_result.scalars().all()

    lag_result = await db.execute(
        select(ReplicationLag).order_by(desc(ReplicationLag.captured_at)).limit(100)
    )
    lags = lag_result.scalars().all()

    critical = sum(1 for l in lags if l.lag_status == "CRITICAL")
    warning  = sum(1 for l in lags if l.lag_status == "WARNING")
    ok       = sum(1 for l in lags if l.lag_status == "ACCEPTABLE")

    return {
        "total_nodes":   len(nodes),
        "primaries":     sum(1 for n in nodes if n.role == "PRIMARY"),
        "replicas":      sum(1 for n in nodes if n.role == "REPLICA"),
        "lag_summary": {
            "ACCEPTABLE": ok,
            "WARNING":    warning,
            "CRITICAL":   critical,
        },
        "avg_lag_seconds": round(
            sum(float(l.lag_seconds) for l in lags) / len(lags), 2
        ) if lags else 0,
    }
