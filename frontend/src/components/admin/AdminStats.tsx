import { useCallback, useEffect, useState } from "react";
import { RefreshCw } from "lucide-react";
import { CustomButtons } from "../index.ts";
import { Panel, Message } from "./AdminUI.tsx";
import { adminRequest } from "../../api/admin.ts";
import { useAuthState } from "../../store/zustStore.ts";
import { formatZAR } from "../../utils/priceUtils.ts";
import type { AdminStats as Stats } from "../../types/adminTypes.ts";
import { useUIContext } from "../../context/UIContext.tsx";

const Tile: React.FC<{ label: string, value: string | number }> = ({ label, value }) => (
    <div className="flex flex-col gap-1 border border-umnyama/10 rounded-md p-4">
        <span className="text-xs uppercase tracking-widest text-umnyama/50">{label}</span>
        <span className="text-2xl font-light text-umnyama">{value}</span>
    </div>
);

const AdminStats = () => {
    const { showLoading, dismissLoading, showError } = useUIContext();
    const { token } = useAuthState();
    const [stats, setStats] = useState<Stats | null>(null);
    const [result, setResult] = useState<{ success: boolean, message: string } | null>(null);

    const load = useCallback(async () => {
        if (!token) return;
        try {
            showLoading("Loading data");
            const res = await adminRequest<Stats>("GET", "/stats", token);
            if (res.success && res.data) setStats(res.data);
            else {
                showError(res.message);
                setResult(res);
            }
        } finally {
            dismissLoading();
        }
        
    }, [token]);

    useEffect(() => {
        load();
    }, [load]);

    return (
        <Panel title="Overview" actions={<CustomButtons.Secondary onClick={load} title="Refresh" icon={<RefreshCw size={14} />} />}>
            <Message result={result} />
            {stats && (
                <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                    <Tile label="Users" value={stats.users} />
                    <Tile label="Paid orders" value={stats.paid_orders} />
                    <Tile label="Free orders" value={stats.free_orders} />
                    <Tile label="Revenue" value={formatZAR(stats.revenue_cents)} />
                    <Tile label="License keys" value={stats.license_keys} />
                    <Tile label="Activated keys" value={stats.activated_license_keys} />
                    <Tile label="Promo code uses" value={stats.promo_code_uses} />
                </div>
            )}
        </Panel>
    );
};
export default AdminStats;
