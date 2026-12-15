import { useEffect, useMemo } from "react";
import { useNavigate } from "react-router-dom";
import { CheckoutForm, OrderSummary, LoginForm, CustomUI, CustomButtons } from "../components/index.ts";
import { useShopState, useAuthState } from "../store/zustStore.ts";
import { sumPrices } from "../utils/priceUtils.ts";

export default function Checkout() {
    const navigate = useNavigate();
    const { shopItems, removeShopItem } = useShopState();
    const { user, fetchMe } = useAuthState();

    useEffect(() => {
        fetchMe();
    }, [fetchMe]);

    const total = useMemo(() => sumPrices(shopItems), [shopItems]);

    return (
        <main className="min-h-screen relative flex flex-col items-center justify-start gap-4 px-4">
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
                    <div className="flex justify-center">
                        <LoginForm subtitle="Sign in to check out. Your license keys are linked to your account so you can download your plugins again any time." />
                    </div>
                ) : (
                    // on mobile the summary comes first so the total is visible before the form
                    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 items-start">
                        <div className="order-2 lg:order-1 lg:col-span-2">
                            <CheckoutForm total={total} goBack={() => navigate("/shop")} />
                        </div>
                        <div className="order-1 lg:order-2">
                            <OrderSummary
                                items={shopItems}
                                total={total}
                                removeItem={removeShopItem}
                            />
                        </div>
                    </div>
                )}
            </section>
        </main>
    );
};
