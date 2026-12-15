// admin routes return rows straight from the database, so these stay snake_case

export type AdminStats = {
    users: number;
};

export type AdminUser = {
    id: number;
    email: string;
    name: string | null;
    is_admin: boolean;
    last_login_at: string | null;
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
