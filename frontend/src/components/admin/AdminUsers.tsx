import { useCallback, useEffect, useState } from "react";
import { Panel, Message, Table } from "./AdminUI.tsx";
import { adminRequest } from "../../api/admin.ts";
import { useAuthState } from "../../store/zustStore.ts";
import { formatToLocalDateTime } from "../../utils/dateUtils.ts";
import type { AdminUser } from "../../types/adminTypes.ts";

const AdminUsers = () => {
    const { token } = useAuthState();
    const [users, setUsers] = useState<AdminUser[]>([]);
    const [result, setResult] = useState<{ success: boolean, message: string } | null>(null);

    const load = useCallback(async () => {
        if (!token) return;
        const res = await adminRequest<AdminUser[]>("GET", "/users", token);
        if (res.success) setUsers(res.data ?? []);
        else setResult(res);
    }, [token]);

    useEffect(() => {
        load();
    }, [load]);

    return (
        <Panel title={`Users (${users.length})`}>
            <Message result={result} />
            <Table
                rows={users}
                rowKey={(user) => user.id}
                columns={[
                    { label: "Email", render: (user) => user.email },
                    { label: "Name", render: (user) => user.name ?? "-" },
                    { label: "Admin", render: (user) => user.is_admin ? "Yes" : "No" },
                    { label: "Last sign in", render: (user) => user.last_login_at ? formatToLocalDateTime(user.last_login_at) : "-" },
                    { label: "Joined", render: (user) => formatToLocalDateTime(user.created_at) }
                ]}
            />
        </Panel>
    );
};
export default AdminUsers;
