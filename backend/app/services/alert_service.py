"""
Módulo 9 — Motor de Alertas
Evalúa métricas contra reglas configurables y dispara alertas sin redeployar
"""
import random
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from app.models.alert import AlertRule, AlertLog


# ── Reglas ────────────────────────────────────────────────────────────────

async def get_rules(db: AsyncSession, only_active: bool = True) -> list[AlertRule]:
    query = select(AlertRule)
    if only_active:
        query = query.where(AlertRule.is_active == True)
    result = await db.execute(query)
    return result.scalars().all()


async def create_rule(db: AsyncSession, nombre: str, metric: str,
                      condition_op: str, threshold_value: float,
                      severity: str, action_email: bool = False,
                      action_dashboard: bool = True) -> AlertRule:
    """Crea una regla nueva sin redeployar"""
    rule = AlertRule(
        nombre=nombre, metric=metric, condition_op=condition_op,
        threshold_value=threshold_value, severity=severity,
        action_email=action_email, action_dashboard=action_dashboard,
    )
    db.add(rule)
    await db.commit()
    await db.refresh(rule)
    return rule


async def update_rule(db: AsyncSession, rule_id: int, **kwargs) -> AlertRule | None:
    result = await db.execute(select(AlertRule).where(AlertRule.id == rule_id))
    rule = result.scalar_one_or_none()
    if not rule:
        return None
    for k, v in kwargs.items():
        if hasattr(rule, k):
            setattr(rule, k, v)
    rule.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(rule)
    return rule


async def delete_rule(db: AsyncSession, rule_id: int) -> bool:
    result = await db.execute(select(AlertRule).where(AlertRule.id == rule_id))
    rule = result.scalar_one_or_none()
    if not rule:
        return False
    await db.delete(rule)
    await db.commit()
    return True


# ── Motor de evaluación ───────────────────────────────────────────────────

def _evaluate(value: float, op: str, threshold: float) -> bool:
    ops = {">": value > threshold, "<": value < threshold,
           ">=": value >= threshold, "<=": value <= threshold,
           "=": value == threshold}
    return ops.get(op, False)


async def evaluate_metrics(db: AsyncSession, db_id: int,
                            metrics: dict) -> list[AlertLog]:
    """
    Evalúa un dict de métricas contra todas las reglas activas.
    metrics ejemplo: {"cpu": 90, "deadlocks": 5, "disk_usage_pct": 88}
    Retorna las alertas disparadas.
    """
    rules = await get_rules(db, only_active=True)
    fired = []

    for rule in rules:
        metric_val = metrics.get(rule.metric)
        if metric_val is None:
            continue
        if _evaluate(float(metric_val), rule.condition_op, float(rule.threshold_value)):
            msg = (f"[{rule.severity}] {rule.nombre}: "
                   f"{rule.metric} {rule.condition_op} {rule.threshold_value} "
                   f"(valor actual: {metric_val})")
            log = AlertLog(
                rule_id         = rule.id,
                db_id           = db_id,
                condition_value = metric_val,
                severity        = rule.severity,
                message         = msg,
                notified_email  = rule.action_email,
            )
            db.add(log)
            fired.append(log)

    if fired:
        await db.commit()
    return fired


async def simulate_alerts(db: AsyncSession, db_id: int) -> list[AlertLog]:
    """Simula métricas críticas para demostrar el motor de alertas"""
    simulated_metrics = {
        "cpu":             random.uniform(70, 95),
        "deadlocks":       random.randint(0, 6),
        "disk_usage_pct":  random.uniform(75, 95),
        "connections":     random.randint(80, 130),
        "lag_seconds":     random.uniform(2, 25),
        "backup_failed":   random.choice([0, 0, 0, 1]),   # 25% falla
    }
    return await evaluate_metrics(db, db_id, simulated_metrics)


# ── Log de alertas ────────────────────────────────────────────────────────

async def get_alert_log(db: AsyncSession, db_id: int | None = None,
                        only_unresolved: bool = False,
                        limit: int = 50) -> list[AlertLog]:
    query = select(AlertLog).order_by(desc(AlertLog.created_at)).limit(limit)
    if db_id:
        query = query.where(AlertLog.db_id == db_id)
    if only_unresolved:
        query = query.where(AlertLog.resolved == False)
    result = await db.execute(query)
    return result.scalars().all()


async def resolve_alert(db: AsyncSession, alert_id: int) -> AlertLog | None:
    result = await db.execute(select(AlertLog).where(AlertLog.id == alert_id))
    alert = result.scalar_one_or_none()
    if not alert:
        return None
    alert.resolved    = True
    alert.resolved_at = datetime.utcnow()
    await db.commit()
    await db.refresh(alert)
    return alert


async def resolve_all_alerts(db: AsyncSession, db_id: int) -> int:
    """Resuelve todas las alertas pendientes de una conexión"""
    result = await db.execute(
        select(AlertLog).where(AlertLog.db_id == db_id, AlertLog.resolved == False)
    )
    alerts = result.scalars().all()
    for a in alerts:
        a.resolved    = True
        a.resolved_at = datetime.utcnow()
    await db.commit()
    return len(alerts)


async def get_alert_summary(db: AsyncSession) -> dict:
    result = await db.execute(select(AlertLog).order_by(desc(AlertLog.created_at)).limit(200))
    logs = result.scalars().all()
    if not logs:
        return {"total": 0, "unresolved": 0, "critical": 0, "warning": 0}
    return {
        "total":      len(logs),
        "unresolved": sum(1 for a in logs if not a.resolved),
        "critical":   sum(1 for a in logs if a.severity == "CRITICAL"),
        "warning":    sum(1 for a in logs if a.severity == "WARNING"),
        "resolved":   sum(1 for a in logs if a.resolved),
    }
