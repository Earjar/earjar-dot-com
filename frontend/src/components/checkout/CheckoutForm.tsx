import { useState } from "react";
import { ChevronLeft, Lock } from "lucide-react";
import { formatZAR } from "../../utils/priceUtils.ts";
import { useAuthState, useShopState } from "../../store/zustStore.ts";
import { useUIContext } from "../../context/useUIContext.ts";

interface CheckoutFormProps {
    itemId: string;
    total: number;
    goBack: () => void;
};

const CheckoutForm: React.FC<CheckoutFormProps> = ({ itemId, total, goBack }) => {
    const { user, logout } = useAuthState();
    const { clearShopItems, fetchShopItems } = useShopState();
    const { showLoading, dismissLoading } = useUIContext();
    const [submitting, setSubmitting] = useState<boolean>(false);
    const [error, setError] = useState<string>("");

    const completeCheckout = async () => {
        setSubmitting(true);
        setError("");
        // the cart is saved in the browser, so fetch the item again for its current Moonbase link
        showLoading("Taking you to checkout");
        await fetchShopItems();
        dismissLoading();
        const plugin = useShopState.getState().plugins.find((item) => item.id === itemId);
        if (!plugin?.available || !plugin.moonbaseUrl) {
            setSubmitting(false);
            setError("Checkout isn't available right now, please try again later.");
            return;
        }
        // the purchase is completed on Moonbase, so the cart is done here
        clearShopItems();
        window.location.assign(plugin.moonbaseUrl);
    };

    return (
        <section className="w-full flex flex-col gap-6 bg-white/70 border border-umnyama/10 rounded-md p-5">
            <button onClick={goBack} className="self-start flex items-center gap-1 text-sm font-semibold text-umnyama">
                <ChevronLeft size={16} /> Back
            </button>

            <div className="flex flex-col gap-2">
                <h2 className="text-base font-bold text-umnyama">Account</h2>
                <p className="text-sm text-umnyama/80">Signed in as <span className="font-semibold">{user?.email}</span></p>
                <button onClick={logout} className="self-start text-xs text-umnyama/60 underline">Not you? Sign out</button>
            </div>

            <div className="flex flex-col gap-4">
                <h2 className="text-base font-bold text-umnyama">Payment information</h2>
                {/* card details are entered on Moonbase's page, never in our own inputs */}
                <div className="flex flex-col items-center justify-center gap-2 border border-dashed border-umnyama/25 rounded-md px-4 py-10 text-center">
                    <Lock size={20} className="text-umnyama/40" />
                    <p className="text-sm text-umnyama/70">You'll be taken to our secure Moonbase store to complete your purchase.</p>
                    <p className="text-xs text-umnyama/50">Payment is handled by Moonbase and never touches our servers.</p>
                </div>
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
                    onClick={completeCheckout}
                    title="Complete checkout"
                    className="px-6 py-2.5 border-1 border-umnyama shadow-[3px_3px_0_0_var(--color-umnyama)] rounded-lg text-sm font-semibold text-chalk bg-lush hover:bg-lush/90 disabled:bg-lush/40 disabled:shadow-none disabled:cursor-not-allowed"
                >
                    {submitting ? "Taking you to checkout..." : `Complete checkout ${formatZAR(total)}`}
                </button>
            </div>
        </section>
    );
};
export default CheckoutForm;
