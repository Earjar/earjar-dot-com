export type User = {
    id: number;
    email: string;
    name: string | null;
    isAdmin: boolean;
};

export interface AuthProps
{
    // session token from POST /auth/verify, sent as a Bearer token
    token: string | null;
    user: User | null;
    // emails a 6 digit sign in code
    requestCode: (email: string) => Promise<{ success: boolean, message: string }>;
    // signs in with the emailed code, creating the account on first sign in
    verifyCode: (email: string, code: string) => Promise<{ success: boolean, message?: string }>;
    // checks the saved session is still valid, signs out if it isn't
    fetchMe: () => Promise<void>;
    logout: () => Promise<void>;
};
