import { motion } from "framer-motion";
import { useNavigate } from "react-router-dom";
import { ArrowRight } from "lucide-react";
import { CustomButtons, CustomUI } from "../index.ts";
import { useState } from "react";
import { useUIContext } from "../../context/UIContext.tsx";
import { makeRequest } from "../../api/client.ts";
import { useAuthState } from "../../store/zustStore.ts";

const shopIsLive = import.meta.env.VITE_SHOP_IS_LIVE as string === "true";

const reveal = (delay = 0) => ({
    initial: { opacity: 0, y: 30 },
    animate: { opacity: 1, y: 0 },
    transition: { duration: 0.7, delay, ease: [0.16, 1, 0.3, 1] as const },
});

export const stogPlugin = {
    name: "STOG 1",
    tagline: "An octave stacking synth.",
    description:
        "STOG 1 stacks warm oscillators an octave apart for big, rounded leads, pads and sub basses. " +
        "It comes with a preset browser, a full envelope, a filter, reverb and delay, and a pitch modulation wheel. " +
        "Beta testing is starting now, and we're looking for producers and sound designers to put it through its paces and help shape the first release.",
    badge: "Featured plugin · Beta testing open",
    formats: "VST3 / AU",
    platforms: "Mac / Win",
    version: "Beta",
    image: "/images/stog.webp",
    video: "/video/stog-preview.mp4",
    imageAlt: "The STOG 1 synthesizer interface",
    caption: "STOG 1 interface",
    betaApplyUrl: ``,
};
type BETA_TEST_FORM = {
    fullName: string;
    email: string;
    testerType: string;
    productToTest: string;
};

// the plugin featured at the top of the home page
const HeadlinePlugin = () => {
    const { token, user } = useAuthState();
    const { isLoading, showLoading, dismissLoading, showError, showSuccess } = useUIContext();

    const navigate = useNavigate();

    const [formOpen, setFormOpen] = useState<boolean>(false);
    const [betaTestForm, setBetaTestForm] = useState<BETA_TEST_FORM>({
        fullName: "",
        email: "",
        testerType: "",
        productToTest: "stog"
    });
    const canSubmit = betaTestForm.fullName && betaTestForm.email && betaTestForm.testerType;

    const dropDownOptions = [
        { id: 1, label: "Producer", action: () => setBetaTestForm(prev => ({ ...prev, testerType: "Producer" })) },
        { id: 2, label: "Engineer", action: () => setBetaTestForm(prev => ({ ...prev, testerType: "Engineer" })) },
        { id: 3, label: "Sound Designer", action: () => setBetaTestForm(prev => ({ ...prev, testerType: "Sound Designer" })) },
        { id: 4, label: "Hobbyist", action: () => setBetaTestForm(prev => ({ ...prev, testerType: "Hobbyist" })) }
    ];

    const editForm = (e: React.ChangeEvent<HTMLInputElement>) => {
        const id = e.target.id;
        const value = e.target.value;

        setBetaTestForm(prev => ({
            ...prev,
            [id]: value
        }));
    };

    const submitForm = async () => {
        if (!betaTestForm.fullName) return showError("Please enter fullname!");
        if (!betaTestForm.email) return showError("Please enter email!");
        if (!betaTestForm.testerType) return showError("Please choose what tester type you are!");

        try {
            showLoading("Submitting application");
            const formData = new FormData();

            formData.append("full_name", betaTestForm.fullName);
            formData.append("email", betaTestForm.email);
            formData.append("tester_type", betaTestForm.testerType);
            formData.append("product_to_test", betaTestForm.productToTest);

            const res = await makeRequest("POST", "/user/beta-testing", formData);
            if (!res.success) return showError(res.message);
            showSuccess(res.message);

        } finally {
            dismissLoading();
        }
    };

    return (
        <section id="synths" className="w-full scroll-mt-4 grid grid-cols-1 lg:grid-cols-2 items-center gap-12 lg:gap-16 py-12 md:py-20">
            <motion.div {...reveal()} className="flex flex-col items-start gap-7">
                <div className="flex flex-col items-start gap-3">
                    <CustomUI.NotificationTag text={`${stogPlugin.formats} · ${stogPlugin.platforms}`} />
                    <h1 className="text-5xl md:text-7xl font-bold tracking-tight text-umnyama">{stogPlugin.name}</h1>
                    <p className="text-lg md:text-xl font-bold text-khala">{stogPlugin.tagline}</p>
                </div>

                <p className="max-w-md text-base leading-relaxed text-umnyama/75">{stogPlugin.description}</p>

                <div className="flex flex-col items-start gap-4">
                    <CustomButtons.Primary
                        disabled={isLoading || !shopIsLive}
                        onClick={() => navigate("/shop")}
                        title={`View ${stogPlugin.name} in the shop`}
                        text="View in shop"
                        icon={<ArrowRight size={18} />}
                    />
                    <CustomButtons.Secondary
                        disabled={isLoading || !token || !user}
                        onClick={() => setFormOpen(true)}
                        title={`Apply to beta test ${stogPlugin.name}`}
                        text="Apply for beta testing"
                    />
                </div>
            </motion.div>

            {/* Preview */}
            <motion.figure {...reveal(0.15)} className="flex flex-col gap-3">
                <div className="rounded-md border-1 border-umnyama bg-ambers p-2 shadow-[4px_3px_0_0_var(--color-khala)]">
                    <img
                        src={stogPlugin.image}
                        alt={stogPlugin.imageAlt}
                        draggable={false}
                        className="block w-full h-auto rounded-sm border border-umnyama/20 select-none"
                    />
                    {/* <video className="w-full" controls>
                        <source src={stogPlugin.video} type="video/mp4"></source>
                    </video> */}
                </div>
            </motion.figure>

            {/* application form */}
            <CustomUI.PopupModalC title="Become a beta tester" isVisible={formOpen} setVisible={setFormOpen}>
                <div className="grid grid-cols items-start gap-2">
                    <CustomUI.TextInput
                        id="fullName"
                        value={betaTestForm.fullName}
                        onChange={(e: React.ChangeEvent<HTMLInputElement>) => editForm(e)}
                        placeholder="Enter full name"
                    />
                    <CustomUI.TextInput
                        id="email"
                        value={betaTestForm.email}
                        onChange={(e: React.ChangeEvent<HTMLInputElement>) => editForm(e)}
                        placeholder="Enter email"
                    />
                    <span className="flex items-center justify-between gap-1 border rounded-xs px-3 py-2 text-sm text-umnyama outline-none focus:ring-2 focus:ring-black">
                        <span className="text-sm text-umnyama/60">Tester type</span>
                        <CustomUI.Dropdown
                            label={betaTestForm.testerType !== "" ? betaTestForm.testerType : "Please Choose"}
                            options={dropDownOptions}
                        />
                    </span>
                    <CustomUI.TextInput
                        disabled={true}
                        id="productToTest"
                        value={betaTestForm.productToTest}
                        onChange={(e: React.ChangeEvent<HTMLInputElement>) => editForm(e)}
                        placeholder="Enter product to test"
                    />
                </div>
                <div className="mt-4 flex items-center justify-end">
                    <CustomButtons.Primary
                        disabled={isLoading || !token || !user || !canSubmit}
                        onClick={submitForm}
                        title="Submit application"
                        text="Submit my application"
                    />
                </div>
            </CustomUI.PopupModalC>
        </section>
    );
};
export default HeadlinePlugin;