from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, func
from app.db.database import Base

class TxLog(Base):
    __tablename__ = "tx_log"

    id         = Column(Integer, primary_key=True, index=True)
    db_id      = Column(Integer, ForeignKey("connections.id", ondelete="CASCADE"), nullable=False)
    session    = Column(String(100), nullable=False)
    operacion  = Column(String(10), nullable=False)
    inicio     = Column(DateTime, nullable=False)
    fin        = Column(DateTime, nullable=True)
    wait_time  = Column(Integer, default=0)
    lock_type  = Column(String(20), nullable=False)
    resolved   = Column(Boolean, default=False)
    created_at = Column(DateTime, server_default=func.now())