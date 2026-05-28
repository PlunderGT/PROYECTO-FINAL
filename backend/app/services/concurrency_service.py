"""
Módulo 4 — Concurrencia y Deadlocks
Simula 100 usuarios concurrentes y detecta deadlocks
"""
import asyncio
import random
import uuid
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.database import AsyncSessionLocal
from app.models.tx_log import TxLog

OPERATIONS = ["INSERT", "UPDATE", "DELETE", "SELECT"]
LOCK_TYPES = ["SHARED", "EXCLUSIVE", "SHARED", "SHARED", "EXCLUSIVE", "DEADLOCK", "TIMEOUT"]

async def simulate_concurrent_users(db_id: int, num_users: int = 100):
    """Simula N usuarios concurrentes con operaciones mixtas"""
    print(f"🔄 Iniciando simulación de {num_users} usuarios concurrentes...")
    
    tasks = []
    for i in range(num_users):
        task = simulate_user_session(db_id, f"session_{i}_{uuid.uuid4().hex[:6]}")
        tasks.append(task)
    
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    deadlocks = sum(1 for r in results if isinstance(r, dict) and r.get("lock_type") == "DEADLOCK")
    print(f"✅ Simulación completa — {num_users} usuarios, {deadlocks} deadlocks detectados")
    
    return {
        "users_simulated": num_users,
        "deadlocks_detected": deadlocks,
        "completed": len([r for r in results if not isinstance(r, Exception)])
    }

async def simulate_user_session(db_id: int, session_id: str) -> dict:
    """Simula una sesión de usuario con operaciones mixtas"""
    async with AsyncSessionLocal() as db:
        operacion = random.choice(OPERATIONS)
        lock_type = random.choice(LOCK_TYPES)
        wait_time = random.randint(0, 500)
        inicio = datetime.now()

        # Simular tiempo de operación
        await asyncio.sleep(random.uniform(0.01, 0.1))

        fin = datetime.now()

        tx = TxLog(
            db_id     = db_id,
            session   = session_id,
            operacion = operacion,
            inicio    = inicio,
            fin       = fin,
            wait_time = wait_time,
            lock_type = lock_type,
            resolved  = lock_type not in ["DEADLOCK", "TIMEOUT"],
        )
        db.add(tx)
        await db.commit()

        return {
            "session": session_id,
            "operacion": operacion,
            "lock_type": lock_type,
            "wait_time": wait_time,
        }

async def get_deadlocks(db: AsyncSession, db_id: int = None):
    """Obtiene deadlocks detectados"""
    query = select(TxLog).where(TxLog.lock_type == "DEADLOCK")
    if db_id:
        query = query.where(TxLog.db_id == db_id)
    result = await db.execute(query.order_by(TxLog.created_at.desc()).limit(50))
    return result.scalars().all()

async def get_tx_summary(db: AsyncSession):
    """Resumen de transacciones por tipo de lock"""
    result = await db.execute(select(TxLog).order_by(TxLog.created_at.desc()).limit(200))
    txs = result.scalars().all()
    
    summary = {"SHARED": 0, "EXCLUSIVE": 0, "DEADLOCK": 0, "TIMEOUT": 0}
    for tx in txs:
        if tx.lock_type in summary:
            summary[tx.lock_type] += 1
    
    return {
        "total_transactions": len(txs),
        "lock_summary": summary,
        "deadlock_rate": f"{(summary['DEADLOCK'] / len(txs) * 100):.1f}%" if txs else "0%"
    }