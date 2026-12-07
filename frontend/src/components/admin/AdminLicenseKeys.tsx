import { useCallback, useEffect, useState } from "react";
import { CustomButtons } from "../index.ts";
import { Panel, Input, Select, Message, Table } from "./AdminUI.tsx";
import { adminRequest } from "../../api/admin.ts";
import { useAuthState, useShopState } from "../../store/zustStore.ts";
import { formatToLocalDateTime } from "../../utils/dateUtils.ts";
import type { AdminLicenseKey } from "../../types/adminTypes.ts";

const AdminLicenseKeys = () => {
    const { token } = useAuthState();
    const { plugins } = useShopState();
    const [keys, setKeys] = useState<AdminLicenseKey[]>([]);
    const [email, setEmail] = useState<string>("");
    const [shopItemId, setShopItemId] = useState<string>("");
    const [result, setResult] = useState<{ success: boolean, message: string } | null>(null);

    const load = useCallback(async () => {
        if (!token) return;
        const res = await adminRequest<AdminLicenseKey[]>("GET", "/license-keys", token);
        if (res.success) setKeys(res.data ?? []);
        else setResult(res);
    }, [token]);

    useEffect(() => {
        load();
    }, [load]);

    const issue = async () => {
        if (!token) return;
        const res = await adminRequest("POST", "/license-keys", token, { email: email.trim(), shop_item_id: shopItemId });
        setResult(res);
        if (res.success) {
            setEmail("");
            load();
        }
    };

    const revoke = async (key: AdminLicenseKey) => {
        if (!token || !window.confirm(`Revoke ${key.email}'s key for ${key.shop_item_name}? The plugin will stop unlocking.`)) return;
        setResult(await adminRequest("PUT", `/license-keys/${encodeURIComponent(key.license_key)}/revoke`, token));
        load();
    };

    return (
        <Panel title="License keys">
            <div className="flex flex-col gap-2">
                <h3 className="text-sm font-semibold text-umnyama">Give a plugin away</h3>
                <div className="flex flex-wrap items-center gap-2">
                    <Input value={email} onChange={setEmail} placeholder="Email address" type="email" />
                    <Select
                        value={shopItemId}
                        onChange={setShopItemId}
                        options={[{ value: "", label: "Select an item" }, ...plugins.map((plugin) => ({ value: plugin.id, label: plugin.name }))]}
                    />
                    <CustomButtons.Safe disabled={!email.includes("@") || !shopItemId} onClick={issue} title="Issue license key" text="Issue key" />
                </div>
            </div>

            <Message result={result} />

            <Table
                rows={keys}
                rowKey={(key) => key.id}
                columns={[
                    { label: "Key", render: (key) => <code className="select-all">{key.license_key}</code> },
                    { label: "Email", render: (key) => key.email },
                    { label: "Item", render: (key) => key.shop_item_name },
                    { label: "Source", render: (key) => key.order_id ? `Order #${key.order_id}` : "Issued by admin" },
                    { label: "Activated", render: (key) => key.redeemed_at ? formatToLocalDateTime(key.redeemed_at) : "-" },
                    {
                        label: "Status",
                        render: (key) => key.revoked_at
                            ? <span className="text-red-700">Revoked</span>
                            : <CustomButtons.Secondary onClick={() => revoke(key)} title="Revoke key" text="Active, revoke" />
                    }
                ]}
            />
        </Panel>
    );
};
export default AdminLicenseKeys;
