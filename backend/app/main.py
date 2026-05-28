"""
DataOps Control Center — Punto de entrada FastAPI
Todos los módulos registrados (1 al 9, sin duplicados)
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import make_asgi_app

from app.core.config import settings
from app.api.routes import (
    connections, metrics, queries, concurrency,
    backups, replication, cache, bi, alerts
)
from app.jobs.scheduler import start_scheduler

app = FastAPI(
    title="DataOps Control Center",
    description="Plataforma inteligente de monitoreo de bases de datos",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Métricas Prometheus en /metrics
metrics_app = make_asgi_app()
app.mount("/metrics", metrics_app)

# ── Rutas — un router por módulo, sin duplicados ──────────────────────────
app.include_router(connections.router,  prefix="/api/connections",  tags=["Módulo 1 — Conexiones"])
app.include_router(metrics.router,      prefix="/api/metrics",      tags=["Módulo 2 — Health Check"])
app.include_router(queries.router,      prefix="/api/queries",      tags=["Módulo 3 — Slow Queries"])
app.include_router(concurrency.router,  prefix="/api/concurrency",  tags=["Módulo 4 — Concurrencia"])
app.include_router(backups.router,      prefix="/api/backups",      tags=["Módulo 5 — Backups"])
app.include_router(replication.router,  prefix="/api/replication",  tags=["Módulo 6 — Replicación"])
app.include_router(cache.router,        prefix="/api/cache",        tags=["Módulo 7 — Redis Cache"])
app.include_router(bi.router,           prefix="/api/bi",           tags=["Módulo 8 — Business Intelligence"])
app.include_router(alerts.router,       prefix="/api/alerts",       tags=["Módulo 9 — Alertas"])


@app.on_event("startup")
async def startup():
    """Inicia el scheduler de jobs (health check cada 60s, alertas, etc.)"""
    start_scheduler()


@app.get("/", tags=["Health"])
def root():
    return {"status": "ok", "app": "DataOps Control Center"}
