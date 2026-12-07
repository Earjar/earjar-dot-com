import { HeaderTools, Footer, PluginsShopSection } from "../components/index.ts";

export default function Shop() {
    return (
        <main className="min-h-screen relative flex flex-col items-center justify-start gap-4 px-4">
            <HeaderTools />

            <section className="w-full min-h-screen">
                <PluginsShopSection />
            </section>

            <Footer />
        </main>
    );
};
