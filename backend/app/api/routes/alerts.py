"""
Endpoints Módulo 9 — Motor de Alertas
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import Optional
from app.db.database import get_db
from app.services.alert_service import (
    get_rules, create_rule, update_rule, delete_rule,
    evaluate_metrics, simulate_alerts,
    get_alert_log, resolve_alert, resolve_all_alerts, get_alert_summary
)

router = APIRouter()


class RuleCreate(BaseModel):
    nombre:           str
    metric:           str        # cpu | deadlocks | backup_failed | lag_seconds | disk_usage_pct | connections
    condition_op:     str        # > < >= <= =
    threshold_value:  float
    severity:         str        # WARNING | CRITICAL
    action_email:     bool = False
    action_dashboard: bool = True


class RuleUpdate(BaseModel):
    nombre:           Optional[str]   = None
    threshold_value:  Optional[float] = None
    severity:         Optional[str]   = None
    action_email:     Optional[bool]  = None
    action_dashboard: Optional[bool]  = None
    is_active:        Optional[bool]  = None


class MetricsPayload(BaseModel):
    db_id:   int
    metrics: dict   # {"cpu": 90.5, "deadlocks": 4, ...}


# ── Reglas ────────────────────────────────────────────────────────────────

@router.get("/rules")
async def listar_reglas(only_active: bool = True,
                        db: AsyncSession = Depends(get_db)):
    """Lista las reglas de alerta configuradas"""
    return await get_rules(db, only_active=only_active)


@router.post("/rules")
async def crear_regla(req: RuleCreate, db: AsyncSession = Depends(get_db)):
    """Crea una nueva regla sin redeployar la aplicación"""
    ops_validos = {">", "<", ">=", "<=", "="}
    if req.condition_op not in ops_validos:
        raise HTTPException(status_code=400,
                            detail=f"condition_op debe ser uno de: {ops_validos}")
    if req.severity not in ("WARNING", "CRITICAL"):
        raise HTTPException(status_code=400,
                            detail="severity debe ser 'WARNING' o 'CRITICAL'")
    rule = await create_rule(
        db, req.nombre, req.metric, req.condition_op,
        req.threshold_value, req.severity,
        req.action_email, req.action_dashboard
    )
    return {"message": "Regla creada", "rule": rule}


@router.put("/rules/{rule_id}")
async def actualizar_regla(rule_id: int, req: RuleUpdate,
                           db: AsyncSession = Depends(get_db)):
    """Actualiza una regla existente (umbral, severidad, activación)"""
    updates = {k: v for k, v in req.model_dump().items() if v is not None}
    rule = await update_rule(db, rule_id, **updates)
    if not rule:
        raise HTTPException(status_code=404, detail="Regla no encontrada")
    return {"message": "Regla actualizada", "rule": rule}


@router.delete("/rules/{rule_id}")
async def eliminar_regla(rule_id: int, db: AsyncSession = Depends(get_db)):
    """Elimina una regla de alerta"""
    ok = await delete_rule(db, rule_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Regla no encontrada")
    return {"message": f"Regla {rule_id} eliminada"}


# ── Evaluación ────────────────────────────────────────────────────────────

@router.post("/evaluate")
async def evaluar_metricas(req: MetricsPayload,
                           db: AsyncSession = Depends(get_db)):
    """
    Evalúa métricas reales contra las reglas activas y dispara alertas.
    Body: {"db_id": 1, "metrics": {"cpu": 90, "deadlocks": 5}}
    """
    fired = await evaluate_metrics(db, req.db_id, req.metrics)
    return {
        "message": f"{len(fired)} alerta(s) disparada(s)",
        "alerts":  fired
    }


@router.post("/simulate/{db_id}")
async def simular_alertas(db_id: int, db: AsyncSession = Depends(get_db)):
    """Simula métricas críticas para demostrar el motor de alertas"""
    fired = await simulate_alerts(db, db_id)
    return {
        "message": f"{len(fired)} alerta(s) simulada(s)",
        "alerts":  fired
    }


# ── Log de alertas ────────────────────────────────────────────────────────

@router.get("/")
async def listar_alertas(db_id: Optional[int] = None,
                         only_unresolved: bool = False,
                         limit: int = 50,
                         db: AsyncSession = Depends(get_db)):
    """Lista el historial de alertas disparadas"""
    return await get_alert_log(db, db_id=db_id,
                                only_unresolved=only_unresolved, limit=limit)


@router.get("/summary")
async def resumen_alertas(db: AsyncSession = Depends(get_db)):
    """Totales de alertas: críticas, warnings, resueltas y pendientes"""
    return await get_alert_summary(db)


@router.post("/resolve/{alert_id}")
async def resolver_alerta(alert_id: int, db: AsyncSession = Depends(get_db)):
    """Marca una alerta individual como resuelta"""
    alert = await resolve_alert(db, alert_id)
    if not alert:
        raise HTTPException(status_code=404, detail="Alerta no encontrada")
    return {"message": f"Alerta {alert_id} resuelta", "alert": alert}


@router.post("/resolve-all/{db_id}")
async def resolver_todas(db_id: int, db: AsyncSession = Depends(get_db)):
    """Resuelve todas las alertas pendientes de una conexión"""
    count = await resolve_all_alerts(db, db_id)
    return {"message": f"{count} alerta(s) resueltas para conexión {db_id}"}
