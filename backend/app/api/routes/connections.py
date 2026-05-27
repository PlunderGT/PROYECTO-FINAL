"""
Endpoints Módulo 1 — Registro de motores
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.database import get_db
from app.schemas.connection import ConnectionCreate, ConnectionResponse
from app.services.connection_service import (
    create_connection, get_connections,
    get_connection_by_id, delete_connection
)

router = APIRouter()

@router.post("/", response_model=ConnectionResponse, status_code=201)
async def registrar_conexion(data: ConnectionCreate, db: AsyncSession = Depends(get_db)):
    """Registra un nuevo motor de BD y prueba conectividad"""
    return await create_connection(db, data)

@router.get("/", response_model=list[ConnectionResponse])
async def listar_conexiones(db: AsyncSession = Depends(get_db)):
    """Lista todas las conexiones registradas"""
    return await get_connections(db)

@router.get("/{conn_id}", response_model=ConnectionResponse)
async def obtener_conexion(conn_id: int, db: AsyncSession = Depends(get_db)):
    """Obtiene una conexión por ID"""
    conn = await get_connection_by_id(db, conn_id)
    if not conn:
        raise HTTPException(status_code=404, detail="Conexión no encontrada")
    return conn

@router.delete("/{conn_id}", status_code=204)
async def eliminar_conexion(conn_id: int, db: AsyncSession = Depends(get_db)):
    """Elimina una conexión registrada"""
    deleted = await delete_connection(db, conn_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Conexión no encontrada")