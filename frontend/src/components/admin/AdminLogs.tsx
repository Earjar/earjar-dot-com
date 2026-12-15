import { useCallback, useEffect, useState } from "react";
import { RefreshCw } from "lucide-react";
import { CustomButtons } from "../index.ts";
import { Panel, Input, Select, Message, Table } from "./AdminUI.tsx";
import { adminRequest } from "../../api/admin.ts";
import { useAuthState } from "../../store/zustStore.ts";
import { formatToLocalDateTime } from "../../utils/dateUtils.ts";
import type { AdminLog } from "../../types/adminTypes.ts";
import { useUIContext } from "../../context/useUIContext.ts";

const levelClass = { info: "text-umnyama/60", warning: "text-amber-700", error: "text-red-700" };

const AdminLogs = () => {
    const { showLoading, dismissLoading } = useUIContext();

    const { token } = useAuthState();
    const [logs, setLogs] = useState<AdminLog[]>([]);
    const [action, setAction] = useState<string>("");
    // applied filters, the action box only applies on search so typing doesn't fetch on every key
    const [filters, setFilters] = useState({ action: "", level: "" });
    const [result, setResult] = useState<{ success: boolean, message: string } | null>(null);

    const refresh = useCallback(async () => {
        showLoading("Loading data");
        if (!token) return;
        const params = new URLSearchParams({ limit: "200" });
        if (filters.action) params.set("action", filters.action);
        if (filters.level) params.set("level", filters.level);
        const res = await adminRequest<AdminLog[]>("GET", `/logs?${params.toString()}`, token);
        if (res.success) setLogs(res.data ?? []);
        else setResult(res);

        dismissLoading();
    }, [token, filters, showLoading, dismissLoading]);

    useEffect(() => {
        refresh();
    }, [refresh]);

    return (
        <Panel title="System log" actions={<CustomButtons.Secondary onClick={refresh} title="Refresh" icon={<RefreshCw size={14} />} />}>
            <div className="flex flex-wrap items-center gap-2">
                <Input value={action} onChange={setAction} placeholder="Action, e.g. license.activated or request" />
                <CustomButtons.Secondary onClick={() => setFilters((current) => ({ ...current, action: action.trim() }))} title="Search" text="Search" />
                <Select
                    value={filters.level}
                    onChange={(level) => setFilters((current) => ({ ...current, level }))}
                    options={[{ value: "", label: "All levels" }, { value: "info", label: "Info" }, { value: "warning", label: "Warning" }, { value: "error", label: "Error" }]}
                />
            </div>

            <Message result={result} />

            <Table
                rows={logs}
                rowKey={(log) => log.id}
                columns={[
                    { label: "Time", render: (log) => <span className="whitespace-nowrap">{formatToLocalDateTime(log.created_at)}</span> },
                    { label: "Level", render: (log) => <span className={levelClass[log.level]}>{log.level}</span> },
                    { label: "Action", render: (log) => <span className="font-semibold">{log.action}</span> },
                    { label: "User", render: (log) => log.user_id ?? "-" },
                    { label: "Entity", render: (log) => log.entity_type ? `${log.entity_type} ${log.entity_id ?? ""}` : "-" },
                    { label: "Details", render: (log) => <code className="break-all text-umnyama/70">{JSON.stringify(log.details)}</code> }
                ]}
            />
        </Panel>
    );
};
export default AdminLogs;
