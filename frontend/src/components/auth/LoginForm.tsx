import { useState } from "react";
import { CustomUI, CustomButtons } from "../index.ts";
import { useAuthState } from "../../store/zustStore.ts";
import { useUIContext } from "../../context/useUIContext.ts";
import { TESTER_TYPES, DAWS } from "../../constants/profile.ts";

// log in or create an account with an emailed code, the only sign in form on the site
const LoginForm: React.FC<{ subtitle?: string }> = ({ subtitle }) => {
    const { requestCode, verifyCode } = useAuthState();
    const { isLoading, showLoading, dismissLoading } = useUIContext();
    const [register, setRegister] = useState<boolean>(false);
    const [codeSent, setCodeSent] = useState<boolean>(false);
    const [form, setForm] = useState({ email: "", code: "", name: "", testerType: "", daw: "" });
    const [result, setResult] = useState<{ success: boolean, message: string } | null>(null);

    const edit = (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>) => {
        const { id, value } = e.target;
        setForm(prev => ({ ...prev, [id]: value }));
    };
    const canSend = form.email.includes("@") && (!register || (form.name.trim() && form.testerType && form.daw));

    const sendCode = async () => {
        try {
            showLoading("Sending code");
            const res = await requestCode(form.email.trim(), register ? { name: form.name.trim(), testerType: form.testerType, daw: form.daw } : undefined);
            setResult(res);
            if (res.success) setCodeSent(true);
        } finally {
            dismissLoading();
        }
    };

    const signIn = async () => {
        let res;
        try {
            showLoading(register ? "Creating your account" : "Logging in");
            res = await verifyCode(form.email.trim(), form.code.trim());
        } finally {
            dismissLoading();
        }
        if (!res.success) setResult({ success: false, message: res.message ?? "Could not sign in, please try again." });
    };

    const reset = (toRegister: boolean) => {
        setRegister(toRegister);
        setCodeSent(false);
        setForm(prev => ({ ...prev, code: "" }));
        setResult(null);
    };

    return (
        <CustomUI.MainForm
            title={register ? "Create an account" : "Log in"}
            subtitle={subtitle ?? (register ? "Enter your details below to create your account" : "We'll email you a code to log in")}
        >
            {!codeSent ? (
                <>
                    {register && (
                        <CustomUI.FormField label="Name" htmlFor="name">
                            <CustomUI.TextInput id="name" autoComplete="name" value={form.name} onChange={edit} placeholder="Full name" />
                        </CustomUI.FormField>
                    )}
                    <CustomUI.FormField label="Email address" htmlFor="email">
                        <CustomUI.TextInput id="email" type="email" autoComplete="email" value={form.email} onChange={edit} placeholder="email@example.com" />
                    </CustomUI.FormField>
                    {register && (
                        <>
                            <CustomUI.FormField label="What are you?" htmlFor="testerType">
                                <CustomUI.Select id="testerType" value={form.testerType} options={TESTER_TYPES} onChange={edit} />
                            </CustomUI.FormField>
                            <CustomUI.FormField label="Your DAW" htmlFor="daw">
                                <CustomUI.Select id="daw" value={form.daw} options={DAWS} onChange={edit} />
                            </CustomUI.FormField>
                        </>
                    )}
                    <CustomButtons.Primary
                        wide
                        disabled={!canSend || isLoading}
                        onClick={sendCode}
                        title="Email me a code"
                        text={isLoading ? "Sending..." : "Email me a code"}
                    />
                </>
            ) : (
                <>
                    <CustomUI.FormField label={<>Enter the 6 digit code sent to <b>{form.email.trim()}</b></>} htmlFor="code">
                        <CustomUI.TextInput
                            id="code"
                            autoComplete="one-time-code"
                            value={form.code}
                            onChange={(e) => setForm(prev => ({ ...prev, code: e.target.value.replace(/\D/g, "").slice(0, 6) }))}
                            placeholder="123456"
                        />
                    </CustomUI.FormField>
                    <CustomButtons.Primary
                        wide
                        disabled={form.code.length !== 6 || isLoading}
                        onClick={signIn}
                        title={register ? "Create account" : "Log in"}
                        text={register ? "Create account" : "Log in"}
                    />
                    <button onClick={() => reset(register)} className="text-xs text-umnyama/60 underline">Use a different email</button>
                </>
            )}

            {result && <p role="status" className={`text-xs ${result.success ? "text-lush" : "text-red-700"}`}>{result.message}</p>}

            <p className="text-center text-xs text-umnyama/60">
                {register ? "Already have an account? " : "No account yet? "}
                <button onClick={() => reset(!register)} className="underline">{register ? "Log in" : "Create one"}</button>
            </p>
        </CustomUI.MainForm>
    );
};
export default LoginForm;
