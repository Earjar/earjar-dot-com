import { useState } from "react";
import { CustomButtons } from "../index.ts";
import { Panel, Input, Select, Message } from "./AdminUI.tsx";
import { adminRequest } from "../../api/admin.ts";
import { useAuthState, useShopState } from "../../store/zustStore.ts";

const AdminInvites = () => {
    const { token } = useAuthState();
    const { plugins } = useShopState();
    const [emails, setEmails] = useState<string>("");
    const [shopItemId, setShopItemId] = useState<string>("");
    const [discountPercent, setDiscountPercent] = useState<string>("100");
    const [posterUrl, setPosterUrl] = useState<string>("");
    const [sending, setSending] = useState<boolean>(false);
    const [result, setResult] = useState<{ success: boolean, message: string } | null>(null);

    // one email per line, or separated by commas
    const emailList = emails.split(/[\s,]+/).map((email) => email.trim()).filter((email) => email.includes("@"));

    const send = async () => {
        if (!token) return;
        setSending(true);
        const res = await adminRequest<{ sent: string[], failed: string[] }>("POST", "/invites", token, {
            emails: emailList,
            shop_item_id: shopItemId || undefined,
            discount_percent: Number(discountPercent),
            poster_url: posterUrl.trim() || undefined
        });
        setResult(res.success && res.data?.failed.length ? { success: false, message: `${res.message}: ${res.data.failed.join(", ")}` } : res);
        if (res.success) setEmails("");
        setSending(false);
    };

    return (
        <Panel title="Send invites">
            <p className="text-xs text-umnyama/60">Each person gets the poster, their own single use promo code, a link to the shop and the Discord invite.</p>
            <textarea
                value={emails}
                onChange={(e) => setEmails(e.target.value)}
                placeholder="Email addresses, one per line"
                rows={4}
                className="border border-umnyama/20 rounded-md px-3 py-2 text-sm text-umnyama outline-none focus:ring-2 focus:ring-black bg-transparent"
            />
            <div className="grid grid-cols-1 md:grid-cols-3 gap-2">
                <Select
                    value={shopItemId}
                    onChange={setShopItemId}
                    options={[{ value: "", label: "All items" }, ...plugins.map((plugin) => ({ value: plugin.id, label: plugin.name }))]}
                />
                <Input value={discountPercent} onChange={setDiscountPercent} placeholder="Discount %" type="number" />
                <Input value={posterUrl} onChange={setPosterUrl} placeholder="Poster image URL" type="url" />
            </div>
            <div>
                <CustomButtons.Safe
                    disabled={emailList.length === 0 || sending}
                    onClick={send}
                    title="Send invites"
                    text={sending ? "Sending..." : `Send ${emailList.length} invite(s)`}
                />
            </div>
            <Message result={result} />
        </Panel>
    );
};
export default AdminInvites;
