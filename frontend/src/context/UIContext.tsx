import { createContext, useContext, useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2Icon, Loader } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";

type ConfirmOptions = {
    title?: string;
    message: string;
    confirmText?: string;
    cancelText?: string;
};
type ConfirmState = {
    isOpen: boolean;
    isRealTime: boolean;
    progressLength?: number;
    options: ConfirmOptions | null;
    resolve: ((value: boolean) => void) | null;
};
interface UIContextType {
    showSuccess: (message?: string) => void;
    showError: (message?: string) => void;
    showLoading: (message?: string, hidden?: boolean) => void;
    dismissLoading: () => void;
    isLoading: boolean;
    showConfirm: (options: ConfirmOptions) => Promise<boolean>;
    showRealTimeConfirm: (options: ConfirmOptions, durationMs: number) => Promise<boolean>;
    startTimer: () => void;
    stopTimer: () => void;
    resetTimer: () => void;
    elapsedTime: number;
    timerActive: boolean;
};

const UIContext = createContext<UIContextType | null>(null);

export const useUIContext = () => {
    const context = useContext(UIContext);
    if (!context) {
        throw new Error("useUI must be used within a UIProvider");
    }
    return context;
};

export const GlobalContextProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
    const [loaderMessage, setLoaderMessage] = useState<string>("");
    const [errorMessage, setErrorMessage] = useState<string>("");
    const [successMessage, setSuccessMessage] = useState<string>("");
    const [isLoading, setIsLoading] = useState<boolean>(false);
    const [isError, setIsError] = useState<boolean>(false);
    const [isSuccess, setIsSuccess] = useState<boolean>(false);
    const [confirmState, setConfirmState] = useState<ConfirmState>({
        isOpen: false,
        isRealTime: false,
        options: null,
        resolve: null,
    });
    const [timerActive, setTimerActive] = useState(false);
    const [elapsedTime, setElapsedTime] = useState(0);


    // timer
    const startTimer = () => {
        setTimerActive(true);
    };
    const stopTimer = () => {
        setTimerActive(false);
    };
    const resetTimer = () => {
        setTimerActive(false);
        setElapsedTime(0);
    };

    // popups
    const showLoading = (message: string = "Loading, please wait...", hidden: boolean = false) => {
        setIsLoading(true);
        if (hidden)
            return;
        setLoaderMessage(message);
    };
    const dismissLoading = () => {
        setIsLoading(false);
        setLoaderMessage("");
    };
    const showError = (message: string = "An error occured") => {
        setIsError(true);
        setErrorMessage(message);
    };
    const showSuccess = (message: string = "Success") => {
        setIsSuccess(true);
        setSuccessMessage(message);
    };
    const showConfirm = (options: ConfirmOptions): Promise<boolean> => {
        return new Promise((resolve) => {
            setConfirmState({
                isOpen: true,
                isRealTime: false,
                options,
                resolve,
            });
        });
    };
    const showRealTimeConfirm = (options: ConfirmOptions, durationMs: number = 10000): Promise<boolean> => {
        return new Promise((resolve) => {
            setConfirmState({
                isOpen: true,
                isRealTime: true,
                progressLength: durationMs,
                options,
                resolve,
            });
        });
    };
    const handleConfirmResponse = (response: boolean) => {
        if (confirmState.resolve) {
            confirmState.resolve(response);
        }
        setConfirmState({
            isOpen: false,
            isRealTime: false,
            options: null,
            resolve: null,
        });
    };


    useEffect(() => {
        if (!isError) return;
        const timer = setTimeout(() => {
            setIsError(false);
            setErrorMessage("");
        }, 3000);
        return () => clearTimeout(timer);
    }, [isError]);
    useEffect(() => {
        if (!isSuccess) return;
        const timer = setTimeout(() => {
            setIsSuccess(false);
            setSuccessMessage("");
        }, 3000);
        return () => clearTimeout(timer);
    }, [isSuccess]);
    useEffect(() => {
        let interval: ReturnType<typeof setInterval>;

        if (timerActive) {
            // Multiply elapsedTime by 1000 to convert back to ms for the reference point
            const startTime = Date.now() - (elapsedTime * 1000);

            interval = setInterval(() => {
                // Calculate total ms elapsed, then convert to seconds
                const deltaMs = Date.now() - startTime;
                setElapsedTime(deltaMs / 1000);
            }, 100); // Keep 100ms interval for smooth sub-second UI updates
        }

        return () => clearInterval(interval);
    }, [timerActive]);

    return (
        <UIContext.Provider value={{ showSuccess, showError, showLoading, dismissLoading, isLoading, showConfirm, showRealTimeConfirm, startTimer, stopTimer, resetTimer, elapsedTime, timerActive }}>
            {children}
            <LoadingBanner loaderMessage={loaderMessage} isLoading={isLoading} />
            <ErrorBanner errorMessage={errorMessage} isError={isError} />
            <SuccessBanner successMessage={successMessage} isSuccess={isSuccess} />
            <ConfirmBanner
                isOpen={confirmState.isOpen && !confirmState.isRealTime}
                options={confirmState.options}
                onResponse={handleConfirmResponse}
            />
            <RealTimeConfirmBanner
                isOpen={confirmState.isOpen && confirmState.isRealTime}
                options={confirmState.options}
                onResponse={handleConfirmResponse}
                progressLength={confirmState.progressLength || 5000}
            />
        </UIContext.Provider>
    );
};

