-- Plugins sold in the shop. Mirrors the frontend `Plugin` type in frontend/src/types/shopTypes.ts.
CREATE TABLE IF NOT EXISTS shop_items (
    -- slug, e.g. "octave-synthesizer", used as the item id by the frontend and cart
    id VARCHAR(64) PRIMARY KEY,
    name VARCHAR(128) NOT NULL,
    tagline VARCHAR(255) NOT NULL DEFAULT '',
    description TEXT NOT NULL DEFAULT '',
    cover_url VARCHAR(512),
    -- array of { type, voices, presets, synthesis }
    specs JSONB NOT NULL DEFAULT '[]',
    -- price in cents (ZAR); NULL means the item needs a license key instead of a sale
    price_cents INTEGER CHECK (price_cents IS NULL OR price_cents >= 0),
    available BOOLEAN NOT NULL DEFAULT FALSE,
    -- object key of the VST installer in the bucket, handed out as a signed URL after a license is redeemed
    download_key VARCHAR(512),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Seed: the item that used to be hard coded in shopTypes.ts. Re-running this does not overwrite edits.
INSERT INTO shop_items (id, name, tagline, description, cover_url, specs, price_cents, available)
VALUES (
    'octave-synthesizer',
    'STOG 1',
    'A proudly South African synth, used in all genres.',
    'A multi octave synthesizer that stacks octaves on every note played.',
    '/images/placeholder.png',
    '[{"type": "Synthesizer", "voices": "8 voices", "presets": "50+", "synthesis": "Digital"}]',
    0,
    FALSE
)
ON CONFLICT (id) DO NOTHING;
