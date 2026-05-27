"""
Scheduler — jobs planificados
"""
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from app.services.health_check_service import run_health_check

scheduler = AsyncIOScheduler()

def start_scheduler():
    scheduler.add_job(
        run_health_check,
        'interval',
        seconds=60,
        id='health_check',
        replace_existing=True
    )
    scheduler.start()
    print("✅ Scheduler iniciado — Health Check cada 60 segundos")