-- Run after shop_items.sql. Codes typed in at checkout for a discount, 100% means no payment is needed.
CREATE TABLE IF NOT EXISTS promo_codes (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    -- stored uppercased by the table utils
    code VARCHAR(64) NOT NULL UNIQUE,
    -- NULL means the code works on every shop item
    shop_item_id VARCHAR(64) REFERENCES shop_items (id) ON DELETE CASCADE,
    discount_percent INTEGER NOT NULL CHECK (discount_percent BETWEEN 1 AND 100),
    -- NULL means unlimited
    max_uses INTEGER CHECK (max_uses IS NULL OR max_uses > 0),
    uses INTEGER NOT NULL DEFAULT 0,
    expires_at TIMESTAMPTZ,
    active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
