import { Route, Routes, Navigate } from 'react-router-dom';
import { Home, Shop, Privacy, Terms, Checkout, CheckoutSuccess, CheckoutCancelled, Admin, BetaTestRegister, SignIn } from "../views/index.ts";

const shopIsLive = import.meta.env.VITE_SHOP_IS_LIVE as string === "true";

export default function RouteProvider() {
    const AuthenticatedRoute: React.FC<{ state: boolean, element: React.ReactNode }> = ({ state, element }) => {
        if (state) {
            return element
        } else {
            return <Navigate to="/" replace />
        }
    }
    return (
        <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/shop" element={<AuthenticatedRoute state={shopIsLive} element={<Shop />} />} />
            <Route path="/checkout" element={<AuthenticatedRoute state={shopIsLive} element={<Checkout />} />} />
            <Route path="/checkout/success" element={<AuthenticatedRoute state={shopIsLive} element={<CheckoutSuccess />} />} />
            <Route path="/checkout/cancelled" element={<AuthenticatedRoute state={shopIsLive} element={<CheckoutCancelled />} />} />
            <Route path="/privacy" element={<Privacy />} />
            <Route path="/terms" element={<Terms />} />
            <Route path="/admin" element={<Admin />} />
            <Route path="/signin" element={<SignIn />} />
            <Route path="/beta-test-register" element={<BetaTestRegister />} />
            <Route path="/*" element={<Navigate to="/" replace />} />
        </Routes>
    );
};
