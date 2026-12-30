-- Accounts are created by signing in with Google, there are no passwords.
CREATE TABLE IF NOT EXISTS users (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    email VARCHAR(320) NOT NULL UNIQUE,
    name VARCHAR(128),
    tester_type VARCHAR(64),
    daw VARCHAR(64),
    operating_system VARCHAR(32),
    google_id VARCHAR(64) UNIQUE,
    is_admin BOOLEAN NOT NULL DEFAULT FALSE,
    last_login_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- adds the profile columns to databases created before they existed
ALTER TABLE users ADD COLUMN IF NOT EXISTS tester_type VARCHAR(64);
ALTER TABLE users ADD COLUMN IF NOT EXISTS daw VARCHAR(64);
ALTER TABLE users ADD COLUMN IF NOT EXISTS operating_system VARCHAR(32);

-- pending once they send the beta form, then approved or rejected by an admin; NULL = never applied
ALTER TABLE users ADD COLUMN IF NOT EXISTS beta_status VARCHAR(16);
ALTER TABLE users ADD COLUMN IF NOT EXISTS beta_applied_at TIMESTAMPTZ;
