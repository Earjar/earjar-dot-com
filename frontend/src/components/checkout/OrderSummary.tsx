import { Trash } from "lucide-react";
import { CustomUI, CustomButtons } from "../index.ts";
import { formatZAR } from "../../utils/priceUtils.ts";
import type { ShopItem } from "../../types/shopTypes.ts";

interface OrderSummaryProps {
    items: ShopItem[];
    total: number;
    removeItem: (item: ShopItem) => void;
};

const SummaryRow: React.FC<{ label: string, value: string, bold?: boolean }> = ({ label, value, bold = false }) => (
    <div className={`flex items-center justify-between text-sm text-umnyama ${bold ? "font-bold" : ""}`}>
        <span>{label}</span>
        <span>{value}</span>
    </div>
);

const OrderSummary: React.FC<OrderSummaryProps> = ({ items, total, removeItem }) => {
    return (
        <aside className="w-full flex flex-col gap-4 bg-white/70 border border-umnyama/10 rounded-md p-5">
            <h2 className="text-base font-bold text-umnyama">Order Summary</h2>

            <ul className="flex flex-col gap-3">
                {items.map((item) => (
                    <li key={item.id} className="flex items-center justify-between gap-2 text-sm text-umnyama">
                        <div className="flex items-center gap-3">
                            <img src={item.cover} alt="" className="w-10 h-10 rounded-md shadow-xs shadow-gray-600" />
                            <div className="flex flex-col">
                                <span className="font-semibold">{item.name}</span>
                                <span className="text-xs text-umnyama/60">{item.specs[0]?.type}</span>
                            </div>
                        </div>
                        <div className="flex items-center gap-2">
                            <span>{formatZAR(item.price)}</span>
                            <CustomButtons.Default
                                disabled={false}
                                onClick={() => removeItem(item)}
                                title={`Remove ${item.name}`}
                                icon={<Trash size={14} className="text-umnyama/50 hover:text-red-600" />}
                            />
                        </div>
                    </li>
                ))}
            </ul>

            <CustomUI.DarkSeperator />

            <SummaryRow label="Subtotal" value={formatZAR(total)} />

            <CustomUI.DarkSeperator />

            <SummaryRow label="Order Total" value={formatZAR(total)} bold />
        </aside>
    );
};
export default OrderSummary;
