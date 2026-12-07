import { useState } from "react";
import { ChevronLeft, Lock } from "lucide-react";
import { formatZAR } from "../../utils/priceUtils.ts";
import { createCheckout } from "../../api/checkout.ts";
import { useAuthState } from "../../store/zustStore.ts";
import type { ShopItem } from "../../types/shopTypes.ts";

interface CheckoutFormProps {
    items: ShopItem[];
    total: number;
    promoCode: string | null;
    goBack: () => void;
};

const CheckoutForm: React.FC<CheckoutFormProps> = ({ items, total, promoCode, goBack }) => {
    const { token, user, logout } = useAuthState();
    const [submitting, setSubmitting] = useState<boolean>(false);
    const [error, setError] = useState<string>("");

    const confirmPayment = async () => {
        if (!token) return;
        setSubmitting(true);
        setError("");

        const res = await createCheckout({
            items: items.map((item) => item.id),
            promoCode: promoCode ?? undefined
        }, token);

        if (!res.success || !res.data) {
            setError(res.message ?? "Could not start checkout, please try again.");
            setSubmitting(false);
            return;
        }
        // hand over to the payment provider's page (or straight to success for free orders), it redirects back to /checkout/success or /checkout/cancelled
        window.location.assign(res.data.checkoutUrl);
    };

    return (
        <section className="w-full flex flex-col gap-6 bg-white/70 border border-umnyama/10 rounded-md p-5">
            <button onClick={goBack} className="self-start flex items-center gap-1 text-sm font-semibold text-umnyama">
                <ChevronLeft size={16} /> Back
            </button>

            <div className="flex flex-col gap-2">
                <h2 className="text-base font-bold text-umnyama">Account</h2>
                <p className="text-sm text-umnyama/80">Signed in as <span className="font-semibold">{user?.email}</span></p>
                <p className="text-xs text-umnyama/60">Your license key and download link will be sent to this email address.</p>
                <button onClick={logout} className="self-start text-xs text-umnyama/60 underline">Not you? Sign out</button>
            </div>

            <div className="flex flex-col gap-4">
                <h2 className="text-base font-bold text-umnyama">Payment information</h2>
                {total === 0 ? (
                    <p className="text-sm text-umnyama/70">Your promo code covers the full price, no card is needed.</p>
                ) : (
                    // card details are entered on the payment provider's page, never in our own inputs
                    <div className="flex flex-col items-center justify-center gap-2 border border-dashed border-umnyama/25 rounded-md px-4 py-10 text-center">
                        <Lock size={20} className="text-umnyama/40" />
                        <p className="text-sm text-umnyama/70">You'll be taken to our payment provider's secure page to pay.</p>
                        <p className="text-xs text-umnyama/50">Card details are handled by our payment provider and never touch our servers.</p>
                    </div>
                )}
            </div>

            {error && (
                <p role="alert" className="text-sm text-red-700 border border-red-600/30 bg-red-600/5 rounded-md px-4 py-3">{error}</p>
            )}

            <div className="flex items-center gap-3">
                <button
                    onClick={goBack}
                    className="px-6 py-2.5 border-1 border-umnyama shadow-[3px_3px_0_0_var(--color-umnyama)] rounded-lg bg-white text-sm font-semibold text-umnyama hover:bg-bone"
                >
                    Back
                </button>
                <button
                    disabled={submitting}
                    onClick={confirmPayment}
                    title="Confirm order"
                    className="px-6 py-2.5 border-1 border-umnyama shadow-[3px_3px_0_0_var(--color-umnyama)] rounded-lg text-sm font-semibold text-chalk bg-lush hover:bg-lush/90 disabled:bg-lush/40 disabled:shadow-none disabled:cursor-not-allowed"
                >
                    {submitting ? "Placing your order..." : total === 0 ? "Get it free" : `Confirm Payment ${formatZAR(total)}`}
                </button>
            </div>
        </section>
    );
};
export default CheckoutForm;
