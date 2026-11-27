import { useEffect } from "react";
import { HeaderTools, Footer, CustomUI, LoginForm, AdminStats, AdminShopItems, AdminPromoCodes, AdminLicenseKeys, AdminInvites, AdminUsers, AdminLogs } from "../components/index.ts";
import { useAuthState, useShopState } from "../store/zustStore.ts";

export default function Admin() {
    const { user, fetchMe, logout } = useAuthState();
    const { fetchShopItems } = useShopState();

    useEffect(() => {
        fetchMe();
        fetchShopItems();
    }, [fetchMe, fetchShopItems]);

    return (
        <main className="min-h-screen relative flex flex-col items-center justify-start gap-4 px-4">
            <HeaderTools />

            <section className="w-full min-h-screen flex flex-col gap-6 py-6">
                <div className="flex items-center justify-between gap-2">
                    <CustomUI.MainHeader title="Admin" />
                    {user && <button onClick={logout} className="text-xs text-umnyama/60 underline">Sign out {user.email}</button>}
                </div>

                {!user ? (
                    <div className="flex flex-col items-start gap-3">
                        <p className="text-sm text-umnyama/70">Sign in with your admin account.</p>
                        <LoginForm />
                    </div>
                ) : !user.isAdmin ? (
                    <p className="text-sm text-umnyama/70">This account doesn't have admin access.</p>
                ) : (
                    <div className="flex flex-col gap-6">
                        <AdminStats />
                        <div className="grid grid-cols-1 xl:grid-cols-2 gap-6 items-start">
                            <AdminShopItems />
                            <AdminPromoCodes />
                            <AdminInvites />
                            <AdminLicenseKeys />
                        </div>
                        <AdminUsers />
                        <AdminLogs />
                    </div>
                )}
            </section>

            <Footer />
        </main>
    );
};
