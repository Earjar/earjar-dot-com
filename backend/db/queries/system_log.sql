-- PostgreSQL: there's no USE; the database is chosen by DB_NAME when connecting.
-- Append only. Every request gets an action = 'request' row from the middleware in main.py,
-- and routes add named events (user.signup, license.activated, ...) that share the request's request_id.
-- Never put secrets here: no tokens, no Google credentials, no full license keys.
CREATE TABLE IF NOT EXISTS system_log (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    request_id VARCHAR(36),
    level VARCHAR(16) NOT NULL DEFAULT 'info' CHECK (level IN ('info', 'warning', 'error')),
    action VARCHAR(64) NOT NULL,
    -- no foreign key so logs survive the user being deleted
    user_id BIGINT,
    entity_type VARCHAR(32),
    entity_id VARCHAR(64),
    ip VARCHAR(64),
    user_agent VARCHAR(512),
    details JSONB NOT NULL DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_system_log_created_at ON system_log (created_at);
CREATE INDEX IF NOT EXISTS idx_system_log_action ON system_log (action);
CREATE INDEX IF NOT EXISTS idx_system_log_user_id ON system_log (user_id);
