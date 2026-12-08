import { motion } from "framer-motion";
import { useNavigate } from "react-router-dom";
import { ArrowRight } from "lucide-react";
import { CustomButtons, CustomUI } from "../index.ts";
import { useUIContext } from "../../context/UIContext.tsx";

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
// the plugin featured at the top of the home page
const HeadlinePlugin = () => {
    const { isLoading } = useUIContext();

    const navigate = useNavigate();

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
                        disabled={isLoading}
                        onClick={() => navigate("/beta-test-register")}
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

        </section>
    );
};
export default HeadlinePlugin;