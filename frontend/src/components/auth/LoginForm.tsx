import { useState } from "react";
import { CustomUI, CustomButtons } from "../index.ts";
import { useAuthState } from "../../store/zustStore.ts";
import { useUIContext } from "../../context/UIContext.tsx";

interface LoginFormProps {
    onSignedIn?: () => void;
};
const LoginForm: React.FC<LoginFormProps> = ({ onSignedIn }) => {
    const { requestCode, verifyCode } = useAuthState();
    const [email, setEmail] = useState<string>("");
    const [code, setCode] = useState<string>("");
    const [codeSent, setCodeSent] = useState<boolean>(false);
    const { isLoading, showLoading, dismissLoading } = useUIContext();
    const [result, setResult] = useState<{ success: boolean, message: string } | null>(null);

    const sendCode = async () => {
        try {
            showLoading("Sending code");
            const res = await requestCode(email.trim());
            setResult(res);
            if (res.success) setCodeSent(true);
        } finally {
            dismissLoading();
        }
    };

    const signIn = async () => {
        let res;
        try {
            showLoading("Signing in");
            res = await verifyCode(email.trim(), code.trim());
        } finally {
            dismissLoading();
        }
        if (!res.success) {
            setResult({ success: false, message: res.message ?? "Could not sign in, please try again." });
            return;
        }
        onSignedIn?.();
    };

    return (
        <div className="flex flex-col gap-3 max-w-sm">
            {!codeSent ? (
                <>
                    <label htmlFor="login-email" className="text-sm text-umnyama/80">Email address</label>
                    <CustomUI.TextInput
                        id="login-email"
                        type="email"
                        autoComplete="email"
                        value={email}
                        onChange={(e) => setEmail(e.target.value)}
                        placeholder="you@example.com"
                    />
                    <div>
                        <CustomButtons.Safe
                            disabled={!email.includes("@") || isLoading}
                            onClick={sendCode}
                            title="Email me a sign in code"
                            text={isLoading ? "Sending..." : "Email me a code"}
                        />
                    </div>
                </>
            ) : (
                <>
                    <label htmlFor="login-code" className="text-sm text-umnyama/80">Enter the 6 digit code sent to <b>{email.trim()}</b></label>
                    <CustomUI.TextInput
                        id="login-code"
                        autoComplete="one-time-code"
                        value={code}
                        onChange={(e) => setCode(e.target.value.replace(/\D/g, "").slice(0, 6))}
                        placeholder="123456"
                    />
                    <div className="flex items-center gap-3">
                        <CustomButtons.Safe
                            disabled={code.length !== 6 || isLoading}
                            onClick={signIn}
                            title="Sign in"
                            text={isLoading ? "Signing in..." : "Sign in"}
                        />
                        <button
                            onClick={() => { setCodeSent(false); setCode(""); setResult(null); }}
                            className="text-xs text-umnyama/60 underline"
                        >
                            Use a different email
                        </button>
                    </div>
                </>
            )}
            {result && <p role="status" className={`text-xs ${result.success ? "text-lush" : "text-red-700"}`}>{result.message}</p>}
        </div>
    );
};
export default LoginForm;
