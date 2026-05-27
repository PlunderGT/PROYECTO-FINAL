-- ============================================================
--  DataOps Control Center — Schema completo
--  Base de datos: PostgreSQL
--  Proyecto: Práctica Final BD II
-- ============================================================

-- Extensión para cifrado (credenciales)
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- ============================================================
-- MÓDULO 1 — Registro de motores de base de datos
-- ============================================================

CREATE TABLE connections (
    id            SERIAL PRIMARY KEY,
    nombre        VARCHAR(100)  NOT NULL,
    motor         VARCHAR(20)   NOT NULL CHECK (motor IN ('Oracle','SQLServer','PostgreSQL')),
    host          VARCHAR(255)  NOT NULL,
    port          INTEGER       NOT NULL,
    database_name VARCHAR(100)  NOT NULL,
    user_name     VARCHAR(100)  NOT NULL,
    -- Contraseña cifrada con pgcrypto (NUNCA texto plano)
    password_hash TEXT          NOT NULL,
    status        VARCHAR(10)   NOT NULL DEFAULT 'INACTIVE'
                                CHECK (status IN ('ACTIVE','INACTIVE','ERROR')),
    created_at    TIMESTAMP     NOT NULL DEFAULT NOW(),
    updated_at    TIMESTAMP     NOT NULL DEFAULT NOW()
);

COMMENT ON TABLE  connections              IS 'Registro de motores de BD monitoreados';
COMMENT ON COLUMN connections.password_hash IS 'Almacenada con pgp_sym_encrypt — nunca texto plano';

-- ============================================================
-- MÓDULO 2 — Health Check automático
-- ============================================================

CREATE TABLE db_metrics (
    id           SERIAL PRIMARY KEY,
    db_id        INTEGER       NOT NULL REFERENCES connections(id) ON DELETE CASCADE,
    cpu          NUMERIC(5,2)  NOT NULL CHECK (cpu    BETWEEN 0 AND 100),
    memory       NUMERIC(5,2)  NOT NULL CHECK (memory BETWEEN 0 AND 100),
    connections  INTEGER       NOT NULL DEFAULT 0,
    locks        INTEGER       NOT NULL DEFAULT 0,
    deadlocks    INTEGER       NOT NULL DEFAULT 0,
    disk_usage   NUMERIC(12,2) NOT NULL DEFAULT 0,   -- en MB
    -- Estado calculado según umbrales
    health_status VARCHAR(10)  NOT NULL DEFAULT 'HEALTHY'
                               CHECK (health_status IN ('HEALTHY','WARNING','CRITICAL')),
    capture_time  TIMESTAMP    NOT NULL DEFAULT NOW()
);

-- Tabla de umbrales configurables (sin redeploy)
CREATE TABLE health_thresholds (
    id              SERIAL PRIMARY KEY,
    db_id           INTEGER      REFERENCES connections(id) ON DELETE CASCADE,
    metric          VARCHAR(50)  NOT NULL,   -- 'cpu', 'memory', 'connections', etc.
    warning_value   NUMERIC(10,2) NOT NULL,
    critical_value  NUMERIC(10,2) NOT NULL,
    updated_at      TIMESTAMP    NOT NULL DEFAULT NOW()
);

-- ============================================================
-- MÓDULO 3 — Slow Query Analyzer
-- ============================================================

CREATE TABLE query_log (
    id              SERIAL PRIMARY KEY,
    db_id           INTEGER      NOT NULL REFERENCES connections(id) ON DELETE CASCADE,
    query_text      TEXT         NOT NULL,
    duration_ms     INTEGER      NOT NULL,
    rows_returned   INTEGER      DEFAULT 0,
    index_used      VARCHAR(255) DEFAULT NULL,
    execution_plan  JSONB        DEFAULT NULL,
    -- Clasificación automática
    classification  VARCHAR(10)  NOT NULL
                    CHECK (classification IN ('FAST','MEDIUM','SLOW','CRITICAL')),
    created_at      TIMESTAMP    NOT NULL DEFAULT NOW()
);

-- Índice para buscar queries lentas rápidamente
CREATE INDEX idx_query_log_duration ON query_log(duration_ms DESC);
CREATE INDEX idx_query_log_db       ON query_log(db_id, created_at DESC);

