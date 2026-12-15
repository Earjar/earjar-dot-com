import { useCallback, useEffect, useState } from "react";
import { CustomButtons, CustomUI } from "../index.ts";
import { Panel, Input, Select, Message, Table } from "./AdminUI.tsx";
import { adminRequest } from "../../api/admin.ts";
import { useAuthState } from "../../store/zustStore.ts";
import { formatToLocalDateTime } from "../../utils/dateUtils.ts";
import type { AdminUser } from "../../types/adminTypes.ts";
import { useUIContext } from "../../context/useUIContext.ts";

const emptyEdit = { name: "", email: "", isAdmin: "false" };

const AdminUsers = () => {
    const { showLoading, dismissLoading } = useUIContext();
    const { token, user: me } = useAuthState();
    const [users, setUsers] = useState<AdminUser[]>([]);
    const [result, setResult] = useState<{ success: boolean, message: string } | null>(null);
    const [editing, setEditing] = useState<AdminUser | null>(null);
    const [edit, setEdit] = useState(emptyEdit);

    const field = (key: keyof typeof emptyEdit) => (value: string) => setEdit((current) => ({ ...current, [key]: value }));

    const load = useCallback(async () => {
        if (!token) return;
        try {
            showLoading("Loading data");
            const res = await adminRequest<AdminUser[]>("GET", "/users", token);
            if (res.success) setUsers(res.data ?? []);
            else setResult(res);
        } finally {
            dismissLoading();
        }
    }, [token, showLoading, dismissLoading]);

    useEffect(() => {
        load();
    }, [load]);

    const openEdit = (user: AdminUser) => {
        setEditing(user);
        setEdit({ name: user.name ?? "", email: user.email, isAdmin: user.is_admin ? "true" : "false" });
    };

    const save = async () => {
        if (!token || !editing) return;
        let res;
        try {
            showLoading("Saving user");
            res = await adminRequest("PUT", `/users/${editing.id}`, token, {
                name: edit.name.trim() || undefined,
                email: edit.email.trim(),
                is_admin: edit.isAdmin === "true"
            });
            setResult(res);
        } finally {
            dismissLoading();
        }
        if (res.success) {
            setEditing(null);
            load();
        }
    };

    const remove = async (user: AdminUser) => {
        if (!token) return;
        if (!window.confirm(`Delete ${user.email}? This can't be undone.`)) return;
        try {
            showLoading("Deleting user");
            setResult(await adminRequest("DELETE", `/users/${user.id}`, token));
        } finally {
            dismissLoading();
        }
        load();
    };

    const isMe = (user: AdminUser) => user.id === me?.id;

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
                    { label: "Joined", render: (user) => formatToLocalDateTime(user.created_at) },
                    {
                        label: "Actions",
                        render: (user) => (
                            <div className="flex gap-2">
                                <CustomButtons.Secondary onClick={() => openEdit(user)} title={`Edit ${user.email}`} text="Edit" />
                                <CustomButtons.Warn
                                    disabled={isMe(user)}
                                    onClick={() => remove(user)}
                                    title={isMe(user) ? "You can't delete your own account" : `Delete ${user.email}`}
                                    text="Delete"
                                />
                            </div>
                        )
                    }
                ]}
            />

            <CustomUI.PopupModalC title="Edit user" isVisible={editing !== null} setVisible={(state) => !state && setEditing(null)}>
                <div className="flex flex-col gap-2">
                    <Input value={edit.name} onChange={field("name")} placeholder="Full name" />
                    <Input value={edit.email} onChange={field("email")} placeholder="Email" type="email" />
                    <Select
                        value={edit.isAdmin}
                        onChange={field("isAdmin")}
                        options={editing && isMe(editing)
                            ? [{ value: "true", label: "Admin" }]
                            : [{ value: "false", label: "Not admin" }, { value: "true", label: "Admin" }]}
                    />
                </div>
                <div className="mt-4 flex items-center justify-end">
                    <CustomButtons.Primary disabled={!edit.email.trim()} onClick={save} title="Save user" text="Save" />
                </div>
            </CustomUI.PopupModalC>
        </Panel>
    );
};
export default AdminUsers;
