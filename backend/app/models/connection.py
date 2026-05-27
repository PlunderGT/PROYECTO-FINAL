"""
Modelo SQLAlchemy — tabla CONNECTIONS
"""
from sqlalchemy import Column, Integer, String, DateTime, func
from app.db.database import Base

class Connection(Base):
    __tablename__ = "connections"

    id            = Column(Integer, primary_key=True, index=True)
    nombre        = Column(String(100), nullable=False)
    motor         = Column(String(20),  nullable=False)
    host          = Column(String(255), nullable=False)
    port          = Column(Integer,     nullable=False)
    database_name = Column(String(100), nullable=False)
    user_name     = Column(String(100), nullable=False)
    password_hash = Column(String,      nullable=False)
    status        = Column(String(10),  nullable=False, default="INACTIVE")
    created_at    = Column(DateTime,    server_default=func.now())
    updated_at    = Column(DateTime,    server_default=func.now(), onupdate=func.now())