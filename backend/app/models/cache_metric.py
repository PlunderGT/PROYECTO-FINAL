"""
Modelo Módulo 7 — Cache Metrics
"""
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from app.db.database import Base
from datetime import datetime


class CacheMetric(Base):
    __tablename__ = "cache_metrics"

    id          = Column(Integer, primary_key=True, index=True)
    db_id       = Column(Integer, ForeignKey("connections.id", ondelete="SET NULL"), nullable=True)
    cache_key   = Column(String(500), nullable=False)
    hit         = Column(Boolean, nullable=False)       # TRUE = cache hit
    duration_ms = Column(Integer, nullable=False)
    ttl_seconds = Column(Integer, nullable=True)
    captured_at = Column(DateTime, nullable=False, default=datetime.utcnow)
