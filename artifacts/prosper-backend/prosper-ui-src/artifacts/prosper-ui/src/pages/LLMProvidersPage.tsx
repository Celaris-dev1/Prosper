import { useState, useEffect } from "react";
import { prosperFetch } from "@/lib/prosper";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Card, CardContent } from "@/components/ui/card";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Badge } from "@/components/ui/badge";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Cpu, Plus, Trash2, RefreshCw, TestTube2, CheckCircle2, XCircle } from "lucide-react";
import { toast } from "sonner";

interface Provider { name: string; display_name?: string; description?: string; api_key_set?: boolean; preferred_model?: string; enabled?: boolean; models?: string[]; }

export function LLMProvidersPage() {
  const [providers, setProviders] = useState<Provider[]>([]);
  const [showAdd, setShowAdd] = useState(false);
  const [testing, setTesting] = useState<string | null>(null);
  const [testResult, setTestResult] = useState<Record<string, boolean>>({});

  const load = async () => { try { const d = await prosperFetch("/llm/providers", { method: "GET" }); setProviders(d.providers || d || []); } catch {} };
  useEffect(() => { load(); }, []);

  const deleteProvider = async (name: string) => {
    if (!confirm(`Delete provider "${name}"?`)) return;
    try { await prosperFetch(`/llm/providers/${encodeURIComponent(name)}`, { method: "DELETE" }); toast.success("Provider removed"); load(); } catch {}
  };

  const testProvider = async (name: string) => {
    setTesting(name);
    try {
      const r = await prosperFetch(`/llm/providers/${encodeURIComponent(name)}/test`, { method: "POST", body: JSON.stringify({ prompt: "Reply with OK" }) });
      const ok = !r.error && (r.ok !== false);
      setTestResult(prev => ({ ...prev, [name]: ok }));
      toast[ok ? "success" : "error"](ok ? `${name} — OK` : `${name} — failed`);
    } catch { setTestResult(prev => ({ ...prev, [name]: false })); }
    setTesting(null);
  };

  return (
    <div className="flex flex-col h-full gap-4">
      <div className="flex items-center gap-2">
        <Cpu className="h-5 w-5 text-primary" />
        <h2 className="font-semibold">LLM Providers</h2>
        <span className="text-sm text-muted-foreground ml-1">— Configure and manage AI model providers</span>
        <div className="ml-auto flex gap-2">
          <Button variant="outline" size="sm" onClick={load} className="gap-1.5"><RefreshCw className="h-3.5 w-3.5" />Refresh</Button>
          <Button size="sm" onClick={() => setShowAdd(true)} className="gap-1.5"><Plus className="h-4 w-4" />Add Provider</Button>
        </div>
      </div>

      <ScrollArea className="flex-1">
        <div className="grid grid-cols-2 gap-4">
          {providers.map(p => (
            <Card key={p.name} className="relative">
              <CardContent className="p-4">
                <div className="flex items-start justify-between gap-2 mb-2">
                  <div>
                    <div className="font-semibold text-sm">{p.display_name || p.name}</div>
                    <div className="text-xs text-muted-foreground mt-0.5">{p.name}</div>
                  </div>
                  <div className="flex items-center gap-1">
                    {testResult[p.name] === true && <CheckCircle2 className="h-4 w-4 text-green-500" />}
                    {testResult[p.name] === false && <XCircle className="h-4 w-4 text-destructive" />}
                    <Badge variant={p.enabled !== false ? "default" : "secondary"}>{p.enabled !== false ? "active" : "disabled"}</Badge>
                  </div>
                </div>
                {p.description && <p className="text-xs text-muted-foreground mb-3 line-clamp-2">{p.description}</p>}
                <div className="flex flex-wrap gap-1 mb-3">
                  {p.api_key_set && <Badge variant="outline" className="text-[9px] px-1.5 text-green-500 border-green-500/30">API key set</Badge>}
                  {p.preferred_model && <Badge variant="outline" className="text-[9px] px-1.5">{p.preferred_model}</Badge>}
                </div>
                {p.models && p.models.length > 0 && (
                  <div className="flex flex-wrap gap-1 mb-3">
                    {p.models.slice(0, 4).map(m => <span key={m} className="text-[10px] bg-muted px-1.5 py-0.5 rounded font-mono">{m}</span>)}
                    {p.models.length > 4 && <span className="text-[10px] text-muted-foreground">+{p.models.length - 4} more</span>}
                  </div>
                )}
                <div className="flex gap-2">
                  <Button variant="outline" size="sm" className="gap-1.5 flex-1" onClick={() => testProvider(p.name)} disabled={testing === p.name}>
                    <TestTube2 className="h-3.5 w-3.5" />{testing === p.name ? "Testing…" : "Test"}
                  </Button>
                  <Button variant="ghost" size="icon" className="h-8 w-8 text-destructive hover:text-destructive" onClick={() => deleteProvider(p.name)}>
                    <Trash2 className="h-3.5 w-3.5" />
                  </Button>
                </div>
              </CardContent>
            </Card>
          ))}
          {providers.length === 0 && <div className="col-span-2 text-center text-muted-foreground py-16 border border-dashed rounded-xl text-sm">No providers configured. Add one to get started.</div>}
        </div>
      </ScrollArea>

      <AddProviderDialog open={showAdd} onClose={() => setShowAdd(false)} onAdded={load} />
    </div>
  );
}

function AddProviderDialog({ open, onClose, onAdded }: { open: boolean; onClose: () => void; onAdded: () => void }) {
  const [provider, setProvider] = useState("openai"); const [apiKey, setApiKey] = useState(""); const [baseUrl, setBaseUrl] = useState(""); const [model, setModel] = useState(""); const [loading, setLoading] = useState(false);
  const handle = async () => {
    if (!provider) { toast.error("Provider name required"); return; }
    setLoading(true);
    try {
      await prosperFetch("/llm/providers", { method: "POST", body: JSON.stringify({ provider, api_key: apiKey, base_url: baseUrl || undefined, preferred_model: model || undefined }) });
      toast.success("Provider added");
      onAdded(); onClose(); setApiKey(""); setBaseUrl(""); setModel("");
    } catch {}
    setLoading(false);
  };
  return (
    <Dialog open={open} onOpenChange={onClose}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader><DialogTitle>Add LLM Provider</DialogTitle></DialogHeader>
        <div className="flex flex-col gap-4 pt-2">
          <div className="space-y-2"><Label>Provider</Label><Input value={provider} onChange={e => setProvider(e.target.value)} placeholder="openai, anthropic, groq, openrouter, custom…" /></div>
          <div className="space-y-2"><Label>API Key <span className="text-muted-foreground">(leave empty for Puter / free tier)</span></Label><Input type="password" value={apiKey} onChange={e => setApiKey(e.target.value)} placeholder="sk-…" /></div>
          <div className="space-y-2"><Label>Base URL <span className="text-muted-foreground">(required for custom providers)</span></Label><Input value={baseUrl} onChange={e => setBaseUrl(e.target.value)} placeholder="https://api.openai.com/v1" /></div>
          <div className="space-y-2"><Label>Preferred Model</Label><Input value={model} onChange={e => setModel(e.target.value)} placeholder="gpt-4o, claude-3-5-sonnet-20241022…" /></div>
          <Button onClick={handle} disabled={loading}>{loading ? "Adding…" : "Add Provider"}</Button>
        </div>
      </DialogContent>
    </Dialog>
  );
}
