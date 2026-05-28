"""
Modelos Módulo 9 — Motor de Alertas
Tablas: alert_rules (reglas configurables) y alert_log (alertas disparadas)
"""
from sqlalchemy import Column, Integer, String, Numeric, Boolean, Text, DateTime, ForeignKey
from app.db.database import Base
from datetime import datetime


class AlertRule(Base):
    __tablename__ = "alert_rules"

    id               = Column(Integer, primary_key=True, index=True)
    nombre           = Column(String(100), nullable=False)
    metric           = Column(String(50),  nullable=False)   # cpu, deadlocks, backup_failed, etc.
    condition_op     = Column(String(5),   nullable=False)   # > < >= <= =
    threshold_value  = Column(Numeric(10, 2), nullable=False)
    severity         = Column(String(10),  nullable=False)   # WARNING | CRITICAL
    action_email     = Column(Boolean, nullable=False, default=False)
    action_dashboard = Column(Boolean, nullable=False, default=True)
    is_active        = Column(Boolean, nullable=False, default=True)
    created_at       = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at       = Column(DateTime, nullable=False, default=datetime.utcnow)


class AlertLog(Base):
    __tablename__ = "alert_log"

    id              = Column(Integer, primary_key=True, index=True)
    rule_id         = Column(Integer, ForeignKey("alert_rules.id"), nullable=False)
    db_id           = Column(Integer, ForeignKey("connections.id", ondelete="CASCADE"), nullable=False)
    condition_value = Column(Numeric(10, 2), nullable=False)   # valor que disparó la alerta
    severity        = Column(String(10), nullable=False)
    message         = Column(Text, nullable=False)
    resolved        = Column(Boolean, nullable=False, default=False)
    resolved_at     = Column(DateTime, nullable=True)
    notified_email  = Column(Boolean, nullable=False, default=False)
    created_at      = Column(DateTime, nullable=False, default=datetime.utcnow)
