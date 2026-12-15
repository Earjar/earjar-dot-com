import { create } from "zustand";
import { persist, createJSONStorage } from "zustand/middleware";
import * as ShopTypes from "../types/shopTypes.ts";
import * as AuthTypes from "../types/authTypes.ts";
import { makeRequest } from "../api/client.ts";

export const useAuthState = create<AuthTypes.AuthProps>()(
    persist(
        (set, get) => ({
            token: null,
            user: null,
            requestCode: async (email: string, profile?: AuthTypes.Profile) => {
                const res = await makeRequest("POST", "/auth/code", profile
                    ? { email, mode: "register", name: profile.name, tester_type: profile.testerType, daw: profile.daw }
                    : { email, mode: "login" });
                return {
                    success: res.success,
                    message: typeof res.message === "string" ? res.message : res.success ? "Code sent" : "Could not send the code, please try again."
                };
            },
            verifyCode: async (email: string, code: string) => {
                const res = await makeRequest<{ token: string, user: AuthTypes.User }>("POST", "/auth/verify", { email, code });
                if (!res.success || !res.data?.token) {
                    return { success: false, message: typeof res.message === "string" ? res.message : "Could not sign in, please try again." };
                }
                set({ token: res.data.token, user: res.data.user });
                return { success: true };
            },
            fetchMe: async () => {
                const token = get().token;
                if (!token) return;
                const res = await makeRequest<AuthTypes.User>("GET", "/auth/me", undefined, token);
                set(res.success ? { user: res.data } : { token: null, user: null });
            },
            logout: async () => {
                const token = get().token;
                set({ token: null, user: null });
                if (token) await makeRequest("POST", "/auth/logout", undefined, token);
            }
        }),
        {
            name: 'earjar-auth-storage',
            storage: createJSONStorage(() => localStorage),
            partialize: (state) => ({ token: state.token, user: state.user })
        }
    )
);

export const useShopState = create<ShopTypes.ShopProps>()(
    persist(
        (set, get) => ({
            shopItems: [],
            addShopItem: (payload: ShopTypes.ShopItem) => set((state) => ({
                shopItems: state.shopItems.some((item) => item.id === payload.id)
                    ? state.shopItems
                    : [...state.shopItems, payload]
            })),
            removeShopItem: (payload: ShopTypes.ShopItem) => set((state) => ({
                shopItems: state.shopItems.filter((item) => item.id !== payload.id)
            })),
            clearShopItems: () => set(() => ({ shopItems: [] })),

            plugins: [],
            pluginsLoading: false,
            pluginsError: "",
            fetchShopItems: async () => {
                // home and shop both call this on mount, skip if a request is already running
                if (get().pluginsLoading) return;
                set({ pluginsLoading: true, pluginsError: "" });

                const res = await makeRequest("GET", "/shop/items");
                if (!res.success || !Array.isArray(res.data)) {
                    set({ pluginsLoading: false, pluginsError: "Could not load the shop, please try again." });
                    return;
                }
                set({ plugins: res.data as ShopTypes.Plugin[], pluginsLoading: false });
            }
        }),
        {
            name: 'earjar-shop-storage',
            storage: createJSONStorage(() => localStorage),
            partialize: (state) => ({ shopItems: state.shopItems }),
            // v1 stores prices in cents, carts saved before that had string prices so they are dropped
            version: 1,
            migrate: () => ({ shopItems: [] }) as unknown as ShopTypes.ShopProps
        }
    )
);
