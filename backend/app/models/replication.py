"""
Modelos Módulo 6 — Replicación Distribuida
"""
from sqlalchemy import Column, Integer, String, Boolean, Numeric, DateTime, ForeignKey
from app.db.database import Base
from datetime import datetime


class ReplicationNode(Base):
    __tablename__ = "replication_nodes"

    id         = Column(Integer, primary_key=True, index=True)
    db_id      = Column(Integer, ForeignKey("connections.id", ondelete="CASCADE"), nullable=False)
    role       = Column(String(10), nullable=False)   # PRIMARY | REPLICA
    primary_id = Column(Integer, ForeignKey("replication_nodes.id"), nullable=True)
    host       = Column(String(255), nullable=False)
    port       = Column(Integer, nullable=False)
    is_active  = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)


class ReplicationLag(Base):
    __tablename__ = "replication_lag"

    id          = Column(Integer, primary_key=True, index=True)
    node_id     = Column(Integer, ForeignKey("replication_nodes.id", ondelete="CASCADE"), nullable=False)
    lag_seconds = Column(Numeric(8, 2), nullable=False)
    lag_status  = Column(String(15), nullable=False)  # ACCEPTABLE | WARNING | CRITICAL
    captured_at = Column(DateTime, nullable=False, default=datetime.utcnow)
