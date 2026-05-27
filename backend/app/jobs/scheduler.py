"""
Scheduler — jobs planificados
Health check cada 60s (Módulo 2)
Evaluación alertas cada 30s (Módulo 9)
"""
from apscheduler.schedulers.asyncio import AsyncIOScheduler

scheduler = AsyncIOScheduler()

def start_scheduler():
    # Los jobs se van a agregar módulo a módulo
    # Ejemplo: scheduler.add_job(health_check_job, 'interval', seconds=60)
    scheduler.start()
    print("✅ Scheduler iniciado — jobs se agregan por módulo")
