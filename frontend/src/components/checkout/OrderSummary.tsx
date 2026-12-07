import { useState } from "react";
import { Trash, Ticket } from "lucide-react";
import { CustomUI, CustomButtons } from "../index.ts";
import { formatZAR } from "../../utils/priceUtils.ts";
import type { ShopItem } from "../../types/shopTypes.ts";

interface OrderSummaryProps {
    items: ShopItem[];
    subtotal: number;
    discount: number;
    total: number;
    removeItem: (item: ShopItem) => void;
    promoCode: string | null;
    // resolves to an error message, or null when the code was applied
    applyPromo: (code: string) => Promise<string | null>;
    removePromo: () => void;
};

const SummaryRow: React.FC<{ label: string, value: string, bold?: boolean }> = ({ label, value, bold = false }) => (
    <div className={`flex items-center justify-between text-sm text-umnyama ${bold ? "font-bold" : ""}`}>
        <span>{label}</span>
        <span>{value}</span>
    </div>
);

const OrderSummary: React.FC<OrderSummaryProps> = ({ items, subtotal, discount, total, removeItem, promoCode, applyPromo, removePromo }) => {
    const [code, setCode] = useState<string>("");
    const [applying, setApplying] = useState<boolean>(false);
    const [promoError, setPromoError] = useState<string>("");

    const apply = async () => {
        setApplying(true);
        setPromoError(await applyPromo(code.trim()) ?? "");
        setApplying(false);
    };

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

            <div className="flex flex-col gap-2">
                <SummaryRow label="Subtotal" value={formatZAR(subtotal)} />
                <SummaryRow label="Discount" value={discount > 0 ? `-${formatZAR(discount)}` : formatZAR(0)} />
            </div>

            <CustomUI.DarkSeperator />

            <SummaryRow label="Order Total" value={formatZAR(total)} bold />

            {discount > 0 && (
                <div className="flex items-center justify-between border border-lush bg-lush/10 rounded-md px-4 py-3 text-sm text-lush font-semibold">
                    <span>Your total saving on this order</span>
                    <span>{formatZAR(discount)}</span>
                </div>
            )}

            {promoCode ? (
                <div className="flex items-center justify-between text-sm text-umnyama">
                    <span className="flex items-center gap-2"><Ticket size={16} /> <b>{promoCode}</b> applied</span>
                    <button onClick={removePromo} className="text-xs text-umnyama/60 underline">Remove</button>
                </div>
            ) : (
                <div className="flex flex-col gap-1">
                    <div className="flex items-center gap-2">
                        <div className="flex-1 flex items-center gap-2 border border-umnyama/15 rounded-md px-3 py-2 text-umnyama/60">
                            <Ticket size={16} />
                            <input
                                value={code}
                                onChange={(e) => setCode(e.target.value)}
                                placeholder="Promo code"
                                className="w-full bg-transparent text-sm text-umnyama outline-none"
                            />
                        </div>
                        <button
                            disabled={code.trim().length === 0 || applying}
                            onClick={apply}
                            title="Apply promo code"
                            className="px-4 py-2 border-1 border-umnyama shadow-[3px_3px_0_0_var(--color-umnyama)] rounded-lg bg-white text-sm text-umnyama disabled:text-umnyama/40 disabled:shadow-none disabled:cursor-not-allowed"
                        >
                            {applying ? "Applying..." : "Apply"}
                        </button>
                    </div>
                    {promoError && <span className="text-xs text-red-600">{promoError}</span>}
                </div>
            )}
        </aside>
    );
};
export default OrderSummary;
