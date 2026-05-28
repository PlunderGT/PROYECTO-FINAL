"""
Endpoints Módulo 5 — Backup, Recovery y Replicación a la Nube
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import Optional
from app.db.database import get_db
from app.services.backup_service import (
    create_backup, sync_to_cloud, restore_backup,
    get_backup_history, get_backup_summary
)

router = APIRouter()


class BackupRequest(BaseModel):
    db_id:         int
    tipo:          str  # FULL | DIFF | INC | SNAPSHOT
    snapshot_name: Optional[str] = None
    parent_id:     Optional[int] = None


class SyncRequest(BaseModel):
    provider: str = "s3"  # s3 | azure


# ── Endpoints ──────────────────────────────────────────────────────────────

@router.get("/")
async def listar_backups(db_id: Optional[int] = None, limit: int = 20,
                         db: AsyncSession = Depends(get_db)):
    """Lista el historial de backups, opcionalmente filtrado por conexión"""
    backups = await get_backup_history(db, db_id=db_id, limit=limit)
    return backups


@router.get("/summary/{db_id}")
async def resumen_backups(db_id: int, db: AsyncSession = Depends(get_db)):
    """Resumen de backups y cumplimiento de SLA para una conexión"""
    return await get_backup_summary(db, db_id)


@router.post("/create")
async def crear_backup(req: BackupRequest, db: AsyncSession = Depends(get_db)):
    """
    Ejecuta un backup del tipo especificado.
    tipos válidos: FULL, DIFF, INC, SNAPSHOT
    """
    tipos_validos = {"FULL", "DIFF", "INC", "SNAPSHOT"}
    if req.tipo not in tipos_validos:
        raise HTTPException(status_code=400,
                            detail=f"Tipo inválido. Usa: {tipos_validos}")
    backup = await create_backup(
        db, req.db_id, req.tipo, req.snapshot_name, req.parent_id
    )
    return {"message": f"Backup {req.tipo} creado exitosamente", "backup": backup}


@router.post("/sync/{backup_id}")
async def sincronizar_nube(backup_id: int, req: SyncRequest,
                           db: AsyncSession = Depends(get_db)):
    """Sube el backup a AWS S3 o Azure Blob Storage"""
    if req.provider not in ("s3", "azure"):
        raise HTTPException(status_code=400, detail="provider debe ser 's3' o 'azure'")
    backup = await sync_to_cloud(db, backup_id, req.provider)
    if not backup:
        raise HTTPException(status_code=404, detail="Backup no encontrado")
    return {"message": f"Backup sincronizado a {req.provider.upper()}", "cloud_url": backup.cloud_url}


@router.post("/restore/{backup_id}")
async def restaurar_backup(backup_id: int, db: AsyncSession = Depends(get_db)):
    """Simula la restauración de un backup existente"""
    result = await restore_backup(db, backup_id)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result
