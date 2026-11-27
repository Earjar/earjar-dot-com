// admin routes return rows straight from the database, so these stay snake_case

export type AdminStats = {
    users: number;
    paid_orders: number;
    free_orders: number;
    revenue_cents: number;
    license_keys: number;
    activated_license_keys: number;
    promo_code_uses: number;
};

export type AdminUser = {
    id: number;
    email: string;
    name: string | null;
    is_admin: boolean;
    last_login_at: string | null;
    created_at: string;
};

export type AdminPromoCode = {
    id: number;
    code: string;
    shop_item_id: string | null;
    discount_percent: number;
    max_uses: number | null;
    uses: number;
    expires_at: string | null;
    active: boolean;
    created_at: string;
};

export type AdminLicenseKey = {
    id: number;
    license_key: string;
    email: string;
    shop_item_id: string;
    shop_item_name: string;
    order_id: number | null;
    redeemed_at: string | null;
    revoked_at: string | null;
    created_at: string;
};

export type AdminLog = {
    id: number;
    request_id: string | null;
    level: "info" | "warning" | "error";
    action: string;
    user_id: number | null;
    entity_type: string | null;
    entity_id: string | null;
    ip: string | null;
    details: Record<string, unknown>;
    created_at: string;
};
