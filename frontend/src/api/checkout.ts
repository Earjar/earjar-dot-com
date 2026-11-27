import { makeRequest } from "./client.ts";
import type { AppliedPromo, CheckoutRequest, CheckoutResponse, Order } from "../types/checkoutTypes.ts";

const errorMessage = (message: unknown, fallback: string) => typeof message === "string" ? message : fallback;

export const applyPromo = async (items: string[], code: string, token: string): Promise<{ success: boolean, message?: string, data?: AppliedPromo }> => {
    const res = await makeRequest("POST", "/payment/promo", { items, code }, token);
    if (!res.success) return { success: false, message: errorMessage(res.message, "Could not apply the promo code.") };
    return { success: true, data: res.data as AppliedPromo };
};

export const createCheckout = async (payload: CheckoutRequest, token: string): Promise<{ success: boolean, message?: string, data?: CheckoutResponse }> => {
    const res = await makeRequest("POST", "/payment/checkout", payload, token);
    if (!res.success || !res.data?.checkoutUrl) {
        return { success: false, message: errorMessage(res.message, "Could not start checkout, please try again.") };
    }
    return { success: true, data: res.data as CheckoutResponse };
};

export const fetchOrder = async (reference: string, token: string): Promise<{ success: boolean, message?: string, data?: Order }> => {
    const res = await makeRequest("GET", `/payment/orders/${encodeURIComponent(reference)}`, undefined, token);
    if (!res.success) return { success: false, message: errorMessage(res.message, "Could not load your order.") };
    return { success: true, data: res.data as Order };
};

export const fetchDownloadUrl = async (shopItemId: string, token: string): Promise<{ success: boolean, message?: string, data?: { url: string } }> => {
    const res = await makeRequest("GET", `/shop/download/${encodeURIComponent(shopItemId)}`, undefined, token);
    if (!res.success) return { success: false, message: errorMessage(res.message, "Could not start the download.") };
    return { success: true, data: res.data };
};
