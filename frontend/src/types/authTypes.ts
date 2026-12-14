export type User = {
    id: number;
    email: string;
    name: string | null;
    isAdmin: boolean;
    testerType: string | null;
    daw: string | null;
    operatingSystem: string | null;
};

// asked for when creating an account
export type Profile = {
    name: string;
    testerType: string;
    daw: string;
};

export interface AuthProps
{
    // session token from POST /auth/verify, sent as a Bearer token
    token: string | null;
    user: User | null;
    // emails a 6 digit sign in code, pass a profile to create a new account instead of logging in
    requestCode: (email: string, profile?: Profile) => Promise<{ success: boolean, message: string }>;
    // signs in with the emailed code, creating the account if a profile was sent with requestCode
    verifyCode: (email: string, code: string) => Promise<{ success: boolean, message?: string }>;
    // checks the saved session is still valid, signs out if it isn't
    fetchMe: () => Promise<void>;
    logout: () => Promise<void>;
};
