import { useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { CheckCircle, Download } from "lucide-react";
import { HeaderTools, Footer, CustomButtons } from "../components/index.ts";
import { useShopState, useAuthState } from "../store/zustStore.ts";
import { fetchOrder, fetchDownloadUrl } from "../api/checkout.ts";
import type { Order } from "../types/checkoutTypes.ts";

export default function CheckoutSuccess() {
    const navigate = useNavigate();
    const [searchParams] = useSearchParams();
    const { clearShopItems } = useShopState();
    const { token } = useAuthState();
    const [order, setOrder] = useState<Order | null>(null);
    const [error, setError] = useState<string>("");
    const orderId = searchParams.get("order");

    // landing here means the order went through, so the cart is done
    useEffect(() => {
        clearShopItems();
    }, [clearShopItems]);

    // paid orders are confirmed by the payment provider's webhook, which can land a few seconds after the redirect, so poll until it does
    useEffect(() => {
        if (!orderId || !token) return;
        let attempts = 0;
        let timer: ReturnType<typeof setTimeout>;
        const load = async () => {
            const res = await fetchOrder(orderId, token);
            if (!res.success || !res.data) {
                setError(res.message ?? "Could not load your order.");
                return;
            }
            setOrder(res.data);
            if (res.data.status === "pending" && ++attempts < 20) timer = setTimeout(load, 3000);
        };
        load();
        return () => clearTimeout(timer);
    }, [orderId, token]);

    const download = async (shopItemId: string) => {
        if (!token) return;
        const res = await fetchDownloadUrl(shopItemId, token);
        if (!res.success || !res.data) {
            setError(res.message ?? "Could not start the download.");
            return;
        }
        window.location.assign(res.data.url);
    };

    return (
        <main className="min-h-screen relative flex flex-col items-center justify-start gap-4 px-4">
            <HeaderTools />

            <section className="w-full min-h-screen flex flex-col items-center gap-4 py-16 text-center">
                <CheckCircle size={40} className="text-lush" />
                <h1 className="text-lg md:text-2xl font-light text-umnyama">Thank you for your order</h1>
                {orderId && (
                    <p className="text-sm text-umnyama/70">Order reference: <span className="font-bold text-umnyama">{orderId}</span></p>
                )}

                {order?.status === "pending" && (
                    <p className="text-sm text-umnyama/70 max-w-md">We're confirming your payment, this usually takes a few seconds...</p>
                )}

                {order?.status === "paid" && (
                    <div className="w-full max-w-md flex flex-col gap-3 text-left">
                        {order.licenses.map((license) => (
                            <div key={license.shopItemId} className="flex items-center justify-between gap-2 bg-white/70 border border-umnyama/10 rounded-md p-4">
                                <div className="flex flex-col">
                                    <span className="text-sm font-semibold text-umnyama">{license.name}</span>
                                    <code className="text-xs text-umnyama/70 select-all">{license.licenseKey}</code>
                                </div>
                                <CustomButtons.Safe
                                    disabled={false}
                                    onClick={() => download(license.shopItemId)}
                                    title={`Download ${license.name}`}
                                    icon={<Download size={14} />}
                                    text="Download"
                                />
                            </div>
                        ))}
                        <p className="text-xs text-umnyama/60">Your license keys have also been emailed to you. You'll need the key to unlock the plugin after installing it.</p>
                        {order.discordUrl && (
                            <a href={order.discordUrl} target="_blank" rel="noreferrer" className="text-sm font-semibold text-lush underline">Join the Earjar community on Discord</a>
                        )}
                    </div>
                )}

                {!token && <p className="text-sm text-umnyama/70 max-w-md">Sign in at checkout to see your downloads.</p>}
                {error && <p role="alert" className="text-sm text-red-700">{error}</p>}

                <CustomButtons.Safe
                    disabled={false}
                    onClick={() => navigate("/shop")}
                    title="Back to the shop"
                    text="Back to the shop"
                />
            </section>

            <Footer />
        </main>
    );
};
