"""
Modelo Módulo 5 — Backup History
"""
from sqlalchemy import Column, Integer, String, Numeric, Boolean, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.db.database import Base
from datetime import datetime


class BackupHistory(Base):
    __tablename__ = "backup_history"

    id              = Column(Integer, primary_key=True, index=True)
    db_id           = Column(Integer, ForeignKey("connections.id", ondelete="CASCADE"), nullable=False)
    tipo            = Column(String(10), nullable=False)  # FULL | DIFF | INC | SNAPSHOT
    parent_id       = Column(Integer, ForeignKey("backup_history.id"), nullable=True)
    snapshot_name   = Column(String(100), nullable=True)
    file_path       = Column(Text, nullable=False)
    file_size_mb    = Column(Numeric(12, 2), nullable=True)
    duration_sec    = Column(Integer, nullable=True)
    restore_point   = Column(DateTime, nullable=True)
    cloud_url       = Column(Text, nullable=True)
    checksum_md5    = Column(String(64), nullable=True)
    checksum_sha256 = Column(String(128), nullable=True)
    cloud_synced    = Column(Boolean, nullable=False, default=False)
    status          = Column(String(10), nullable=False, default="PENDING")
    error_message   = Column(Text, nullable=True)
    rpo_minutes     = Column(Integer, nullable=True)
    rto_minutes     = Column(Integer, nullable=True)
    sla_met         = Column(Boolean, nullable=True)
    created_at      = Column(DateTime, nullable=False, default=datetime.utcnow)
    completed_at    = Column(DateTime, nullable=True)
