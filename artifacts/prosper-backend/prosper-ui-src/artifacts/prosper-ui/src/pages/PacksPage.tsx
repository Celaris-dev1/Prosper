import { useState, useEffect, useRef } from "react";
import { prosperFetch } from "@/lib/prosper";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Switch } from "@/components/ui/switch";
import { Badge } from "@/components/ui/badge";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Package, Trash2, Upload } from "lucide-react";
import { toast } from "sonner";

type UserPack = { id: string; name: string; kind: string; engine: string; summary: string; tags: string[]; files: number; bytes: number; license: string[]; enabled?: boolean; start?: boolean };

const KIND_HELP: Record<string, string> = {
  template: "A whole small game or a game system. Prosper reads it when a part of your game does a similar job.",
  addon: "An optional extra for a game: a mode, a boss, a weather effect.",
  asset: "Models, sprites, sounds or fonts.",
  skill: "Notes and examples that tell Prosper how you like things done.",
};

const prettySize = (b: number) => (b > 1048576 ? `${(b / 1048576).toFixed(1)} MB` : `${Math.max(1, Math.round(b / 1024))} KB`);

export function PacksPage() {
  const [packs, setPacks] = useState<UserPack[]>([]);
  const [limits, setLimits] = useState<{ max_zip_mb?: number; max_files?: number }>({});
  const [useIn, setUseIn] = useState(true);
  const [startFrom, setStartFrom] = useState(true);
  const [file, setFile] = useState<File | null>(null);
  const [name, setName] = useState("");
  const [kind, setKind] = useState("template");
  const [engine, setEngine] = useState("any");
  const [summary, setSummary] = useState("");
  const [tags, setTags] = useState("");
  const [license, setLicense] = useState("");
  const [busy, setBusy] = useState(false);
  const input = useRef<HTMLInputElement>(null);

  const load = async () => {
    try {
      const res = await prosperFetch("/user-packs");
      setPacks(res?.packs || []);
      setLimits(res?.limits || {});
      setUseIn(res?.settings?.use_in_builds !== false);
      setStartFrom(res?.settings?.start_from_templates !== false);
    } catch (e) {}
  };
  useEffect(() => { load(); }, []);

  const upload = async () => {
    if (!file) { toast.error("Choose a .zip file first"); return; }
    if (!name.trim()) { toast.error("Give the pack a name"); return; }
    setBusy(true);
    try {
      const form = new FormData();
      form.append("file", file);
      form.append("name", name.trim());
      form.append("kind", kind);
      form.append("engine", engine);
      form.append("summary", summary.trim());
      form.append("tags", tags);
      form.append("license", license.trim());
      const res = await prosperFetch("/user-packs", { method: "POST", body: form });
      toast.success(`Added ${res?.id || name}`);
      (res?.warnings || []).forEach((w: string) => toast.message(w));
      setFile(null); setName(""); setSummary(""); setTags(""); setLicense("");
      if (input.current) input.current.value = "";
      load();
    } catch (e) {
      // prosperFetch already showed the reason
    } finally {
      setBusy(false);
    }
  };

  const saveSetting = async (body: Record<string, boolean>) => {
    try { await prosperFetch("/user-packs/settings", { method: "PUT", body: JSON.stringify(body), headers: { "Content-Type": "application/json" } }); } catch (e) {}
    load();
  };

  const patch = async (id: string, body: Record<string, boolean>) => {
    try { await prosperFetch(`/user-packs/${encodeURIComponent(id)}`, { method: "PATCH", body: JSON.stringify(body), headers: { "Content-Type": "application/json" } }); } catch (e) {}
    load();
  };

  const remove = async (id: string) => {
    try {
      await prosperFetch(`/user-packs/${encodeURIComponent(id)}`, { method: "DELETE" });
      toast.success("Removed");
      load();
    } catch (e) {}
  };

  return (
    <div className="flex h-full flex-col gap-6 overflow-y-auto pb-6 pr-2 lg:flex-row">
      <div className="flex w-full flex-col gap-4 lg:w-2/5">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2"><Upload className="h-4 w-4" /> Add your own</CardTitle>
            <p className="text-sm text-muted-foreground">
              Zip a template, add-on, assets or skill and add it here. When you build a game, Prosper looks through its own packs and yours
              for ones that do something similar and uses them as examples.
            </p>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="space-y-1">
              <Label htmlFor="pack-file">Zip file</Label>
              <Input id="pack-file" ref={input} type="file" accept=".zip,application/zip" onChange={(e) => setFile(e.target.files?.[0] || null)} />
              <p className="text-xs text-muted-foreground">
                Up to {limits.max_zip_mb ?? 50} MB and {limits.max_files ?? 3000} files. Code, data, images, sounds, fonts and 3D models are
                accepted. Scripts and programs are refused.
              </p>
            </div>
            <div className="space-y-1">
              <Label htmlFor="pack-name">Name</Label>
              <Input id="pack-name" value={name} onChange={(e) => setName(e.target.value)} placeholder="My card game engine" />
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div className="space-y-1">
                <Label>Type</Label>
                <Select value={kind} onValueChange={setKind}>
                  <SelectTrigger><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="template">Template</SelectItem>
                    <SelectItem value="addon">Add-on</SelectItem>
                    <SelectItem value="asset">Assets</SelectItem>
                    <SelectItem value="skill">Skill</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-1">
                <Label>Made for</Label>
                <Select value={engine} onValueChange={setEngine}>
                  <SelectTrigger><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="any">Any engine</SelectItem>
                    <SelectItem value="phaser">2D (Phaser)</SelectItem>
                    <SelectItem value="threejs">3D (three.js)</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </div>
            <p className="text-xs text-muted-foreground">{KIND_HELP[kind]}</p>
            <div className="space-y-1">
              <Label htmlFor="pack-summary">What it does</Label>
              <Input id="pack-summary" value={summary} onChange={(e) => setSummary(e.target.value)} placeholder="Deck, shuffle and hand dealing for card games" />
            </div>
            <div className="space-y-1">
              <Label htmlFor="pack-tags">Search words (comma separated)</Label>
              <Input id="pack-tags" value={tags} onChange={(e) => setTags(e.target.value)} placeholder="cards, deck, shuffle" />
              <p className="text-xs text-muted-foreground">The more specific the words, the better Prosper finds it.</p>
            </div>
            <div className="space-y-1">
              <Label htmlFor="pack-license">Licence of the files</Label>
              <Input id="pack-license" value={license} onChange={(e) => setLicense(e.target.value)} placeholder="CC0-1.0, MIT, or leave empty if they are yours" />
            </div>
            <Button className="w-full" onClick={upload} disabled={busy}>{busy ? "Adding..." : "Add pack"}</Button>
          </CardContent>
        </Card>
      </div>

      <div className="flex w-full flex-col gap-3 lg:w-3/5">
        <Card>
          <CardContent className="space-y-3 p-4">
            <div className="flex items-center justify-between gap-3">
              <div><div className="text-sm font-medium">Use my packs when building</div>
                <p className="text-xs text-muted-foreground">Prosper looks at them as examples while it builds. Off means it ignores all of them.</p></div>
              <Switch checked={useIn} onCheckedChange={(v) => saveSetting({ use_in_builds: v })} />
            </div>
            <div className="flex items-center justify-between gap-3">
              <div><div className="text-sm font-medium">Start from my templates</div>
                <p className="text-xs text-muted-foreground">When a game idea matches one of your templates, Prosper starts from it instead of from scratch. It is checked by a play test first and Prosper falls back to a normal build if it fails.</p></div>
              <Switch checked={startFrom} disabled={!useIn} onCheckedChange={(v) => saveSetting({ start_from_templates: v })} />
            </div>
          </CardContent>
        </Card>
        <div className="flex items-center gap-2 text-sm font-semibold"><Package className="h-4 w-4" /> Your packs ({packs.length})</div>
        {packs.length === 0 && (
          <Card><CardContent className="p-6 text-sm text-muted-foreground">Nothing added yet. Packs you add show up here and are used on your next build.</CardContent></Card>
        )}
        {packs.map((p) => (
          <Card key={p.id}>
            <CardContent className="flex items-start justify-between gap-3 p-4">
              <div className="min-w-0 space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-medium">{p.name}</span>
                  <Badge variant="secondary">{p.kind}</Badge>
                  <Badge variant="outline">{p.engine === "any" ? "any engine" : p.engine}</Badge>
                </div>
                {p.summary && <p className="text-sm text-muted-foreground">{p.summary}</p>}
                <p className="text-xs text-muted-foreground">
                  {p.files} files · {prettySize(p.bytes)} · {p.license?.length ? p.license.join(", ") : "no licence declared"}
                  {p.tags?.length ? ` · ${p.tags.join(", ")}` : ""}
                </p>
              </div>
              <div className="flex shrink-0 flex-col items-end gap-2 text-xs">
                <label className="flex items-center gap-2">Use <Switch checked={p.enabled !== false} onCheckedChange={(v) => patch(p.id, { enabled: v })} /></label>
                {p.kind === "template" && (
                  <label className="flex items-center gap-2">Start from <Switch checked={p.start !== false} onCheckedChange={(v) => patch(p.id, { start: v })} /></label>
                )}
              </div>
              <Button size="icon" variant="ghost" aria-label={`Remove ${p.name}`} onClick={() => remove(p.id)}><Trash2 className="h-4 w-4" /></Button>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
