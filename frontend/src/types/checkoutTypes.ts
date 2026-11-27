// what the frontend sends to POST /payment/checkout
// prices are never sent, the backend looks them up from the item ids so they can't be tampered with
export type CheckoutRequest = {
    items: string[];
    promoCode?: string;
};

// what the backend sends back once the order is created
export type CheckoutResponse = {
    orderId: string;
    // the payment provider's page, or straight to /checkout/success when the order is free
    checkoutUrl: string;
};

// POST /payment/promo
export type AppliedPromo = {
    code: string;
    discountPercent: number;
    // cents (ZAR)
    discount: number;
    total: number;
};

export type License = {
    shopItemId: string;
    name: string;
    licenseKey: string;
};

// GET /payment/orders/{reference}
export type Order = {
    orderId: string;
    status: "pending" | "paid" | "failed";
    total: number;
    licenses: License[];
    discordUrl: string;
};