// Modals:
const SuccessBanner: React.FC<{ successMessage: string; isSuccess: boolean }> = ({ successMessage, isSuccess }) => {
    return (
        <AnimatePresence>
            {isSuccess && successMessage && (
                <motion.div
                    initial={{ opacity: 0, y: -10 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: -10 }}
                    transition={{ duration: 0.2 }}
                    className="fixed top-4 left-1/2 -translate-x-1/2 z-50"
                >
                    <div className="flex items-center gap-2 px-6 py-2 bg-green-700 text-white rounded-xs shadow">
                        <CheckCircle2Icon size={16} className="text-green-700" fill="white"/>
                        <span className="text-sm font-medium">{successMessage}</span>
                    </div>
                </motion.div>
            )}
        </AnimatePresence>
    );
};
const ErrorBanner: React.FC<{ errorMessage: string; isError: boolean }> = ({ errorMessage, isError }) => {
    return (
        <AnimatePresence>
            {isError && errorMessage && (
                <motion.div
                    initial={{ opacity: 0, y: -10 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: -10 }}
                    transition={{ duration: 0.2 }}
                    className="fixed top-4 left-1/2 -translate-x-1/2 z-50"
                >
                    <div className="flex items-center gap-2 px-6 py-2 bg-red-700 text-white rounded-xs shadow">
                        <AlertTriangle size={16} className="text-red-700" fill="white"/>
                        <span className="text-sm font-medium">{errorMessage}</span>
                    </div>
                </motion.div>
            )}
        </AnimatePresence>
    );
};
const LoadingBanner: React.FC<{ loaderMessage: string; isLoading: boolean }> = ({ loaderMessage, isLoading }) => {
    return (
        <AnimatePresence>
            {isLoading && loaderMessage && (
                <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: 10 }}
                    transition={{ duration: 0.2 }}
                    className="fixed top-4 left-1/2 -translate-x-1/2 z-50"
                >
                    <div className="flex items-center gap-2 px-3 py-2 bg-white text-gray-800 rounded-xs shadow">
                        <span className="animate-spin duration-700"><Loader size={16} /></span>
                        <span className="text-sm">{loaderMessage}</span>
                    </div>
                </motion.div>
            )}
        </AnimatePresence>
    );
};

