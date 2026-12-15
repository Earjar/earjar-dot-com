import React from 'react';

interface ButtonProps {
    disabled?: boolean;
    active?: boolean;
    onClick: () => void;
    icon?: React.ReactNode;
    text?: string;
    title: string;
    // stretch to the width of the parent
    wide?: boolean;
};

// bold bordered buttons with an offset shadow, used on the home and shop pages
export const Primary: React.FC<ButtonProps> = ({ disabled, onClick, icon, text, title, wide }) => (
    <button
        disabled={disabled}
        onClick={onClick}
        className={`${wide ? "w-full" : ""} inline-flex items-center justify-center gap-2 px-4 py-2 rounded-lg border-1 border-umnyama bg-lush hover:bg-lush/90 text-chalk text-sm font-bold shadow-[4px_4px_0_0_var(--color-umnyama)] disabled:bg-lush/40 disabled:shadow-none`}
        title={title}
    >{text}{icon}</button>
);
export const Secondary: React.FC<ButtonProps> = ({ disabled, onClick, icon, text, title, wide }) => (
    <button
        disabled={disabled}
        onClick={onClick}
        className={`${wide ? "w-full" : ""} inline-flex items-center justify-center gap-2 px-4 py-2 rounded-lg border-1 border-umnyama bg-white hover:bg-bone text-umnyama text-xs font-bold shadow-[3px_3px_0_0_var(--color-umnyama)] disabled:opacity-40 disabled:shadow-none`}
        title={title}
    >{text}{icon}</button>
);

// buttons
export const Default: React.FC<ButtonProps> = ({ disabled, onClick, active, icon, text, title }) => (
    <button
        disabled={disabled}
        onClick={onClick}
        className={`flex items-center gap-1 px-3 py-1.5 disabled:bg-lush/30 text-umnyama text-xs font-semibold`}
        title={title}
    >
        {icon}{text}
        {active && (<div className="w-full h-1 bg-umnyama" />)}
    </button>
);
export const Safe: React.FC<ButtonProps> = ({ disabled, onClick, icon, text, title }) => (
    <button
        disabled={disabled}
        onClick={onClick}
        className={`flex items-center justify-center gap-1 px-3 py-1.5 bg-lush hover:bg-lush/90 rounded-lg border-1 border-umnyama shadow-[3px_3px_0_0_var(--color-umnyama)] disabled:shadow-none disabled:bg-lush/30 text-chalk text-xs font-semibold`}
        title={title}
    >{icon}{text}</button>
);
export const Warn: React.FC<ButtonProps> = ({ disabled, onClick, icon, text, title }) => (
    <button
        disabled={disabled}
        onClick={onClick}
        className={`flex items-center justify-center gap-1 px-3 py-1.5 bg-red-600 hover:bg-red/80 rounded-lg border-1 border-umnyama shadow-[3px_3px_0_0_var(--color-umnyama)] disabled:shadow-none disabled:bg-red/30 text-chalk text-xs font-semibold`}
        title={title}
    >{icon}{text}</button>
);
export const Checkout: React.FC<ButtonProps> = ({ disabled, onClick, icon, text, title }) => (
    <button
        disabled={disabled}
        onClick={onClick}
        className={`flex items-center gap-1 px-3 py-1.5 bg-hazy hover:bg-hazy/80 rounded-lg border-1 border-umnyama shadow-[3px_3px_0_0_var(--color-umnyama)] disabled:shadow-none disabled:bg-hazy/30 text-chalk text-xs font-semibold`}
        title={title}
    >{icon}{text}</button>
);
export const MobileMenu: React.FC<ButtonProps> = ({ disabled, onClick, icon, text, title }) => (
    <button
        disabled={disabled}
        onClick={onClick}
        className="md:hidden flex items-center p-2 -mr-2"
        title={title}
    >{icon}{text}</button>
);
export const Link: React.FC<ButtonProps> = ({ disabled, active, onClick, icon, text, title }) => (
    <button
        disabled={disabled}
        onClick={onClick}
        className={`font-bold ${active ? 'text-lush' : 'text-umnyama'}`}
        title={title}
    >
        {icon}{text}
        {active && (<div className="w-full h-1 bg-lush" />)}
    </button>
);