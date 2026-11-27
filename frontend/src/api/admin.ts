import { makeRequest } from "./client.ts";

// every admin route needs the signed in admin's session token
export const adminRequest = async <T,>(
    method: "GET" | "POST" | "PUT" | "DELETE",
    path: string,
    token: string,
    data?: Record<string, unknown> | FormData
): Promise<{ success: boolean, message: string, data?: T }> => {
    const res = await makeRequest(method, `/admin${path}`, data, token);
    return {
        success: res.success,
        message: typeof res.message === "string" ? res.message : res.success ? "Done" : "Something went wrong",
        data: res.data as T
    };
};
