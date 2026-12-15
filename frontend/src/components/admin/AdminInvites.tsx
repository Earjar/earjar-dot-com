import { useState } from "react";
import { CustomButtons } from "../index.ts";
import { Panel, Input, FileInput, Message } from "./AdminUI.tsx";
import { adminRequest } from "../../api/admin.ts";
import { useAuthState } from "../../store/zustStore.ts";
import { useUIContext } from "../../context/useUIContext.ts";

type InviteLink = { label: string, url: string };

const textareaClass = "border border-umnyama/20 rounded-md px-3 py-2 text-sm text-umnyama outline-none focus:ring-2 focus:ring-black bg-transparent";

const AdminInvites = () => {
    const { token } = useAuthState();
    const { showLoading, dismissLoading } = useUIContext();
    const [emails, setEmails] = useState<string>("");
    const [subject, setSubject] = useState<string>("");
    const [body, setBody] = useState<string>("");
    const [links, setLinks] = useState<InviteLink[]>([]);
    const [image, setImage] = useState<File | null>(null);
    // bumped after sending so the file input clears
    const [imageInputKey, setImageInputKey] = useState<number>(0);
    const [sending, setSending] = useState<boolean>(false);
    const [result, setResult] = useState<{ success: boolean, message: string } | null>(null);

    // one email per line, or separated by commas
    const emailList = emails.split(/[\s,]+/).map((email) => email.trim()).filter((email) => email.includes("@"));
    const filledLinks = links.filter((link) => link.label.trim() || link.url.trim());
    const linksValid = filledLinks.every((link) => link.label.trim() && /^https?:\/\/\S+$/.test(link.url.trim()));

    const updateLink = (index: number, key: keyof InviteLink) => (value: string) =>
        setLinks((current) => current.map((link, i) => i === index ? { ...link, [key]: value } : link));

    const send = async () => {
        if (!token) return;
        setSending(true);
        const form = new FormData();
        form.append("emails", JSON.stringify(emailList));
        form.append("subject", subject.trim());
        form.append("body", body);
        form.append("links", JSON.stringify(filledLinks.map((link) => ({ label: link.label.trim(), url: link.url.trim() }))));
        if (image) form.append("image", image);

        showLoading("Sending invites");
        const res = await adminRequest<{ sent: string[], failed: string[] }>("POST", "/invites", token, form);
        dismissLoading();
        setResult(res.success && res.data?.failed.length ? { success: false, message: `${res.message}: ${res.data.failed.join(", ")}` } : res);
        if (res.success) {
            setEmails("");
            setSubject("");
            setBody("");
            setLinks([]);
            setImage(null);
            setImageInputKey((key) => key + 1);
        }
        setSending(false);
    };

    return (
        <Panel title="Send invites">
            <p className="text-xs text-umnyama/60">Each person gets the image, your message and your links, nothing else is added.</p>
            <textarea
                value={emails}
                onChange={(e) => setEmails(e.target.value)}
                placeholder="Email addresses, one per line"
                rows={4}
                className={textareaClass}
            />
            <Input value={subject} onChange={setSubject} placeholder="Subject" />
            <textarea
                value={body}
                onChange={(e) => setBody(e.target.value)}
                placeholder="Message. Leave a blank line to start a new paragraph."
                rows={8}
                className={textareaClass}
            />

            <div className="flex flex-col gap-2">
                <h3 className="text-sm font-semibold text-umnyama">Additional links</h3>
                {links.map((link, index) => (
                    <div key={index} className="grid grid-cols-1 md:grid-cols-[1fr_2fr_auto] gap-2 items-center">
                        <Input value={link.label} onChange={updateLink(index, "label")} placeholder="Link text, e.g. Join Discord" />
                        <Input value={link.url} onChange={updateLink(index, "url")} placeholder="https://..." type="url" />
                        <CustomButtons.Secondary
                            onClick={() => setLinks((current) => current.filter((_, i) => i !== index))}
                            title="Remove link"
                            text="Remove"
                        />
                    </div>
                ))}
                <div>
                    <CustomButtons.Secondary onClick={() => setLinks((current) => [...current, { label: "", url: "" }])} title="Add a link" text="Add link" />
                </div>
            </div>

            <div className="flex flex-col gap-2">
                <h3 className="text-sm font-semibold text-umnyama">Image</h3>
                <p className="text-xs text-umnyama/60">Optional, shown at the top of the email. Up to 5MB.</p>
                <FileInput key={imageInputKey} onChange={setImage} accept="image/*" />
            </div>

            <div>
                <CustomButtons.Safe
                    disabled={emailList.length === 0 || !subject.trim() || !body.trim() || !linksValid || sending}
                    onClick={send}
                    title="Send invites"
                    text={sending ? "Sending..." : `Send ${emailList.length} invite(s)`}
                />
            </div>
            {!linksValid && <p className="text-xs text-red-700">Every link needs text and a full http(s):// URL.</p>}
            <Message result={result} />
        </Panel>
    );
};
export default AdminInvites;
