import { HeadlinePlugin } from "../components/index.ts";

export default function Home() {
    return (
        <main className="min-h-screen relative flex flex-col items-center justify-start gap-4 px-4">
            <section className="w-full min-h-[80vh] flex items-center">
                <HeadlinePlugin />
            </section>
        </main>
    );
};
