import { useState } from "react";
import { Navigate } from "react-router-dom";
import { CustomButtons, CustomUI } from "../components/index.ts";
import { stogPlugin } from "../components/plugins/HeadlinePlugin.tsx";
import { useUIContext } from "../context/UIContext.tsx";
import { makeRequest } from "../api/client.ts";
import { useAuthState } from "../store/zustStore.ts";
import { TESTER_TYPES, DAWS, OPERATING_SYSTEMS } from "../constants/profile.ts";

// filled in from the user's account, changes made here are saved back to it
const BetaTestRegister = () => {
    const { token, user, fetchMe } = useAuthState();
    const { isLoading, showLoading, dismissLoading, showError, showSuccess } = useUIContext();

    const [form, setForm] = useState({
        fullName: user?.name ?? "",
        testerType: user?.testerType ?? "",
        daw: user?.daw ?? "",
        operatingSystem: user?.operatingSystem ?? "",
        heardAbout: "",
        productToTest: "stog"
    });
    const canSubmit = form.fullName.trim() && form.testerType && form.daw && form.operatingSystem;

    if (!user) return <Navigate to="/signin" state={{ from: "/beta-test-register" }} replace />;

    const edit = (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>) => {
        const { id, value } = e.target;
        setForm(prev => ({ ...prev, [id]: value }));
    };

    const submitForm = async () => {
        try {
            showLoading("Submitting application");
            const formData = new FormData();

            formData.append("full_name", form.fullName.trim());
            formData.append("tester_type", form.testerType);
            formData.append("daw", form.daw);
            formData.append("operating_system", form.operatingSystem);
            formData.append("heard_about", form.heardAbout.trim());
            formData.append("product_to_test", form.productToTest);

            const res = await makeRequest("POST", "/user/beta-testing", formData, token);
            if (!res.success) return showError(res.message);
            showSuccess(res.message);
            fetchMe();

        } finally {
            dismissLoading();
        }
    };

    return (
        <section className="w-full flex justify-center py-12 md:py-20">
            <CustomUI.MainForm
                tag={`${stogPlugin.name} Beta`}
                title="Become a beta tester"
                subtitle={`Check your details below to apply for the ${stogPlugin.name} beta`}
            >
                <CustomUI.FormField label="Name" htmlFor="fullName">
                    <CustomUI.TextInput id="fullName" autoComplete="name" value={form.fullName} onChange={edit} placeholder="Full name" />
                </CustomUI.FormField>

                <CustomUI.FormField label="Email address" htmlFor="email">
                    <CustomUI.TextInput id="email" type="email" disabled={true} value={user.email} onChange={() => {}} />
                </CustomUI.FormField>

                <CustomUI.FormField label="What are you?" htmlFor="testerType">
                    <CustomUI.Select id="testerType" value={form.testerType} options={TESTER_TYPES} onChange={edit} />
                </CustomUI.FormField>

                <CustomUI.FormField label="Your DAW" htmlFor="daw">
                    <CustomUI.Select id="daw" value={form.daw} options={DAWS} onChange={edit} />
                </CustomUI.FormField>

                <CustomUI.FormField label="Operating system" htmlFor="operatingSystem">
                    <CustomUI.Select id="operatingSystem" value={form.operatingSystem} options={OPERATING_SYSTEMS} onChange={edit} />
                </CustomUI.FormField>

                <CustomUI.FormField label={`How did you hear about ${stogPlugin.name}? (optional)`} htmlFor="heardAbout">
                    <CustomUI.TextInput id="heardAbout" value={form.heardAbout} onChange={edit} placeholder="Instagram, a friend, YouTube..." />
                </CustomUI.FormField>

                <CustomUI.FormField label="Product to test" htmlFor="productToTest">
                    <CustomUI.TextInput id="productToTest" disabled={true} value={form.productToTest} onChange={edit} />
                </CustomUI.FormField>

                <CustomButtons.Primary
                    wide
                    disabled={isLoading || !canSubmit}
                    onClick={submitForm}
                    title="Submit application"
                    text="Submit my application"
                />
            </CustomUI.MainForm>
        </section>
    );
};
export default BetaTestRegister;
