import { useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { useNavigate } from "react-router-dom";
import { LogIn, LogOut } from "lucide-react";
import { CustomUI, CustomButtons, CartModal, LoginForm } from "..";
import { useAuthState } from "../../store/zustStore.ts";

const shopIsLive = import.meta.env.VITE_SHOP_IS_LIVE as string === "true";

const HeaderTools = () => {
    const navigate = useNavigate();
    const location = window.location.pathname;
    const [mobileOpen, setMobileOpen] = useState(false);
    const [loginOpen, setLoginOpen] = useState(false);
    const { user, logout } = useAuthState();

    const links = [
        { id: 1, label: "Home", action: () => navigate("/"), active: location === "/", locked: false },
        { id: 2, label: "Shop", action: () => navigate("/shop"), active: location === "/shop", locked: false || !shopIsLive },
        { id: 2, label: "Admin", action: () => navigate("/admin"), active: location === "/admin", disabled: !user?.isAdmin, locked: !user?.isAdmin, },
    ];

    return (
        <div className="w-full rounded-xs text-bone relative">
            <motion.header
                className="w-full flex flex-col md:flex-row md:items-center md:justify-between mb-2"
                initial={{ opacity: 0, scale: 0.95 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ duration: 0.6, ease: [0.16, 1, 0.3, 1] }}
            >
                {/* Top bar */}
                <div className="w-full flex items-center justify-between">
                    <div className="w-25 h-10 md:w-45 md:h-15 mr-0 md:mr-6">
                        <img src="/images/logo-wide.png" className="w-full h-full" />
                    </div>

                    {/* navigation */}
                    <div className="hidden md:flex items-center justify-center w-full gap-6">
                        {links.map(item => {
                            if (!item.locked) {
                                return (
                                    <CustomButtons.Link
                                        disabled={false}
                                        active={item.active}
                                        onClick={item.action}
                                        title={item.label}
                                        text={item.label}
                                    />
                                )
                            }
                        })}
                    </div>

                    <div className="flex items-center gap-1">
                        <CartModal />
                        {user ? (
                            <CustomButtons.Default
                                disabled={false}
                                onClick={logout}
                                title={`Logout ${user.email}`}
                                text="Logout"
                                icon={<LogOut size={16} />}
                            />
                        ) : (
                            <CustomButtons.Default
                                disabled={false}
                                onClick={() => setLoginOpen(true)}
                                title="Login or create an account"
                                text="Login"
                                icon={<LogIn size={16} />}
                            />
                        )}
                    </div>

                    <div className="flex items-center gap-2 md:gap-4">
                        <CustomButtons.MobileMenu
                            disabled={false}
                            onClick={() => setMobileOpen(!mobileOpen)}
                            title="Toggle menu"
                            icon={<img src={`${mobileOpen ? '/images/menu-close.png' : '/images/menu.png'}`} className="w-8 h-8" />}
                        />
                    </div>
                </div>

                {/* Mobile menu */}
                <AnimatePresence>
                    {mobileOpen && (
                        <motion.div
                            key="mobile-nav-panel"
                            initial={{ opacity: 0, y: -8 }}
                            animate={{ opacity: 1, y: 0 }}
                            exit={{ opacity: 0, y: -8 }}
                            transition={{ duration: 0.25, ease: "easeInOut" }}
                            className="md:hidden absolute top-full left-0 w-full flex flex-col items-start gap-2 px-4 py-3 z-50 bg-bone shadow-xl"
                        >
                            {links.map(item => (
                                <CustomButtons.Default
                                    disabled={false}
                                    active={item.active}
                                    onClick={item.action}
                                    title={item.label}
                                    text={item.label}
                                />
                            ))}
                        </motion.div>
                    )}
                </AnimatePresence>

            </motion.header>
            <CustomUI.DarkSeperator />

            <CustomUI.PopupModalC title="Login" isVisible={loginOpen} setVisible={setLoginOpen}>
                <div className="flex flex-col gap-3">
                    <p className="text-sm text-umnyama/70">We'll email you a code to sign in. No account yet? One is created the first time you sign in.</p>
                    <LoginForm onSignedIn={() => setLoginOpen(false)} />
                </div>
            </CustomUI.PopupModalC>
        </div>
    );
};
export default HeaderTools;