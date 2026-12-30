import { useEffect } from "react";
import { motion } from "framer-motion";
import { CustomUI, CustomButtons } from "../index.ts";
import { useShopState } from "../../store/zustStore.ts";
import { type Plugin, toShopItem } from "../../types/shopTypes.ts";
import { formatZAR } from "../../utils/priceUtils.ts";

const reveal = {
    initial: { opacity: 0, y: 30 },
    whileInView: { opacity: 1, y: 0 },
    viewport: { once: true, amount: 0.2 },
    transition: { duration: 0.7, ease: [0.16, 1, 0.3, 1] as const },
};

// for the shop page
const PluginsShopSection = () => {
    const { shopItems, addShopItem, removeShopItem, plugins, pluginsLoading, pluginsError, fetchShopItems } = useShopState();

    useEffect(() => {
        fetchShopItems();
    }, [fetchShopItems]);

    const isAddedToCart = (id: string) => shopItems.some((item) => item.id === id);

    return (
        <section id="synths" className="w-full scroll-mt-4 flex flex-col gap-10 py-8 md:py-12">
            <header className="flex flex-col items-start gap-3 max-w-2xl">
                <span className="rounded-md border-1 border-umnyama bg-ambers px-2 py-0.5 text-[11px] font-bold uppercase tracking-wider text-umnyama">
                    Shop
                </span>
                <p className="text-sm leading-relaxed text-umnyama/70">Our full range of audio plugins, music software and more...</p>
            </header>

            {pluginsLoading && plugins.length === 0 && <p className="text-sm text-umnyama/70">Loading plugins...</p>}
            {pluginsError && <p className="text-sm text-red-700">{pluginsError}</p>}

            <motion.div {...reveal} className="grid grid-cols-1 md:grid-cols-2 gap-8 items-stretch">
                {plugins.map((plugin) => {
                    const inCart = isAddedToCart(plugin.id);
                    return (
                        <PluginShopCard
                            key={plugin.id}
                            plugin={plugin}
                            inCart={inCart}
                            toggleCart={() => inCart ? removeShopItem(toShopItem(plugin)) : addShopItem(toShopItem(plugin))}
                        />
                    );
                })}
            </motion.div>
        </section>
    );
};
export default PluginsShopSection;

interface PluginShopCardProps { plugin: Plugin, inCart: boolean, toggleCart: () => void };
export const PluginShopCard: React.FC<PluginShopCardProps> = ({ plugin, inCart, toggleCart }) => (
    <article className="flex items-start justify-center gap-2 rounded-sm border-1 border-umnyama bg-white">
        <div className="h-full w-fit border-b-2 border-umnyama bg-bone">
            {plugin.id === "stog-1" && (
                <video className="h-full w-full object-cover" controls>
                    <source src={plugin.video || "/video/stog-preview.mp4"} type="video/mp4"></source>
                </video>
            )}
            {plugin.id !== "stog-1" && (
                <img src={plugin.cover ?? "/images/placeholder.png"} alt={`${plugin.name} interface`} className="h-full w-full" />
            )}
        </div>

        <div className="flex flex-col gap-2 p-3">
            <div className="flex items-start justify-between gap-3">
                <div className="flex flex-col gap-1">
                    <h2 className="text-xl font-bold text-umnyama">{plugin.name}</h2>
                    <p className="text-xs font-bold text-khala">{plugin.tagline}</p>
                </div>
                <span className="shrink-0 rounded-md border-1 border-umnyama bg-ambers px-2 py-0.5 text-xs font-bold text-umnyama">
                    {plugin.price === null ? "Coming soon" : formatZAR(plugin.price)}
                </span>
            </div>

            <p className="text-sm leading-relaxed text-umnyama/70">{plugin.description}</p>

            {plugin.specs.map((spec) => (
                <dl key={spec.type} className="grid grid-cols-2 gap-x-4 gap-y-3 border-t border-umnyama/15 pt-4">
                    <CustomUI.Tags label="Type" value={spec.type} />
                    <CustomUI.Tags label="Presets" value={spec.presets} />
                    <CustomUI.Tags label="Voices" value={spec.voices} />
                    <CustomUI.Tags label="Synthesis" value={spec.synthesis} />
                </dl>
            ))}

            {/* unpriced plugins aren't for sale yet, so they can't go in the cart */}
            <div className="mt-auto pt-2">
                {plugin.price === null ? (
                    <CustomButtons.Primary wide disabled onClick={() => { }} title="This plugin isn't for sale yet" text="Coming soon" />
                ) : inCart ? (
                    <CustomButtons.Secondary wide onClick={toggleCart} title={`Remove ${plugin.name} from cart`} text="Remove from cart" />
                ) : (
                    <CustomButtons.Primary wide onClick={toggleCart} title={`Add ${plugin.name} to cart`} text="Add to cart" />
                )}
            </div>
        </div>
    </article>
);
