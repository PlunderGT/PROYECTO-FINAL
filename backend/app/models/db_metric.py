"""
Modelo SQLAlchemy — tabla DB_METRICS
"""
from sqlalchemy import Column, Integer, Numeric, String, DateTime, ForeignKey, func
from app.db.database import Base

class DbMetric(Base):
    __tablename__ = "db_metrics"

    id            = Column(Integer, primary_key=True, index=True)
    db_id         = Column(Integer, ForeignKey("connections.id", ondelete="CASCADE"), nullable=False)
    cpu           = Column(Numeric(5,2), nullable=False, default=0)
    memory        = Column(Numeric(5,2), nullable=False, default=0)
    connections   = Column(Integer, nullable=False, default=0)
    locks         = Column(Integer, nullable=False, default=0)
    deadlocks     = Column(Integer, nullable=False, default=0)
    disk_usage    = Column(Numeric(12,2), nullable=False, default=0)
    health_status = Column(String(10), nullable=False, default="HEALTHY")
    capture_time  = Column(DateTime, server_default=func.now())