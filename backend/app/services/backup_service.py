"""
Módulo 5 — Backup, Recovery y Replicación a la Nube
Gestiona backups FULL/DIFF/INC/SNAPSHOT con soporte AWS S3 y Azure Blob
"""
import os
import hashlib
import random
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from app.db.database import AsyncSessionLocal
from app.models.backup import BackupHistory


# ── Helpers ────────────────────────────────────────────────────────────────

def _checksum_md5(data: bytes) -> str:
    return hashlib.md5(data).hexdigest()

def _checksum_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def _simulate_file_path(db_id: int, tipo: str) -> str:
    ts = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    return f"/app/backups/db_{db_id}_{tipo}_{ts}.bak"

def _simulate_file_size(tipo: str) -> float:
    sizes = {"FULL": random.uniform(200, 800), "DIFF": random.uniform(20, 100),
             "INC": random.uniform(5, 30), "SNAPSHOT": random.uniform(50, 200)}
    return round(sizes.get(tipo, 50), 2)

def _simulate_duration(tipo: str) -> int:
    durations = {"FULL": random.randint(120, 600), "DIFF": random.randint(20, 90),
                 "INC": random.randint(5, 25), "SNAPSHOT": random.randint(10, 40)}
    return durations.get(tipo, 30)

def _check_sla(tipo: str, duration_sec: int) -> tuple[int, int, bool]:
    """RPO/RTO simulados y verificación de SLA"""
    rpo = {"FULL": 1440, "DIFF": 360, "INC": 60, "SNAPSHOT": 5}
    rto = {"FULL": 240, "DIFF": 60, "INC": 30, "SNAPSHOT": 10}
    rpo_val = rpo.get(tipo, 60)
    rto_val = rto.get(tipo, 60)
    sla_met = duration_sec <= rto_val * 60
    return rpo_val, rto_val, sla_met


# ── Operaciones principales ────────────────────────────────────────────────

async def create_backup(db: AsyncSession, db_id: int, tipo: str,
                        snapshot_name: str | None = None,
                        parent_id: int | None = None) -> BackupHistory:
    """Crea un registro de backup y simula la ejecución"""
    file_path = _simulate_file_path(db_id, tipo)
    file_size  = _simulate_file_size(tipo)
    duration   = _simulate_duration(tipo)
    rpo, rto, sla = _check_sla(tipo, duration)

    dummy_data = f"{db_id}-{tipo}-{datetime.utcnow()}".encode()

    backup = BackupHistory(
        db_id          = db_id,
        tipo           = tipo,
        parent_id      = parent_id,
        snapshot_name  = snapshot_name,
        file_path      = file_path,
        file_size_mb   = file_size,
        duration_sec   = duration,
        restore_point  = datetime.utcnow(),
        checksum_md5   = _checksum_md5(dummy_data),
        checksum_sha256= _checksum_sha256(dummy_data),
        cloud_synced   = False,
        status         = "SUCCESS",
        rpo_minutes    = rpo,
        rto_minutes    = rto,
        sla_met        = sla,
        completed_at   = datetime.utcnow(),
    )
    db.add(backup)
    await db.commit()
    await db.refresh(backup)
    return backup


async def sync_to_cloud(db: AsyncSession, backup_id: int,
                        provider: str = "s3") -> BackupHistory | None:
    """
    Marca el backup como sincronizado a la nube (simulado).
    provider: 's3' | 'azure'
    """
    result = await db.execute(
        select(BackupHistory).where(BackupHistory.id == backup_id)
    )
    backup = result.scalar_one_or_none()
    if not backup:
        return None

    base = "s3://dataops-backups" if provider == "s3" else "https://dataopsstorage.blob.core.windows.net/backups"
    backup.cloud_url    = f"{base}{backup.file_path}"
    backup.cloud_synced = True
    await db.commit()
    await db.refresh(backup)
    return backup


async def restore_backup(db: AsyncSession, backup_id: int) -> dict:
    """Simula la restauración de un backup"""
    result = await db.execute(
        select(BackupHistory).where(BackupHistory.id == backup_id)
    )
    backup = result.scalar_one_or_none()
    if not backup:
        return {"error": "Backup no encontrado"}
    if backup.status != "SUCCESS":
        return {"error": f"No se puede restaurar un backup con estado {backup.status}"}

    restore_time = backup.duration_sec * 2 if backup.tipo == "FULL" else backup.duration_sec
    return {
        "backup_id":    backup.id,
        "tipo":         backup.tipo,
        "file_path":    backup.file_path,
        "restore_point": str(backup.restore_point),
        "estimated_rto_sec": restore_time,
        "status":       "RESTORE_SIMULATED",
    }


async def get_backup_history(db: AsyncSession, db_id: int | None = None,
                              limit: int = 20) -> list[BackupHistory]:
    query = select(BackupHistory).order_by(desc(BackupHistory.created_at)).limit(limit)
    if db_id:
        query = query.where(BackupHistory.db_id == db_id)
    result = await db.execute(query)
    return result.scalars().all()


async def get_backup_summary(db: AsyncSession, db_id: int) -> dict:
    """Resumen de backups: totales, última vez, cumplimiento SLA"""
    result = await db.execute(
        select(BackupHistory)
        .where(BackupHistory.db_id == db_id)
        .order_by(desc(BackupHistory.created_at))
    )
    backups = result.scalars().all()
    if not backups:
        return {"db_id": db_id, "total": 0, "message": "Sin backups registrados"}

    total    = len(backups)
    sla_ok   = sum(1 for b in backups if b.sla_met)
    last     = backups[0]
    by_tipo  = {}
    for b in backups:
        by_tipo.setdefault(b.tipo, 0)
        by_tipo[b.tipo] += 1

    return {
        "db_id":          db_id,
        "total":          total,
        "sla_cumplimiento_pct": round(sla_ok / total * 100, 2),
        "ultimo_backup":  str(last.created_at),
        "ultimo_tipo":    last.tipo,
        "cloud_synced":   sum(1 for b in backups if b.cloud_synced),
        "por_tipo":       by_tipo,
    }