-- Tabla para comparar versión original vs optimizada
CREATE TABLE query_optimizations (
    id                  SERIAL PRIMARY KEY,
    query_log_id        INTEGER NOT NULL REFERENCES query_log(id) ON DELETE CASCADE,
    original_duration   INTEGER NOT NULL,
    optimized_duration  INTEGER NOT NULL,
    improvement_pct     NUMERIC(5,2) GENERATED ALWAYS AS (
                            ROUND((1 - optimized_duration::numeric / original_duration) * 100, 2)
                        ) STORED,
    index_applied       VARCHAR(255),
    notes               TEXT,
    created_at          TIMESTAMP NOT NULL DEFAULT NOW()
);

-- ============================================================
-- MÓDULO 4 — Concurrencia y Deadlocks
-- ============================================================

CREATE TABLE tx_log (
    id          SERIAL PRIMARY KEY,
    db_id       INTEGER      NOT NULL REFERENCES connections(id) ON DELETE CASCADE,
    session     VARCHAR(100) NOT NULL,
    operacion   VARCHAR(10)  NOT NULL CHECK (operacion IN ('INSERT','UPDATE','DELETE','SELECT')),
    inicio      TIMESTAMP    NOT NULL,
    fin         TIMESTAMP,
    wait_time   INTEGER      DEFAULT 0,   -- milisegundos
    lock_type   VARCHAR(20)  NOT NULL
                CHECK (lock_type IN ('SHARED','EXCLUSIVE','DEADLOCK','TIMEOUT')),
    resolved    BOOLEAN      NOT NULL DEFAULT FALSE,
    created_at  TIMESTAMP    NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_tx_log_session   ON tx_log(session);
CREATE INDEX idx_tx_log_deadlocks ON tx_log(lock_type) WHERE lock_type = 'DEADLOCK';

-- ============================================================
-- MÓDULO 5 — Backup, Recovery y Replicación a la Nube
-- ============================================================

CREATE TABLE backup_history (
    id              SERIAL PRIMARY KEY,
    db_id           INTEGER      NOT NULL REFERENCES connections(id) ON DELETE CASCADE,
    tipo            VARCHAR(10)  NOT NULL CHECK (tipo IN ('FULL','DIFF','INC','SNAPSHOT')),
    parent_id       INTEGER      REFERENCES backup_history(id),  -- FK al FULL padre (DIFF/INC)
    snapshot_name   VARCHAR(100),    -- PRE_DEPLOY, PRE_TEST, PRE_IMPORT
    file_path       TEXT         NOT NULL,
    file_size_mb    NUMERIC(12,2),
    duration_sec    INTEGER,
    restore_point   TIMESTAMP,
    -- Nube
    cloud_url       TEXT,            -- URL en Azure/AWS
    checksum_md5    VARCHAR(64),
    checksum_sha256 VARCHAR(128),
    cloud_synced    BOOLEAN      NOT NULL DEFAULT FALSE,
    -- Estado
    status          VARCHAR(10)  NOT NULL DEFAULT 'PENDING'
                    CHECK (status IN ('PENDING','RUNNING','SUCCESS','FAILED')),
    error_message   TEXT,
    -- SLA
    rpo_minutes     INTEGER,         -- Recovery Point Objective real
    rto_minutes     INTEGER,         -- Recovery Time Objective real
    sla_met         BOOLEAN,         -- ¿Cumplió el SLA?
    created_at      TIMESTAMP    NOT NULL DEFAULT NOW(),
    completed_at    TIMESTAMP
);

CREATE INDEX idx_backup_db_tipo ON backup_history(db_id, tipo, created_at DESC);

-- ============================================================
-- MÓDULO 6 — Replicación Distribuida
-- ============================================================

CREATE TABLE replication_nodes (
    id          SERIAL PRIMARY KEY,
    db_id       INTEGER      NOT NULL REFERENCES connections(id) ON DELETE CASCADE,
    role        VARCHAR(10)  NOT NULL CHECK (role IN ('PRIMARY','REPLICA')),
    primary_id  INTEGER      REFERENCES replication_nodes(id),
    host        VARCHAR(255) NOT NULL,
    port        INTEGER      NOT NULL,
    is_active   BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at  TIMESTAMP    NOT NULL DEFAULT NOW()
);

CREATE TABLE replication_lag (
    id          SERIAL PRIMARY KEY,
    node_id     INTEGER       NOT NULL REFERENCES replication_nodes(id) ON DELETE CASCADE,
    lag_seconds NUMERIC(8,2)  NOT NULL,
    -- Estado según umbrales del documento
    lag_status  VARCHAR(15)   NOT NULL
                CHECK (lag_status IN ('ACCEPTABLE','WARNING','CRITICAL')),
    captured_at TIMESTAMP     NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_replication_lag_node ON replication_lag(node_id, captured_at DESC);

-- ============================================================
-- MÓDULO 7 — Caché con Redis (registro de métricas)
-- ============================================================

CREATE TABLE cache_metrics (
    id          SERIAL PRIMARY KEY,
    db_id       INTEGER      REFERENCES connections(id) ON DELETE SET NULL,
    cache_key   VARCHAR(500) NOT NULL,
    hit         BOOLEAN      NOT NULL,       -- TRUE = cache hit, FALSE = miss
    duration_ms INTEGER      NOT NULL,
    ttl_seconds INTEGER,
    captured_at TIMESTAMP    NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_cache_metrics_key ON cache_metrics(cache_key, captured_at DESC);

-- Vista para hit ratio
CREATE VIEW cache_hit_ratio AS
SELECT
    DATE_TRUNC('hour', captured_at) AS hora,
    COUNT(*) FILTER (WHERE hit = TRUE)  AS hits,
    COUNT(*) FILTER (WHERE hit = FALSE) AS misses,
    COUNT(*)                             AS total,
    ROUND(
        COUNT(*) FILTER (WHERE hit = TRUE)::numeric / NULLIF(COUNT(*), 0) * 100, 2
    ) AS hit_ratio_pct
FROM cache_metrics
GROUP BY 1
ORDER BY 1 DESC;

-- ============================================================
-- MÓDULO 8 — Business Intelligence (vistas para Power BI)
-- ============================================================

-- Vista: disponibilidad por motor (objetivo 99.9%)
CREATE VIEW vw_availability AS
SELECT
    c.id,
    c.nombre,
    c.motor,
    COUNT(m.id)                                            AS total_checks,
    COUNT(m.id) FILTER (WHERE m.health_status != 'CRITICAL') AS up_checks,
    ROUND(
        COUNT(m.id) FILTER (WHERE m.health_status != 'CRITICAL')::numeric
        / NULLIF(COUNT(m.id), 0) * 100, 3
    ) AS availability_pct
FROM connections c
LEFT JOIN db_metrics m ON m.db_id = c.id
GROUP BY c.id, c.nombre, c.motor;

-- Vista: top 10 queries más lentas
CREATE VIEW vw_top_slow_queries AS
SELECT
    q.id,
    c.nombre       AS db_nombre,
    q.query_text,
    ROUND(AVG(q.duration_ms), 2) AS avg_duration_ms,
    MAX(q.duration_ms)            AS max_duration_ms,
    COUNT(*)                      AS executions,
    q.classification
FROM query_log q
JOIN connections c ON c.id = q.db_id
GROUP BY q.id, c.nombre, q.query_text, q.classification
ORDER BY avg_duration_ms DESC
LIMIT 10;

-- Vista: estado de backups y cumplimiento SLA
CREATE VIEW vw_backup_sla AS
SELECT
    c.nombre,
    b.tipo,
    b.status,
    b.sla_met,
    b.rpo_minutes,
    b.rto_minutes,
    b.cloud_synced,
    b.created_at,
    b.completed_at
FROM backup_history b
JOIN connections c ON c.id = b.db_id
ORDER BY b.created_at DESC;

-- ============================================================
-- MÓDULO 9 — Motor de Alertas
-- ============================================================

-- Reglas configurables SIN redeployar
CREATE TABLE alert_rules (
    id              SERIAL PRIMARY KEY,
    nombre          VARCHAR(100) NOT NULL,
    metric          VARCHAR(50)  NOT NULL,   -- 'cpu', 'deadlocks', 'backup_failed', etc.
    condition_op    VARCHAR(5)   NOT NULL CHECK (condition_op IN ('>','<','>=','<=','=')),
    threshold_value NUMERIC(10,2) NOT NULL,
    severity        VARCHAR(10)  NOT NULL CHECK (severity IN ('WARNING','CRITICAL')),
    action_email    BOOLEAN      NOT NULL DEFAULT FALSE,
    action_dashboard BOOLEAN     NOT NULL DEFAULT TRUE,
    is_active       BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMP    NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMP    NOT NULL DEFAULT NOW()
);

-- Reglas mínimas del documento (datos iniciales)
INSERT INTO alert_rules (nombre, metric, condition_op, threshold_value, severity, action_email, action_dashboard) VALUES
    ('CPU alta',               'cpu',           '>',  85,  'WARNING',  TRUE,  TRUE),
    ('Deadlocks críticos',     'deadlocks',     '>',  3,   'CRITICAL', FALSE, TRUE),
    ('Backup fallido',         'backup_failed', '=',  1,   'CRITICAL', TRUE,  TRUE),
    ('Lag replicación alto',   'lag_seconds',   '>',  10,  'WARNING',  FALSE, TRUE),
    ('Disco crítico',          'disk_usage_pct','>',  90,  'CRITICAL', TRUE,  TRUE),
    ('Conexiones excedidas',   'connections',   '>',  100, 'WARNING',  FALSE, TRUE);

-- Log de alertas disparadas
CREATE TABLE alert_log (
    id              SERIAL PRIMARY KEY,
    rule_id         INTEGER      NOT NULL REFERENCES alert_rules(id),
    db_id           INTEGER      NOT NULL REFERENCES connections(id) ON DELETE CASCADE,
    condition_value NUMERIC(10,2) NOT NULL,   -- Valor que disparó la alerta
    severity        VARCHAR(10)  NOT NULL,
    message         TEXT         NOT NULL,
    resolved        BOOLEAN      NOT NULL DEFAULT FALSE,
    resolved_at     TIMESTAMP,
    notified_email  BOOLEAN      NOT NULL DEFAULT FALSE,
    created_at      TIMESTAMP    NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_alert_log_db       ON alert_log(db_id, created_at DESC);
CREATE INDEX idx_alert_log_unresolved ON alert_log(resolved) WHERE resolved = FALSE;

-- ============================================================
-- TRIGGER: actualizar updated_at automáticamente
-- ============================================================

CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_connections_updated
    BEFORE UPDATE ON connections
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TRIGGER trg_alert_rules_updated
    BEFORE UPDATE ON alert_rules
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- ============================================================
-- FUNCIÓN: calcular health_status según umbrales configurados
-- ============================================================

CREATE OR REPLACE FUNCTION calculate_health_status(
    p_db_id     INTEGER,
    p_cpu       NUMERIC,
    p_memory    NUMERIC,
    p_locks     INTEGER
) RETURNS VARCHAR AS $$
DECLARE
    cpu_warn     NUMERIC; cpu_crit     NUMERIC;
    mem_warn     NUMERIC; mem_crit     NUMERIC;
    locks_warn   NUMERIC; locks_crit   NUMERIC;
BEGIN
    -- Leer umbrales configurados (o usar defaults)
    SELECT COALESCE(warning_value, 70),  COALESCE(critical_value, 85)
      INTO cpu_warn, cpu_crit
      FROM health_thresholds WHERE db_id = p_db_id AND metric = 'cpu' LIMIT 1;

    SELECT COALESCE(warning_value, 75),  COALESCE(critical_value, 90)
      INTO mem_warn, mem_crit
      FROM health_thresholds WHERE db_id = p_db_id AND metric = 'memory' LIMIT 1;

    SELECT COALESCE(warning_value, 50),  COALESCE(critical_value, 100)
      INTO locks_warn, locks_crit
      FROM health_thresholds WHERE db_id = p_db_id AND metric = 'locks' LIMIT 1;

    -- Evaluar Critical primero
    IF p_cpu >= COALESCE(cpu_crit, 85) OR
       p_memory >= COALESCE(mem_crit, 90) OR
       p_locks >= COALESCE(locks_crit, 100) THEN
        RETURN 'CRITICAL';
    END IF;

    IF p_cpu >= COALESCE(cpu_warn, 70) OR
       p_memory >= COALESCE(mem_warn, 75) OR
       p_locks >= COALESCE(locks_warn, 50) THEN
        RETURN 'WARNING';
    END IF;

    RETURN 'HEALTHY';
END;
$$ LANGUAGE plpgsql;

-- ============================================================
-- FIN DEL SCHEMA
-- ============================================================
