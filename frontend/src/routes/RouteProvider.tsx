import { Route, Routes, BrowserRouter as Router, Navigate } from 'react-router-dom';
import { Home, Shop, Privacy, Terms, Checkout, CheckoutSuccess, CheckoutCancelled, Admin } from "../views/index.ts";

export default function RouteProvider() {
    return (
        <Router>
            <Routes>
                <Route path="/" element={<Home />} />
                <Route path="/shop" element={<Shop />} />
                <Route path="/checkout" element={<Checkout />} />
                <Route path="/checkout/success" element={<CheckoutSuccess />} />
                <Route path="/checkout/cancelled" element={<CheckoutCancelled />} />
                <Route path="/privacy" element={<Privacy />} />
                <Route path="/terms" element={<Terms />} />
                <Route path="/admin" element={<Admin />} />
                <Route path="/*" element={<Navigate to="/" replace />} />
            </Routes>
        </Router>
    );
};
