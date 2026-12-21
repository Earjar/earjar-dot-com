-- Run after beta_keys.sql.
-- One row per device a beta key was activated on, each device has its own Moonbase trial.
CREATE TABLE IF NOT EXISTS beta_devices (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    beta_key_id BIGINT NOT NULL REFERENCES beta_keys (id) ON DELETE CASCADE,
    -- the device id the plugin gets from the Moonbase SDK
    device_signature VARCHAR(512) NOT NULL,
    device_name VARCHAR(128) NOT NULL DEFAULT '',
    moonbase_trial_id VARCHAR(128) NOT NULL,
    trial_expires_at TIMESTAMPTZ NOT NULL,
    platform VARCHAR(128) NOT NULL DEFAULT '',
    app_version VARCHAR(128) NOT NULL DEFAULT '',
    -- VST3, AU or Standalone
    plugin_format VARCHAR(128) NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (beta_key_id, device_signature)
);