const ConfirmBanner: React.FC<{
    isOpen: boolean;
    options: ConfirmOptions | null;
    onResponse: (response: boolean) => void;
}> = ({ isOpen, options, onResponse }) => {
    return (
        <AnimatePresence>
            {isOpen && options && (
                <motion.div
                    initial={{ opacity: 0, y: -20 }}
                    animate={{ opacity: 1, y: 20 }}
                    exit={{ opacity: 0, y: -20 }}
                    transition={{ duration: 0.2 }}
                    className="fixed top-0 left-1/2 -translate-x-1/2 z-50 w-full max-w-sm px-4"
                >
                    <div className="flex flex-col gap-4 p-5 bg-white border-2 border-gray-200 rounded-sm shadow-xl">
                        <div className="flex flex-col gap-1">
                            {options.title && (
                                <span className="text-lg font-bold text-gray-900">
                                    {options.title}
                                </span>
                            )}
                            <span className="text-sm font-medium text-gray-700">{options.message}</span>
                        </div>

                        <div className="flex items-center justify-end gap-3">
                            <button
                                onClick={() => onResponse(false)}
                                className="px-4 py-2 bg-red-500 text-white text-sm rounded-lg border-1 border-umnyama shadow-[3px_3px_0_0_var(--color-umnyama)]"
                            >
                                {options.cancelText || "Cancel"}
                            </button>

                            <button
                                onClick={() => onResponse(true)}
                                className="px-4 py-2 bg-green-500 text-white text-sm rounded-lg border-1 border-umnyama shadow-[3px_3px_0_0_var(--color-umnyama)]"
                            >
                                {options.confirmText || "Confirm"}
                            </button>
                        </div>
                    </div>
                </motion.div>
            )}
        </AnimatePresence>
    );
};

const RealTimeConfirmBanner: React.FC<{
    isOpen: boolean;
    options: ConfirmOptions | null;
    onResponse: (response: boolean) => void;
    progressLength: number;
}> = ({ isOpen, options, onResponse, progressLength }) => {
    const [timeLeft, setTimeLeft] = useState(progressLength);

    useEffect(() => {
        if (!isOpen) return;
        setTimeLeft(progressLength);
        const start = Date.now();
        const interval = setInterval(() => {
            const elapsed = Date.now() - start;
            const remaining = Math.max(0, progressLength - elapsed);
            setTimeLeft(remaining);
            if (remaining <= 0) {
                clearInterval(interval);
                onResponse(false);
            }
        }, 50);
        return () => clearInterval(interval);
    }, [isOpen, progressLength]);

    const percentage = (timeLeft / progressLength) * 100;
    const isUrgent = percentage < 25;

    return (
        <AnimatePresence>
            {isOpen && options && (
                <motion.div
                    initial={{ opacity: 0, y: -20 }}
                    animate={{ opacity: 1, y: 20 }}
                    exit={{ opacity: 0, y: -20 }}
                    className="fixed top-0 left-1/2 -translate-x-1/2 z-50 w-full max-w-sm px-4"
                >
                    <div className={`relative flex flex-col gap-4 p-5 bg-white border-1 rounded-xs shadow-xl ${isUrgent ? "border-red-500" : "border-blue-100"}`}>
                        
                        {/* Progress bar */}
                        <div className="absolute top-0 left-0 w-full h-1.5 bg-gray-300">
                            <div
                                className={`h-full transition-all duration-75 ${isUrgent ? "bg-red-500" : "bg-green-500"}`}
                                style={{ width: `${percentage}%` }}
                            />
                        </div>

                        <div className="flex justify-between items-start mt-1">
                            <div className="flex flex-col gap-1">
                                {options.title && <span className="text-lg font-bold text-gray-900">{options.title}</span>}
                                <span className="text-sm font-medium text-gray-700">{options.message}</span>
                            </div>
                            <span className={`text-xs font-bold ${isUrgent ? "text-red-500" : "text-gray-500"}`}>
                                {(timeLeft / 1000).toFixed(1)}s
                            </span>
                        </div>

                        <div className="flex justify-end gap-3">
                            <button
                                onClick={() => onResponse(false)}
                                className="px-4 py-2 bg-red-500 text-white text-sm rounded-lg border-1 border-umnyama shadow-[3px_3px_0_0_var(--color-umnyama)]"
                            >
                                {options.cancelText || "Decline"}
                            </button>

                            <button
                                onClick={() => onResponse(true)}
                                className="px-4 py-2 bg-green-500 text-white text-sm rounded-lg border-1 border-umnyama shadow-[3px_3px_0_0_var(--color-umnyama)]"
                            >
                                {options.confirmText || "Confirm"}
                            </button>
                        </div>
                    </div>
                </motion.div>
            )}
        </AnimatePresence>
    );
};