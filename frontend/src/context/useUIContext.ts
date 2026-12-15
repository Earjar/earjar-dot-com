import { createContext, useContext } from "react";

// kept apart from UIContext.tsx so that file only exports components, which fast refresh needs
export type ConfirmOptions = {
    title?: string;
    message: string;
    confirmText?: string;
    cancelText?: string;
};
export interface UIContextType {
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

export const UIContext = createContext<UIContextType | null>(null);

export const useUIContext = () => {
    const context = useContext(UIContext);
    if (!context) {
        throw new Error("useUI must be used within a UIProvider");
    }
    return context;
};
