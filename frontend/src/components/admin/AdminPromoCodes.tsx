import { useCallback, useEffect, useState } from "react";
import { CustomButtons } from "../index.ts";
import { Panel, Input, Select, Message, Table } from "./AdminUI.tsx";
import { adminRequest } from "../../api/admin.ts";
import { useAuthState, useShopState } from "../../store/zustStore.ts";
import { formatToLocalDateTime } from "../../utils/dateUtils.ts";
import type { AdminPromoCode } from "../../types/adminTypes.ts";

const emptyPromo = { code: "", count: "1", discountPercent: "100", shopItemId: "", maxUses: "", expiresAt: "" };

const AdminPromoCodes = () => {
    const { token } = useAuthState();
    const { plugins } = useShopState();
    const [codes, setCodes] = useState<AdminPromoCode[]>([]);
    const [promo, setPromo] = useState(emptyPromo);
    const [result, setResult] = useState<{ success: boolean, message: string } | null>(null);

    const field = (key: keyof typeof emptyPromo) => (value: string) => setPromo((current) => ({ ...current, [key]: value }));

    const load = useCallback(async () => {
        if (!token) return;
        const res = await adminRequest<AdminPromoCode[]>("GET", "/promo-codes", token);
        if (res.success) setCodes(res.data ?? []);
        else setResult(res);
    }, [token]);

    useEffect(() => {
        load();
    }, [load]);

    const create = async () => {
        if (!token) return;
        const res = await adminRequest("POST", "/promo-codes", token, {
            // no code means generate count single use codes
            code: promo.code.trim() || undefined,
            count: Number(promo.count),
            discount_percent: Number(promo.discountPercent),
            shop_item_id: promo.shopItemId || undefined,
            max_uses: promo.maxUses ? Number(promo.maxUses) : undefined,
            expires_at: promo.expiresAt || undefined
        });
        setResult(res);
        if (res.success) {
            setPromo(emptyPromo);
            load();
        }
    };

    const toggleActive = async (code: AdminPromoCode) => {
        if (!token) return;
        setResult(await adminRequest("PUT", `/promo-codes/${code.id}`, token, { active: !code.active }));
        load();
    };

    const itemName = (id: string | null) => id ? plugins.find((plugin) => plugin.id === id)?.name ?? id : "All items";

    return (
        <Panel title="Promo codes">
            <div className="flex flex-col gap-2">
                <h3 className="text-sm font-semibold text-umnyama">New promo code</h3>
                <p className="text-xs text-umnyama/60">Leave the code blank to generate that many single use codes.</p>
                <div className="grid grid-cols-2 md:grid-cols-3 gap-2">
                    <Input value={promo.code} onChange={field("code")} placeholder="Code, e.g. LAUNCH100" />
                    <Input value={promo.count} onChange={field("count")} placeholder="How many to generate" type="number" />
                    <Input value={promo.discountPercent} onChange={field("discountPercent")} placeholder="Discount %" type="number" />
                    <Select
                        value={promo.shopItemId}
                        onChange={field("shopItemId")}
                        options={[{ value: "", label: "All items" }, ...plugins.map((plugin) => ({ value: plugin.id, label: plugin.name }))]}
                    />
                    <Input value={promo.maxUses} onChange={field("maxUses")} placeholder="Max uses (blank = unlimited)" type="number" />
                    <Input value={promo.expiresAt} onChange={field("expiresAt")} placeholder="Expires" type="date" />
                </div>
                <div>
                    <CustomButtons.Safe
                        disabled={Number(promo.discountPercent) < 1 || Number(promo.discountPercent) > 100}
                        onClick={create}
                        title="Create promo code"
                        text="Create code"
                    />
                </div>
            </div>

            <Message result={result} />

            <Table
                rows={codes}
                rowKey={(code) => code.id}
                columns={[
                    { label: "Code", render: (code) => <code className="select-all">{code.code}</code> },
                    { label: "Item", render: (code) => itemName(code.shop_item_id) },
                    { label: "Discount", render: (code) => `${code.discount_percent}%` },
                    { label: "Uses", render: (code) => `${code.uses} / ${code.max_uses ?? "∞"}` },
                    { label: "Expires", render: (code) => code.expires_at ? formatToLocalDateTime(code.expires_at) : "-" },
                    {
                        label: "Active",
                        render: (code) => (
                            <CustomButtons.Secondary
                                onClick={() => toggleActive(code)}
                                title={code.active ? "Disable code" : "Enable code"}
                                text={code.active ? "Yes, disable" : "No, enable"}
                            />
                        )
                    }
                ]}
            />
        </Panel>
    );
};
export default AdminPromoCodes;
