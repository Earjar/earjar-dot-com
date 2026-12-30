export type Specs = {
    type: string;
    voices: string;
    presets: string;
    synthesis: string;
};

export type Plugin = {
    id: string;
    name: string;
    tagline: string;
    description: string;
    cover?: string;
    video?: string;
    specs: Specs[];
    // price in cents (ZAR), null when the plugin isn't for sale yet
    price: number | null;
    available: boolean;
    // Moonbase buy link that "Complete checkout" sends the buyer to
    moonbaseUrl: string | null;
};

export type ShopItem = {
    id: string;
    name: string;
    // price in cents (ZAR)
    price: number;
    specs: Specs[];
    cover: string;
};

export interface ShopProps
{
    shopItems: ShopItem[];
    addShopItem: (payload: ShopItem) => void;
    removeShopItem: (payload: ShopItem) => void;
    clearShopItems: () => void;
    // the plugin catalog from GET /shop/items, not persisted
    plugins: Plugin[];
    pluginsLoading: boolean;
    pluginsError: string;
    fetchShopItems: () => Promise<void>;
};

export const toShopItem = (plugin: Plugin): ShopItem => ({
    id: plugin.id,
    name: plugin.name,
    price: plugin.price ?? 0,
    specs: plugin.specs,
    cover: plugin.cover ?? "/images/placeholder.png"
});
