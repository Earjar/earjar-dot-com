import "../../styling/main-background.css";
const ParentWrapper: React.FC<{ children: React.ReactNode }> = ({ children }) => (
    <div className="relative min-h-screen bg-bone bg-cover bg-center bg-fixed text-umnyama w-full py-6">
        <div className="relative z-10 max-w-7xl mx-auto px-2 sm:px-4 lg:px-2">
            {children}
        </div>
    </div>
);
export default ParentWrapper;
//bg-[url(/images/main-bg.png)]