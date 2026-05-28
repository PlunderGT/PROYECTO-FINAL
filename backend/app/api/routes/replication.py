"""
Endpoints Módulo 6 — Replicación Distribuida
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import Optional
from app.db.database import get_db
from app.services.replication_service import (
    register_node, get_nodes, deactivate_node,
    capture_replication_lag, simulate_lag_for_all_nodes,
    get_lag_history, get_replication_summary
)

router = APIRouter()


class NodeRequest(BaseModel):
    db_id:      int
    role:       str        # PRIMARY | REPLICA
    host:       str
    port:       int
    primary_id: Optional[int] = None


class LagRequest(BaseModel):
    lag_seconds: Optional[float] = None   # None = simular


# ── Nodos ──────────────────────────────────────────────────────────────────

@router.get("/nodes")
async def listar_nodos(db_id: Optional[int] = None,
                       db: AsyncSession = Depends(get_db)):
    """Lista todos los nodos de replicación activos"""
    return await get_nodes(db, db_id=db_id)


@router.post("/nodes")
async def registrar_nodo(req: NodeRequest, db: AsyncSession = Depends(get_db)):
    """Registra un nuevo nodo PRIMARY o REPLICA"""
    if req.role not in ("PRIMARY", "REPLICA"):
        raise HTTPException(status_code=400,
                            detail="role debe ser 'PRIMARY' o 'REPLICA'")
    node = await register_node(
        db, req.db_id, req.role, req.host, req.port, req.primary_id
    )
    return {"message": "Nodo registrado", "node": node}


@router.delete("/nodes/{node_id}")
async def desactivar_nodo(node_id: int, db: AsyncSession = Depends(get_db)):
    """Desactiva un nodo de replicación"""
    node = await deactivate_node(db, node_id)
    if not node:
        raise HTTPException(status_code=404, detail="Nodo no encontrado")
    return {"message": f"Nodo {node_id} desactivado"}


# ── Lag ────────────────────────────────────────────────────────────────────

@router.get("/lag/{node_id}")
async def historial_lag(node_id: int, limit: int = 20,
                        db: AsyncSession = Depends(get_db)):
    """Historial de lag de replicación para un nodo"""
    return await get_lag_history(db, node_id, limit=limit)


@router.post("/lag/{node_id}/capture")
async def capturar_lag(node_id: int, req: LagRequest,
                       db: AsyncSession = Depends(get_db)):
    """Captura el lag actual de un nodo (real o simulado)"""
    lag = await capture_replication_lag(db, node_id, req.lag_seconds)
    return {"message": "Lag capturado", "lag": lag}


@router.post("/lag/simulate")
async def simular_lag_todos(db: AsyncSession = Depends(get_db)):
    """Captura lag simulado para todos los nodos REPLICA activos"""
    lags = await simulate_lag_for_all_nodes(db)
    return {"message": f"Lag capturado para {len(lags)} nodos", "lags": lags}


# ── Resumen ────────────────────────────────────────────────────────────────

@router.get("/summary")
async def resumen_replicacion(db: AsyncSession = Depends(get_db)):
    """Estado global de la replicación: nodos, lag promedio, alertas"""
    return await get_replication_summary(db)
