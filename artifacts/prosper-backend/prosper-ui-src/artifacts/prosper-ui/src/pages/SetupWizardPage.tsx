import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { CheckCircle2, Loader2, ChevronRight, Zap, Brain, Key, SkipForward } from "lucide-react";
import { toast } from "sonner";
import { prosperFetch } from "@/lib/prosper";

const LLM_OPTIONS = [
  { id:"custom",     label:"Your own provider", desc:"Any OpenAI- or Anthropic-compatible service: your URL, key and model", free:false },
  { id:"puter",      label:"Puter (Free)",     desc:"Zero cost · No key · Powered by puter.js",     free:true  },
  { id:"google",     label:"Google Gemini",    desc:"Free tier · 1,500 req/day · Multimodal",        free:true  },
  { id:"groq",       label:"Groq",             desc:"Free tier · 14,400 req/day · Very fast",        free:true  },
  { id:"openrouter", label:"OpenRouter",       desc:"300+ models · Pay-as-you-go",                   free:false },
  { id:"openai",     label:"OpenAI",           desc:"GPT-4o · Pay-as-you-go",                        free:false },
  { id:"tokenmix",   label:"TokenMix",         desc:"Last-resort fallback · Pay-as-you-go",          free:false },
];
// NOTE: DeepSeek removed from this list — it isn't a real standalone
// provider in core/cost_router.py's fallback chain ("deepseek-v4" there is
// a model alias routed through the Puter sidecar, not a separate API).
// This list now matches the corrected chain in core/setup_config.py.

const KEY_LABELS: Record<string,string> = {
  google:"GOOGLE_API_KEY", groq:"GROQ_API_KEY",
  openrouter:"OPENROUTER_API_KEY", openai:"OPENAI_API_KEY", tokenmix:"TOKENMIX_API_KEY",
};

const KEY_LINKS: Record<string,string> = {
  google:"https://aistudio.google.com/app/apikey", groq:"https://console.groq.com/keys",
  openrouter:"https://openrouter.ai/keys", openai:"https://platform.openai.com/api-keys",
  tokenmix:"https://tokenmix.ai/",
};

