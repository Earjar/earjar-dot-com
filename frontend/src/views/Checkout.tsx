import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { HeaderTools, Footer, CheckoutForm, OrderSummary, LoginForm, CustomUI, CustomButtons } from "../components/index.ts";
import { useShopState, useAuthState } from "../store/zustStore.ts";
import { sumPrices } from "../utils/priceUtils.ts";
import { applyPromo } from "../api/checkout.ts";
import type { AppliedPromo } from "../types/checkoutTypes.ts";

export default function Checkout() {
    const navigate = useNavigate();
    const { shopItems, removeShopItem } = useShopState();
    const { token, user, fetchMe } = useAuthState();
    const [promo, setPromo] = useState<AppliedPromo | null>(null);

    useEffect(() => {
        fetchMe();
    }, [fetchMe]);

    // the discount was worked out for the old cart, so changing it means applying the code again
    useEffect(() => {
        setPromo(null);
    }, [shopItems]);

    const subtotal = useMemo(() => sumPrices(shopItems), [shopItems]);
    const discount = promo?.discount ?? 0;
    const total = subtotal - discount;

    const submitPromo = async (code: string) => {
        if (!token) return "Please sign in first.";
        const res = await applyPromo(shopItems.map((item) => item.id), code, token);
        if (!res.success || !res.data) return res.message ?? "Could not apply the promo code.";
        setPromo(res.data);
        return null;
    };

    return (
        <main className="min-h-screen relative flex flex-col items-center justify-start gap-4 px-4">
            <HeaderTools />

            <section className="w-full min-h-screen flex flex-col gap-6 py-6">
                <CustomUI.MainHeader title="Checkout" />

                {shopItems.length === 0 ? (
                    <div className="flex flex-col items-start gap-3">
                        <p className="text-sm text-umnyama/70">Your cart is empty.</p>
                        <CustomButtons.Safe
                            disabled={false}
                            onClick={() => navigate("/shop")}
                            title="Go to the shop"
                            text="Browse the shop"
                        />
                    </div>
                ) : !user ? (
                    <div className="flex flex-col items-start gap-3 max-w-md bg-white/70 border border-umnyama/10 rounded-md p-5">
                        <h2 className="text-base font-bold text-umnyama">Sign in to check out</h2>
                        <p className="text-sm text-umnyama/70">Your license keys are linked to your account so you can download your plugins again any time.</p>
                        <LoginForm />
                    </div>
                ) : (
                    // on mobile the summary comes first so the total is visible before the form
                    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 items-start">
                        <div className="order-2 lg:order-1 lg:col-span-2">
                            <CheckoutForm items={shopItems} total={total} promoCode={promo?.code ?? null} goBack={() => navigate("/shop")} />
                        </div>
                        <div className="order-1 lg:order-2">
                            <OrderSummary
                                items={shopItems}
                                subtotal={subtotal}
                                discount={discount}
                                total={total}
                                removeItem={removeShopItem}
                                promoCode={promo?.code ?? null}
                                applyPromo={submitPromo}
                                removePromo={() => setPromo(null)}
                            />
                        </div>
                    </div>
                )}
            </section>

            <Footer />
        </main>
    );
};
