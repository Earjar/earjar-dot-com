-- Accounts are created by signing in with Google, there are no passwords.
CREATE TABLE IF NOT EXISTS users (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    -- stored lowercased by the table utils so lookups are case insensitive
    email VARCHAR(320) NOT NULL UNIQUE,
    name VARCHAR(128),
    -- picked when creating an account, e.g. Producer, Sound Designer
    tester_type VARCHAR(64),
    daw VARCHAR(64),
    -- picked on the beta test form, e.g. macOS, Windows
    operating_system VARCHAR(32),
    -- the "sub" claim of the Google ID token
    google_id VARCHAR(64) UNIQUE,
    -- set by hand: UPDATE users SET is_admin = TRUE WHERE email = '...'
    is_admin BOOLEAN NOT NULL DEFAULT FALSE,
    last_login_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- adds the profile columns to databases created before they existed
ALTER TABLE users ADD COLUMN IF NOT EXISTS tester_type VARCHAR(64);
ALTER TABLE users ADD COLUMN IF NOT EXISTS daw VARCHAR(64);
ALTER TABLE users ADD COLUMN IF NOT EXISTS operating_system VARCHAR(32);