export function SetupWizardPage({ onComplete }: { onComplete: () => void }) {
  const [step, setStep] = useState(0);
  const [pin, setPin] = useState("");
  const [pinError, setPinError] = useState("");
  const [validating, setValidating] = useState(false);
  const [selectedLLM, setSelectedLLM] = useState("custom");
  const [custName, setCustName] = useState("");
  const [custUrl, setCustUrl] = useState("");
  const [custModel, setCustModel] = useState("");
  const [custProtocol, setCustProtocol] = useState("openai");
  const [custError, setCustError] = useState("");
  const [apiKey, setApiKey] = useState("");
  const [saving, setSaving] = useState(false);

  const validatePin = async () => {
    const cleaned = pin.trim().toUpperCase();
    if (!cleaned.match(/^[A-Z0-9]+(-[A-Z0-9]+)*$/) || cleaned.length < 6) {
      setPinError("Enter the PIN or code exactly as you received it (letters, numbers and dashes)"); return;
    }
    setValidating(true); setPinError("");
    try {
      const base = (window as any).PROSPER_API_BASE || "";
      const res = await fetch(`${base}/activate`, {
        method:"POST", headers:{"Content-Type":"application/json"},
        body: JSON.stringify({ pin: cleaned }),
      });
      if (!res.ok) { const e = await res.json().catch(()=>({})); throw new Error(e.detail||"Invalid PIN"); }
      toast.success("PIN activated!");
      setTimeout(()=>setStep(1), 600);
    } catch(e:any) { setPinError(e.message||"Could not validate PIN"); }
    setValidating(false);
  };

  const saveLLM = async () => {
    setSaving(true);
    if (selectedLLM === "custom") {
      setCustError("");
      if (!custName.trim() || !custUrl.trim() || !apiKey.trim() || !custModel.trim()) {
        setCustError("Fill in the name, base URL, API key and model."); setSaving(false); return;
      }
      try {
        // The server makes a real test call first and saves the provider only if it answers.
        await prosperFetch("/api/providers/custom", { method: "POST", body: JSON.stringify({
          name: custName.trim(), base_url: custUrl.trim(), api_key: apiKey.trim(), model: custModel.trim(), protocol: custProtocol }) });
        toast.success("Provider added");
      } catch (e: any) { setCustError(String(e?.message || "Could not reach that provider.")); setSaving(false); return; }
      setStep(2); setSaving(false); return;
    }
    try {
      const base = (window as any).PROSPER_API_BASE || "";
      const body: Record<string,string> = { llm_provider: selectedLLM };
      if (apiKey) body.api_key = apiKey;
      await fetch(`${base}/user/settings`, {
        method:"POST", headers:{"Content-Type":"application/json"},
        body: JSON.stringify(body),
      });
    } catch {}
    setStep(2); setSaving(false);
  };

  const finish = () => {
    localStorage.setItem("prosper_setup_complete","1");
    onComplete();
  };

  return (
    <div className="min-h-screen bg-background flex items-center justify-center p-6">
      <div className="w-full max-w-lg">
        <div className="text-center mb-10">
          <div className="text-3xl font-black tracking-tight mb-1">
            <span className="text-primary">◈</span> Prosper
          </div>
          <div className="text-muted-foreground text-sm">v3.15 — First-time setup</div>
          <div className="flex justify-center gap-2 mt-5">
            {[0,1,2].map(i=>(
              <div key={i} className={`h-1.5 rounded-full transition-all duration-300 ${
                i===step?"w-8 bg-primary":i<step?"w-4 bg-primary/40":"w-4 bg-muted"}`} />
            ))}
          </div>
        </div>

        {step===0 && (
          <Card><CardContent className="p-6 flex flex-col gap-5">
            <div className="flex items-center gap-3">
              <div className="h-9 w-9 rounded-lg bg-primary/10 flex items-center justify-center">
                <Key className="h-4 w-4 text-primary" />
              </div>
              <div>
                <div className="font-semibold">Activate your license</div>
                <div className="text-xs text-muted-foreground">Enter the PIN from your purchase email</div>
              </div>
            </div>
            <div className="flex flex-col gap-2">
              <Label>Prosper PIN or launch code</Label>
              <Input placeholder="XXXX-XXXX-XXXX" value={pin}
                onChange={e=>{setPin(e.target.value.toUpperCase());setPinError("");}}
                onKeyDown={e=>e.key==="Enter"&&validatePin()}
                className={`font-mono tracking-widest ${pinError?"border-destructive":""}`} />
              {pinError && <div className="text-xs text-destructive">{pinError}</div>}
            </div>
            <Button onClick={validatePin} disabled={validating||!pin} className="w-full gap-2">
              {validating?<Loader2 className="h-4 w-4 animate-spin"/>:<ChevronRight className="h-4 w-4"/>}
              {validating?"Validating…":"Activate"}
            </Button>
            <div className="text-center text-xs text-muted-foreground">
              No PIN? <a href="https://prolu.dev/#pricing" target="_blank" rel="noreferrer"
                className="text-primary underline underline-offset-2">Get Prosper →</a>
            </div>
          </CardContent></Card>
        )}

        {step===1 && (
          <Card><CardContent className="p-6 flex flex-col gap-5">
            <div className="flex items-center gap-3">
              <div className="h-9 w-9 rounded-lg bg-primary/10 flex items-center justify-center">
                <Brain className="h-4 w-4 text-primary" />
              </div>
              <div>
                <div className="font-semibold">Choose your AI model</div>
                <div className="text-xs text-muted-foreground">Free options work great — change anytime in Settings</div>
              </div>
            </div>
            <div className="flex flex-col gap-2">
              {LLM_OPTIONS.map(opt=>(
                <div key={opt.id} onClick={()=>{setSelectedLLM(opt.id);setApiKey("");setCustError("");}}
                  className={`flex items-center gap-3 p-3 rounded-lg border cursor-pointer transition-all ${
                    selectedLLM===opt.id?"border-primary bg-primary/5":"border-border hover:border-muted-foreground/40"}`}>
                  <div className={`h-4 w-4 rounded-full border-2 flex-shrink-0 ${
                    selectedLLM===opt.id?"border-primary bg-primary":"border-muted-foreground"}`} />
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="text-sm font-medium">{opt.label}</span>
                      {opt.free&&<Badge variant="outline" className="text-xs text-green-500 border-green-500/30">Free</Badge>}
                    </div>
                    <div className="text-xs text-muted-foreground">{opt.desc}</div>
                  </div>
                </div>
              ))}
            </div>
            {selectedLLM==="custom" && (
              <div className="flex flex-col gap-3">
                <div className="flex flex-col gap-1"><Label>Name</Label>
                  <Input placeholder="my-provider" value={custName} onChange={e=>setCustName(e.target.value)} /></div>
                <div className="flex flex-col gap-1"><Label>Base URL</Label>
                  <Input placeholder="https://api.example.com/v1" value={custUrl} onChange={e=>setCustUrl(e.target.value)} /></div>
                <div className="flex flex-col gap-1"><Label>API key</Label>
                  <Input type="password" placeholder="Paste your API key" value={apiKey} onChange={e=>setApiKey(e.target.value)} /></div>
                <div className="flex flex-col gap-1"><Label>Model</Label>
                  <Input placeholder="model-name" value={custModel} onChange={e=>setCustModel(e.target.value)} /></div>
                <div className="flex flex-col gap-1"><Label>Protocol</Label>
                  <div className="flex gap-2">
                    {["openai","anthropic"].map(pr=>(
                      <button key={pr} type="button" onClick={()=>setCustProtocol(pr)}
                        className={`px-3 py-1.5 rounded-md border text-sm ${custProtocol===pr?"border-primary bg-primary/5":"border-border"}`}>
                        {pr==="openai"?"OpenAI-compatible":"Anthropic-compatible"}</button>
                    ))}
                  </div></div>
                {custError && <div className="text-xs text-destructive">{custError}</div>}
              </div>
            )}
            {selectedLLM!=="puter" && KEY_LABELS[selectedLLM] && (
              <div className="flex flex-col gap-2">
                <Label>{KEY_LABELS[selectedLLM]}</Label>
                <Input type="password" placeholder="Paste your API key"
                  value={apiKey} onChange={e=>setApiKey(e.target.value)} />
                <a href={KEY_LINKS[selectedLLM]} target="_blank" rel="noreferrer"
                  className="text-xs text-primary underline underline-offset-2">Get a free key →</a>
              </div>
            )}
            <Button onClick={saveLLM} disabled={saving} className="w-full gap-2">
              {saving?<Loader2 className="h-4 w-4 animate-spin"/>:<ChevronRight className="h-4 w-4"/>}
              {saving?"Saving…":"Continue"}
            </Button>
          </CardContent></Card>
        )}

        {step===2 && (
          <Card><CardContent className="p-6 flex flex-col items-center gap-6 text-center">
            <div className="h-16 w-16 rounded-full bg-green-500/10 flex items-center justify-center">
              <CheckCircle2 className="h-8 w-8 text-green-500" />
            </div>
            <div>
              <div className="text-xl font-bold mb-1">{"You're all set."}</div>
              <div className="text-sm text-muted-foreground">Prosper is activated and ready. Add more integrations anytime from Settings.</div>
            </div>
            <div className="w-full flex flex-col gap-2 text-left bg-muted/40 rounded-lg p-4">
              <div className="text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-1">Unlocked</div>
              {["Chat & Goal Runner","Builder & Conductor","Web Research & Scraping","4-Layer Memory","Video Pipeline"].map(f=>(
                <div key={f} className="flex items-center gap-2 text-sm">
                  <CheckCircle2 className="h-3.5 w-3.5 text-green-500 flex-shrink-0"/>{f}
                </div>
              ))}
            </div>
            <div className="flex flex-col gap-2 w-full">
              <Button onClick={finish} className="w-full gap-2">
                <Zap className="h-4 w-4"/>Open Prosper
              </Button>
              <Button variant="ghost" size="sm" className="w-full gap-1 text-muted-foreground" onClick={finish}>
                <SkipForward className="h-3.5 w-3.5"/>Add integrations later
              </Button>
            </div>
          </CardContent></Card>
        )}
      </div>
    </div>
  );
}
