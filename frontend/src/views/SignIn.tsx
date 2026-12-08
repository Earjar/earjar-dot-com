import { Navigate, useLocation } from "react-router-dom";
import { LoginForm } from "../components/index.ts";
import { useAuthState } from "../store/zustStore.ts";

// sends the user back to the page that asked them to sign in, once they have
const SignIn = () => {
    const { user } = useAuthState();
    const from = (useLocation().state as { from?: string } | null)?.from ?? "/";

    if (user) return <Navigate to={from} replace />;
    return (
        <section className="w-full flex justify-center py-12 md:py-20">
            <LoginForm />
        </section>
    );
};
export default SignIn;
