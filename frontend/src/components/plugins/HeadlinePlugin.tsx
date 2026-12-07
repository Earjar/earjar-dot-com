import { motion } from "framer-motion";
import { useNavigate } from "react-router-dom";
import { ArrowRight } from "lucide-react";
import { CustomButtons, CustomUI } from "../index.ts";
import { useState } from "react";

const reveal = (delay = 0) => ({
    initial: { opacity: 0, y: 30 },
    animate: { opacity: 1, y: 0 },
    transition: { duration: 0.7, delay, ease: [0.16, 1, 0.3, 1] as const },
});

export type HeadlinePluginData = {
    name: string;
    tagline: string;
    description: string;
    // small pill above the title
    badge: string;
    formats: string;
    platforms: string;
    version: string;
    // a static screenshot of the plugin, served from /public
    image: string;
    imageAlt: string;
    caption: string;
    betaApplyUrl: string;
};
// edit this to change the plugin featured on the home page
export const HEADLINE_PLUGIN: HeadlinePluginData = {
    name: "STOG 1",
    tagline: "An octave synthesizer.",
    description:
        "STOG 1 stacks warm oscillators an octave apart for big, rounded leads, pads and sub basses. " +
        "It comes with a preset browser, a full envelope, a filter, reverb and delay, and a pitch modulation wheel. " +
        "Beta testing is starting now, and we're looking for producers and sound designers to put it through its paces and help shape the first release.",
    badge: "Featured plugin · Beta testing open",
    formats: "VST3 / AU",
    platforms: "Mac / Win",
    version: "Beta",
    image: "/images/stog.png",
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
    const navigate = useNavigate();
    const [formOpen, setFormOpen] = useState<boolean>(false);
    const [betaTestForm, setBetaTestForm] = useState<BETA_TEST_FORM>({
        fullName: "",
        email: "",
        testerType: "",
        productToTest: "stog"
    });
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
    
    return (
        <section id="synths" className="w-full scroll-mt-4 grid grid-cols-1 lg:grid-cols-2 items-center gap-12 lg:gap-16 py-12 md:py-20">
            <motion.div {...reveal()} className="flex flex-col items-start gap-7">
                <div className="flex flex-col items-start gap-3">
                    <span className="-rotate-2 rounded-md border-1 border-umnyama bg-ambers px-2 py-0.5 text-[11px] font-bold uppercase tracking-wider text-umnyama">
                        {HEADLINE_PLUGIN.formats} · {HEADLINE_PLUGIN.platforms}
                    </span>
                    <h1 className="text-5xl md:text-7xl font-bold tracking-tight text-umnyama">{HEADLINE_PLUGIN.name}</h1>
                    <p className="text-lg md:text-xl font-bold text-khala">{HEADLINE_PLUGIN.tagline}</p>
                </div>

                <p className="max-w-md text-base leading-relaxed text-umnyama/75">{HEADLINE_PLUGIN.description}</p>

                <div className="flex flex-col items-start gap-4">
                    <CustomButtons.Primary onClick={() => navigate("/shop")} title={`View ${HEADLINE_PLUGIN.name} in the shop`} text="View in shop" icon={<ArrowRight size={18} />} />
                    <CustomButtons.Secondary onClick={() => setFormOpen(true)} title={`Apply to beta test ${HEADLINE_PLUGIN.name}`} text="Apply for beta testing" />
                </div>
            </motion.div>

            <motion.figure {...reveal(0.15)} className="flex flex-col gap-3">
                <div className="rounded-md border-1 border-umnyama bg-ambers p-2 shadow-[4px_3px_0_0_var(--color-khala)]">
                    <img
                        src={HEADLINE_PLUGIN.image}
                        alt={HEADLINE_PLUGIN.imageAlt}
                        draggable={false}
                        className="block w-full h-auto rounded-sm border border-umnyama/20 select-none"
                    />
                </div>
            </motion.figure>

            <CustomUI.PopupModalC title="Become a beta tester" isVisible={formOpen} setVisible={setFormOpen}>
                <div className="">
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
                    <CustomUI.Dropdown
                        label="Choose tester type"
                        options={dropDownOptions}
                    />
                    <CustomUI.TextInput
                        id="productToTest"
                        value={betaTestForm.productToTest}
                        onChange={(e: React.ChangeEvent<HTMLInputElement>) => editForm(e)}
                        placeholder="Enter product to test"
                    />
                </div>
            </CustomUI.PopupModalC>
        </section>
    );
};
export default HeadlinePlugin;