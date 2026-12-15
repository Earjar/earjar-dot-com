import { useState } from "react";
import { CustomButtons } from "../index.ts";
import { Panel, Input, Select, FileInput, Message, Table } from "./AdminUI.tsx";
import { adminRequest } from "../../api/admin.ts";
import { useAuthState, useShopState } from "../../store/zustStore.ts";
import { useUIContext } from "../../context/useUIContext.ts";
import { formatZAR } from "../../utils/priceUtils.ts";
import type { Plugin } from "../../types/shopTypes.ts";

const emptyItem = { id: "", name: "", tagline: "", description: "", price: "", type: "", voices: "", presets: "", synthesis: "", moonbaseUrl: "" };

const AdminShopItems = () => {
    const { token } = useAuthState();
    const { plugins, fetchShopItems } = useShopState();
    const [item, setItem] = useState(emptyItem);
    const [upload, setUpload] = useState<{ itemId: string, file: File | null }>({ itemId: "", file: null });
    const [result, setResult] = useState<{ success: boolean, message: string } | null>(null);
    // Moonbase links being edited in the table, keyed by item id
    const [links, setLinks] = useState<Record<string, string>>({});
    const { showLoading, dismissLoading } = useUIContext();

    const field = (key: keyof typeof emptyItem) => (value: string) => setItem((current) => ({ ...current, [key]: value }));

    const create = async () => {
        if (!token) return;
        const res = await adminRequest("POST", "/shop-items", token, {
            id: item.id.trim(),
            name: item.name.trim(),
            tagline: item.tagline.trim(),
            description: item.description.trim(),
            // entered in rands, stored in cents
            price: Math.round(parseFloat(item.price || "0") * 100),
            specs: [{ type: item.type, voices: item.voices, presets: item.presets, synthesis: item.synthesis }],
            available: false,
            moonbaseUrl: item.moonbaseUrl.trim() || null
        });
        setResult(res);
        if (res.success) {
            setItem(emptyItem);
            fetchShopItems();
        }
    };

    const toggleAvailable = async (plugin: Plugin) => {
        if (!token) return;
        setResult(await adminRequest("PUT", `/shop-items/${plugin.id}`, token, { available: !plugin.available }));
        fetchShopItems();
    };

    const saveLink = async (plugin: Plugin) => {
        if (!token) return;
        showLoading("Saving link");
        const res = await adminRequest("PUT", `/shop-items/${plugin.id}`, token, { moonbaseUrl: (links[plugin.id] ?? "").trim() });
        dismissLoading();
        setResult(res);
        if (res.success) {
            setLinks((current) => {
                const rest = { ...current };
                delete rest[plugin.id];
                return rest;
            });
            fetchShopItems();
        }
    };

    const uploadFile = async () => {
        if (!token || !upload.file) return;
        const form = new FormData();
        form.append("file", upload.file);
        setResult({ success: true, message: "Uploading..." });
        const res = await adminRequest("POST", `/shop-items/${upload.itemId}/upload`, token, form);
        setResult(res);
        if (res.success) fetchShopItems();
    };

    return (
        <Panel title="Shop items">
            <Table
                rows={plugins}
                rowKey={(plugin) => plugin.id}
                columns={[
                    { label: "Id", render: (plugin) => plugin.id },
                    { label: "Name", render: (plugin) => plugin.name },
                    { label: "Price", render: (plugin) => plugin.price === null ? "-" : formatZAR(plugin.price) },
                    {
                        label: "Moonbase link",
                        render: (plugin) => {
                            const link = links[plugin.id] ?? plugin.moonbaseUrl ?? "";
                            return (
                                <div className="flex items-center gap-2 min-w-72">
                                    <Input value={link} onChange={(value) => setLinks((current) => ({ ...current, [plugin.id]: value }))} placeholder="https://earjar.moonbase.sh/buy/..." />
                                    <CustomButtons.Safe disabled={!link.trim() || link === (plugin.moonbaseUrl ?? "")} onClick={() => saveLink(plugin)} title="Save Moonbase link" text="Save" />
                                </div>
                            );
                        }
                    },
                    {
                        label: "Available",
                        render: (plugin) => (
                            <CustomButtons.Secondary
                                onClick={() => toggleAvailable(plugin)}
                                title={plugin.available ? "Hide from the shop" : "Show in the shop"}
                                text={plugin.available ? "Yes, hide" : "No, show"}
                            />
                        )
                    }
                ]}
            />

            <div className="flex flex-col gap-2">
                <h3 className="text-sm font-semibold text-umnyama">Upload cover image</h3>
                <div className="flex flex-wrap items-center gap-2">
                    <Select
                        value={upload.itemId}
                        onChange={(itemId) => setUpload((current) => ({ ...current, itemId }))}
                        options={[{ value: "", label: "Select an item" }, ...plugins.map((plugin) => ({ value: plugin.id, label: plugin.name }))]}
                    />
                    <FileInput onChange={(file) => setUpload((current) => ({ ...current, file }))} accept="image/*" />
                    <CustomButtons.Safe disabled={!upload.itemId || !upload.file} onClick={uploadFile} title="Upload cover image" text="Upload" />
                </div>
            </div>

            <div className="flex flex-col gap-2">
                <h3 className="text-sm font-semibold text-umnyama">New shop item</h3>
                <p className="text-xs text-umnyama/60">New items start hidden, show them once they're ready.</p>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-2">
                    <Input value={item.id} onChange={field("id")} placeholder="Id, e.g. octave-synthesizer" />
                    <Input value={item.name} onChange={field("name")} placeholder="Name" />
                    <Input value={item.price} onChange={field("price")} placeholder="Price in rands" type="number" />
                    <div className="md:col-span-3"><Input value={item.moonbaseUrl} onChange={field("moonbaseUrl")} placeholder="Moonbase buy link, e.g. https://earjar.moonbase.sh/buy/..." /></div>
                    <Input value={item.tagline} onChange={field("tagline")} placeholder="Tagline" />
                    <div className="md:col-span-2"><Input value={item.description} onChange={field("description")} placeholder="Description" /></div>
                    <Input value={item.type} onChange={field("type")} placeholder="Type, e.g. Synthesizer" />
                    <Input value={item.voices} onChange={field("voices")} placeholder="Voices, e.g. 8 voices" />
                    <Input value={item.presets} onChange={field("presets")} placeholder="Presets, e.g. 50+" />
                    <Input value={item.synthesis} onChange={field("synthesis")} placeholder="Synthesis, e.g. Digital" />
                </div>
                <div><CustomButtons.Safe disabled={!item.id.trim() || !item.name.trim()} onClick={create} title="Create shop item" text="Create item" /></div>
            </div>

            <Message result={result} />
        </Panel>
    );
};
export default AdminShopItems;
