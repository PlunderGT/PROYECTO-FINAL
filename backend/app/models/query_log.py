from sqlalchemy import Column, Integer, String, Numeric, Text, DateTime, ForeignKey, func
from app.db.database import Base

class QueryLog(Base):
    __tablename__ = "query_log"

    id             = Column(Integer, primary_key=True, index=True)
    db_id          = Column(Integer, ForeignKey("connections.id", ondelete="CASCADE"), nullable=False)
    query_text     = Column(Text, nullable=False)
    duration_ms    = Column(Integer, nullable=False)
    rows_returned  = Column(Integer, default=0)
    index_used     = Column(String(255), nullable=True)
    execution_plan = Column(Text, nullable=True)
    classification = Column(String(10), nullable=False)
    created_at     = Column(DateTime, server_default=func.now())