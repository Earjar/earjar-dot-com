-- Run after users.sql.
-- One beta key per user, issued when an admin approves their beta application.
-- The key is never stored as it is: key_hash (HMAC-SHA256 with BETA_KEY_PEPPER) finds it,
-- key_encrypted (AES-256-GCM with BETA_KEY_ENC_KEY) is decrypted to show it on the dashboard.
CREATE TABLE IF NOT EXISTS beta_keys (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id BIGINT NOT NULL UNIQUE REFERENCES users (id) ON DELETE CASCADE,
    key_hash BYTEA NOT NULL UNIQUE,
    key_encrypted BYTEA NOT NULL,
    -- the only part of the key that's safe to log or show to admins
    key_last4 CHAR(4) NOT NULL,
    -- issued until the first activation, then active; expired is worked out from expires_at when read
    status VARCHAR(16) NOT NULL DEFAULT 'issued' CHECK (status IN ('issued', 'active', 'expired', 'revoked')),
    max_devices INT NOT NULL DEFAULT 2 CHECK (max_devices > 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    -- the beta window starts at the first activation and lasts BETA_LENGTH_DAYS
    activated_at TIMESTAMPTZ,
    expires_at TIMESTAMPTZ,
    revoked_at TIMESTAMPTZ
);
