"""
Lógica de negocio — Módulo 1
Registrar, listar, eliminar conexiones
"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.connection import Connection
from app.schemas.connection import ConnectionCreate
from app.core.security import encrypt_password
import psycopg2
import pyodbc

async def create_connection(db: AsyncSession, data: ConnectionCreate) -> Connection:
    # Cifrar contraseña antes de guardar
    password_cifrada = encrypt_password(data.password)

    # Probar conectividad antes de registrar
    status = test_connectivity(data)

    conn = Connection(
        nombre        = data.nombre,
        motor         = data.motor,
        host          = data.host,
        port          = data.port,
        database_name = data.database_name,
        user_name     = data.user_name,
        password_hash = password_cifrada,
        status        = status,
    )
    db.add(conn)
    await db.commit()
    await db.refresh(conn)
    return conn

async def get_connections(db: AsyncSession) -> list[Connection]:
    result = await db.execute(select(Connection).order_by(Connection.created_at.desc()))
    return result.scalars().all()

async def get_connection_by_id(db: AsyncSession, conn_id: int) -> Connection | None:
    result = await db.execute(select(Connection).where(Connection.id == conn_id))
    return result.scalar_one_or_none()

async def delete_connection(db: AsyncSession, conn_id: int) -> bool:
    conn = await get_connection_by_id(db, conn_id)
    if not conn:
        return False
    await db.delete(conn)
    await db.commit()
    return True

def test_connectivity(data: ConnectionCreate) -> str:
    """Prueba la conexión real al motor — retorna ACTIVE o ERROR"""
    try:
        if data.motor == "PostgreSQL":
            conn = psycopg2.connect(
                host=data.host, port=data.port,
                dbname=data.database_name,
                user=data.user_name, password=data.password,
                connect_timeout=5
            )
            conn.close()

        elif data.motor == "SQLServer":
            conn_str = (
                f"DRIVER={{ODBC Driver 17 for SQL Server}};"
                f"SERVER={data.host},{data.port};"
                f"DATABASE={data.database_name};"
                f"UID={data.user_name};PWD={data.password};"
                f"Connection Timeout=5"
            )
            conn = pyodbc.connect(conn_str)
            conn.close()

        return "ACTIVE"
    except Exception:
        return "ERROR"