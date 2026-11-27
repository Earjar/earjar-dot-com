-- Run after users.sql, shop_items.sql and orders.sql.
-- One row per (user, plugin): a user can own several plugins, and a plugin has many owners.
-- The key unlocks the download and activates the plugin once installed.
CREATE TABLE IF NOT EXISTS license_keys (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    -- e.g. STOG-7K2P-9QXM-4HDA-W3RT
    license_key VARCHAR(64) NOT NULL UNIQUE,
    user_id BIGINT NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    shop_item_id VARCHAR(64) NOT NULL REFERENCES shop_items (id) ON DELETE RESTRICT,
    -- NULL when an admin issued the key by hand
    order_id BIGINT REFERENCES orders (id) ON DELETE SET NULL,
    -- set the first time the plugin is activated with the key; the key keeps working after that
    redeemed_at TIMESTAMPTZ,
    -- set to disable a leaked or refunded key
    revoked_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (user_id, shop_item_id)
);

CREATE INDEX IF NOT EXISTS idx_license_keys_user_id ON license_keys (user_id);
