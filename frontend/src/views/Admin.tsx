import { useEffect, useState } from "react";
import { HeaderTools, Footer, LoginForm, AdminStats, AdminShopItems, AdminPromoCodes, AdminLicenseKeys, AdminInvites, AdminUsers, AdminLogs } from "../components/index.ts";
import { Tabs } from "../components/admin/AdminUI.tsx";
import { useAuthState, useShopState } from "../store/zustStore.ts";

const TABS = ["Overview", "Shop Admin", "Manage Users/Customers", "System Logs"] as const;
type AdminTab = typeof TABS[number];

export default function Admin() {
    const { user, fetchMe } = useAuthState();
    const { fetchShopItems } = useShopState();
    const [tab, setTab] = useState<AdminTab>("Overview");

    useEffect(() => {
        fetchMe();
        fetchShopItems();
    }, [fetchMe, fetchShopItems]);

    return (
        <main className="min-h-screen relative flex flex-col items-center justify-start gap-4 px-4">
            <HeaderTools />

            <section className="w-full min-h-screen flex flex-col gap-6 py-6">
                {/* admin header row */}
                <div className="flex flex-wrap items-center justify-between gap-3">
                    {user?.isAdmin && <Tabs tabs={TABS} active={tab} onChange={setTab} />}
                </div>

                {!user ? (
                    <div className="flex flex-col items-start gap-3">
                        <p className="text-sm text-umnyama/70">Sign in with your admin account.</p>
                        <LoginForm />
                    </div>
                ) : !user.isAdmin ? (
                    <p className="text-sm text-umnyama/70">This account doesn't have admin access.</p>
                ) : (
                    <>
                        {tab === "Overview" && <AdminStats />}

                        {tab === "Shop Admin" && (
                            <div className="grid grid-cols-1 xl:grid-cols-2 gap-6 items-start">
                                <AdminShopItems />
                                <div className="grid grid-cols-1 items-start gap-2">
                                    <AdminLicenseKeys />
                                    <AdminPromoCodes />
                                </div>
                            </div>
                        )}

                        {tab === "Manage Users/Customers" && (
                            <div className="flex flex-col gap-6">
                                <AdminUsers />
                                <AdminInvites />
                            </div>
                        )}

                        {tab === "System Logs" && <AdminLogs />}
                    </>
                )}
            </section>

            <Footer />
        </main>
    );
};
