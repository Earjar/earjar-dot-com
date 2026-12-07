// building blocks shared by the admin dashboard sections

const inputClass ="border border-umnyama/20 rounded-md px-3 py-2 text-sm text-umnyama outline-none focus:ring-2 focus:ring-black bg-transparent";

interface PanelProps {
    title: string;
    actions?: React.ReactNode;
    children: React.ReactNode;
};
export const Panel: React.FC<PanelProps> = ({ title, actions, children }) => (
    <section className="w-full flex flex-col gap-4 bg-white/70 border border-umnyama/10 rounded-md p-5">
        <div className="flex items-center justify-between gap-2">
            <h2 className="text-base font-bold text-umnyama">{title}</h2>
            {actions}
        </div>
        {children}
    </section>
);

interface TabsProps<T extends string> {
    tabs: readonly T[];
    active: T;
    onChange: (tab: T) => void;
};
export const Tabs = <T extends string,>({ tabs, active, onChange }: TabsProps<T>) => (
    <nav role="tablist" className="flex flex-wrap gap-1 border border-nguni/10 bg-white/70 rounded-md p-1">
        {tabs.map((tab) => (
            <button
                key={tab}
                role="tab"
                aria-selected={tab === active}
                onClick={() => onChange(tab)}
                className={`px-3 py-1.5 text-xs rounded-lg border-1 border-umnyama shadow-[2px_2px_0_0_var(--color-umnyama)] transition-colors ${tab === active ? "bg-nguni text-white" : "bg-white text-umnyama/70 hover:bg-bone"}`}
            >
                {tab}
            </button>
        ))}
    </nav>
);

interface InputProps {
    value: string;
    onChange: (value: string) => void;
    placeholder?: string;
    type?: "text" | "email" | "number" | "date" | "url";
};
export const Input: React.FC<InputProps> = ({ value, onChange, placeholder, type = "text" }) => (
    <input type={type} value={value} onChange={(e) => onChange(e.target.value)} placeholder={placeholder} title={placeholder} className={inputClass} />
);

interface SelectProps {
    value: string;
    onChange: (value: string) => void;
    options: { value: string, label: string }[];
};
export const Select: React.FC<SelectProps> = ({ value, onChange, options }) => (
    <select value={value} onChange={(e) => onChange(e.target.value)} className={inputClass}>
        {options.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}
    </select>
);

export const FileInput: React.FC<{ onChange: (file: File | null) => void, accept?: string }> = ({ onChange, accept }) => (
    <input type="file" accept={accept} onChange={(e) => onChange(e.target.files?.[0] ?? null)} className="text-xs text-umnyama" />
);

// shows the result of the last action, red when it failed
export const Message: React.FC<{ result: { success: boolean, message: string } | null }> = ({ result }) => (
    result ? <p role="status" className={`text-xs ${result.success ? "text-lush" : "text-red-700"}`}>{result.message}</p> : null
);

interface TableProps<T> {
    rows: T[];
    rowKey: (row: T) => string | number;
    columns: { label: string, render: (row: T) => React.ReactNode }[];
};
export const Table = <T,>({ rows, rowKey, columns }: TableProps<T>) => (
    rows.length === 0 ? (
        <p className="text-sm text-umnyama/60">Nothing here yet.</p>
    ) : (
        <div className="w-full overflow-x-auto">
            <table className="w-full text-left text-xs text-umnyama">
                <thead>
                    <tr className="border-b border-umnyama/15">
                        {columns.map((column) => <th key={column.label} className="py-2 pr-4 font-semibold whitespace-nowrap">{column.label}</th>)}
                    </tr>
                </thead>
                <tbody>
                    {rows.map((row) => (
                        <tr key={rowKey(row)} className="border-b border-umnyama/5 align-top">
                            {columns.map((column) => <td key={column.label} className="py-2 pr-4">{column.render(row)}</td>)}
                        </tr>
                    ))}
                </tbody>
            </table>
        </div>
    )
);
