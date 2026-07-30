import { useState } from "react";
import { usePersist } from "@/lib/usePersist";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Checkbox } from "@/components/ui/checkbox";
import { toast } from "sonner";
import { Server, Cpu, Network, Layers, Copy, Check, Terminal, AlertTriangle, Zap } from "lucide-react";
import { motion } from "framer-motion";

const ROLES = [
  {
    id: "agent",
    label: "Agent",
    icon: Cpu,
    desc: "Browser automation node. Runs tasks, browses the web, executes code.",
    includes: ["Node.js runtime", "Puppeteer/Chromium", "Agent session manager", "Cloudflare tunnel"],
    heavy: ["Chromium (~300 MB)"],
    port: 3001,
    color: "text-blue-400 border-blue-400/30 bg-blue-400/5",
  },
  {
    id: "orchestrator",
    label: "Orchestrator",
    icon: Server,
    desc: "FastAPI brain. Routes tasks, manages memory, runs LLM calls.",
    includes: ["Python 3.10+", "FastAPI + Uvicorn", "Redis (optional)", "All 30+ API routes"],
    heavy: ["Python packages (~200 MB)"],
    port: 7860,
    color: "text-purple-400 border-purple-400/30 bg-purple-400/5",
  },
  {
    id: "conductor",
    label: "Conductor",
    icon: Network,
    desc: "Autonomous multi-agent orchestrator. Plans + builds full projects.",
    includes: ["Orchestrator", "Decomposer engine", "Unit builder", "Contract registry"],
    heavy: ["Python packages (~200 MB)"],
    port: 7860,
    color: "text-yellow-400 border-yellow-400/30 bg-yellow-400/5",
  },
  {
    id: "full-stack",
    label: "Full Stack",
    icon: Layers,
    desc: "Everything. Agent + Orchestrator + Conductor on one machine.",
    includes: ["All of the above", "Auto-restart via systemd/PM2", "Cloudflare tunnel"],
    heavy: ["Chromium (~300 MB)", "Python packages (~200 MB)"],
    port: null,
    color: "text-green-400 border-green-400/30 bg-green-400/5",
  },
];

const PLATFORMS = ["linux", "android", "macos", "windows"];

export function InstallerPage() {
  const [role, setRole] = usePersist("installer_role", "orchestrator");
  const [masterUrl, setMasterUrl] = usePersist("installer_master", "https://prospernwog-prosper-v27.hf.space");
  const [secretKey, setSecretKey] = usePersist("installer_secret", "prospernwo");
  const [agentName, setAgentName] = usePersist("installer_name", "");
  const [tunnelToken, setTunnelToken] = usePersist("installer_tunnel", "");
  const [masters, setMasters] = usePersist("installer_masters", "");
  const [skipHeavy, setSkipHeavy] = usePersist("installer_skip_heavy", false);
  const [useCacheFlag, setUseCacheFlag] = usePersist("installer_cache", true);
  const [platform, setPlatform] = usePersist("installer_platform", "linux");
  const [copied, setCopied] = useState(false);

  const selectedRole = ROLES.find((r) => r.id === role)!;

  const buildCommand = () => {
    const parts = [`python3 pre_installer.py --role ${role}`];
    if (masterUrl && masterUrl !== "https://prospernwog-prosper-v27.hf.space") parts.push(`--master "${masterUrl}"`);
    if (secretKey && secretKey !== "prospernwo") parts.push(`--secret "${secretKey}"`);
    if (agentName) parts.push(`--name "${agentName}"`);
    if (tunnelToken) parts.push(`--tunnel-token "${tunnelToken}"`);
    if (masters) parts.push(`--masters "${masters}"`);
    if (skipHeavy) parts.push("--no-heavy");
    if (useCacheFlag) parts.push("--use-cache");
    return parts.join(" \\\n  ");
  };

  const fullInstallScript = () => {
    const curlLine = platform === "windows"
      ? `Invoke-WebRequest -Uri "https://raw.githubusercontent.com/prospercoinc-create/Prosper-Agent/main/pre_installer.py" -OutFile pre_installer.py\npython pre_installer.py --role ${role}`
      : `curl -fsSL https://raw.githubusercontent.com/prospercoinc-create/Prosper-Agent/main/pre_installer.py | python3 - --role ${role}${skipHeavy ? " --no-heavy" : ""}${useCacheFlag ? " --use-cache" : ""}`;
    return curlLine;
  };

  const copyCmd = (text: string) => {
    navigator.clipboard.writeText(text).then(() => { setCopied(true); toast.success("Copied!"); setTimeout(() => setCopied(false), 2000); });
  };

  return (
    <div className="flex h-full gap-4">
      <div className="w-80 flex flex-col gap-4 shrink-0">
        <div>
          <Label className="text-xs text-muted-foreground mb-2 block">Installation Role</Label>
          <div className="space-y-2">
            {ROLES.map((r) => (
              <button
                key={r.id}
                onClick={() => setRole(r.id)}
                className={`w-full text-left p-3 rounded-xl border transition-all ${role === r.id ? r.color + " border-current" : "border-border bg-card hover:border-muted-foreground/30"}`}
              >
                <div className="flex items-center gap-2 mb-1">
                  <r.icon className="w-4 h-4" />
                  <span className="font-medium text-sm">{r.label}</span>
                  {r.port && <Badge variant="outline" className="text-[10px] ml-auto">:{r.port}</Badge>}
                </div>
                <p className="text-[11px] text-muted-foreground leading-snug">{r.desc}</p>
              </button>
            ))}
          </div>
        </div>

        <div className="border-t pt-4 space-y-3">
          <Label className="text-xs text-muted-foreground block">Configuration</Label>
          <div className="space-y-1">
            <Label className="text-[10px] text-muted-foreground">Master URL</Label>
            <Input value={masterUrl} onChange={(e) => setMasterUrl(e.target.value)} className="text-xs h-8 font-mono" />
          </div>
          <div className="space-y-1">
            <Label className="text-[10px] text-muted-foreground">Secret Key</Label>
            <Input value={secretKey} onChange={(e) => setSecretKey(e.target.value)} type="password" className="text-xs h-8 font-mono" />
          </div>
          {(role === "agent" || role === "full-stack") && (
            <>
              <div className="space-y-1">
                <Label className="text-[10px] text-muted-foreground">Agent Name (optional)</Label>
                <Input value={agentName} onChange={(e) => setAgentName(e.target.value)} placeholder="my-worker-1" className="text-xs h-8" />
              </div>
              <div className="space-y-1">
                <Label className="text-[10px] text-muted-foreground">Cloudflare Tunnel Token (optional)</Label>
                <Input value={tunnelToken} onChange={(e) => setTunnelToken(e.target.value)} placeholder="eyJh..." className="text-xs h-8 font-mono" />
              </div>
            </>
          )}
          <div className="space-y-1">
            <Label className="text-[10px] text-muted-foreground">Backup Masters (comma-separated)</Label>
            <Input value={masters} onChange={(e) => setMasters(e.target.value)} placeholder="https://backup1.com,https://backup2.com" className="text-xs h-8" />
          </div>
        </div>

        <div className="border-t pt-3 space-y-2">
          <Label className="text-xs text-muted-foreground block">Install Options</Label>
          <label className="flex items-center gap-2 text-xs cursor-pointer">
            <Checkbox checked={skipHeavy} onCheckedChange={(v) => setSkipHeavy(!!v)} />
            <span>Skip heavy deps (no Chromium/PyTorch)</span>
          </label>
          <label className="flex items-center gap-2 text-xs cursor-pointer">
            <Checkbox checked={useCacheFlag} onCheckedChange={(v) => setUseCacheFlag(!!v)} />
            <span>Use local cache (faster reinstalls)</span>
          </label>
          <div className="space-y-1">
            <Label className="text-[10px] text-muted-foreground">Platform</Label>
            <div className="flex flex-wrap gap-1">
              {PLATFORMS.map((p) => (
                <button key={p} onClick={() => setPlatform(p)} className={`text-[10px] px-2 py-0.5 rounded border transition-all ${platform === p ? "border-primary bg-primary/10 text-primary" : "border-border text-muted-foreground hover:border-primary/40"}`}>
                  {p}
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>

      <div className="flex-1 flex flex-col min-h-0">
        <Tabs defaultValue="command" className="flex-1 flex flex-col min-h-0">
          <TabsList className="self-start mb-3">
            <TabsTrigger value="command">Install Command</TabsTrigger>
            <TabsTrigger value="oneliner">One-Liner</TabsTrigger>
            <TabsTrigger value="whats-installed">What Gets Installed</TabsTrigger>
          </TabsList>

          <TabsContent value="command" className="flex-1 min-h-0 mt-0 flex flex-col gap-3">
            <motion.div
              key={role + skipHeavy + useCacheFlag + agentName + tunnelToken}
              initial={{ opacity: 0, y: 4 }}
              animate={{ opacity: 1, y: 0 }}
              className="border rounded-xl bg-card overflow-hidden flex flex-col flex-1"
            >
              <div className="border-b px-4 py-2.5 bg-muted/30 flex items-center justify-between shrink-0">
                <div className="flex items-center gap-2">
                  <Terminal className="w-3.5 h-3.5 text-muted-foreground" />
                  <span className="text-xs font-mono text-muted-foreground">pre_installer.py · {selectedRole.label} role</span>
                </div>
                <Button size="sm" variant="ghost" className="h-7 text-xs gap-1" onClick={() => copyCmd(buildCommand())}>
                  {copied ? <Check className="w-3 h-3 text-green-400" /> : <Copy className="w-3 h-3" />}
                  {copied ? "Copied" : "Copy"}
                </Button>
              </div>
              <ScrollArea className="flex-1 p-4">
                <pre className="text-sm font-mono text-green-400/90 whitespace-pre-wrap leading-relaxed">
                  {buildCommand()}
                </pre>

                <div className="mt-6 space-y-3">
                  <div className="flex items-start gap-2 p-3 rounded-lg bg-blue-500/10 border border-blue-500/20">
                    <Zap className="w-4 h-4 text-blue-400 mt-0.5 shrink-0" />
                    <div>
                      <p className="text-xs font-medium text-blue-400">What happens next</p>
                      <ol className="text-xs text-muted-foreground mt-1 space-y-1 list-decimal list-inside">
                        <li>System packages installed (cached after first run)</li>
                        <li>Prosper repo cloned or pulled</li>
                        <li>Dependencies installed{skipHeavy ? " (heavy deps skipped)" : ""}</li>
                        <li>Cloudflare tunnel started</li>
                        <li>Services auto-started with process manager</li>
                        <li>Node registers with Master at {masterUrl}</li>
                      </ol>
                    </div>
                  </div>
                  {skipHeavy && (
                    <div className="flex items-start gap-2 p-3 rounded-lg bg-yellow-500/10 border border-yellow-500/20">
                      <AlertTriangle className="w-4 h-4 text-yellow-400 mt-0.5 shrink-0" />
                      <div>
                        <p className="text-xs font-medium text-yellow-400">Heavy deps skipped</p>
                        <p className="text-xs text-muted-foreground mt-0.5">Chromium and PyTorch will not be installed. Browser automation will be unavailable but LLM routing and API features will work normally.</p>
                      </div>
                    </div>
                  )}
                </div>
              </ScrollArea>
            </motion.div>
          </TabsContent>

          <TabsContent value="oneliner" className="flex-1 min-h-0 mt-0 flex flex-col gap-3">
            <div className="border rounded-xl bg-card overflow-hidden flex flex-col flex-1">
              <div className="border-b px-4 py-2.5 bg-muted/30 flex items-center justify-between shrink-0">
                <span className="text-xs font-mono text-muted-foreground">curl | python3 — {platform}</span>
                <Button size="sm" variant="ghost" className="h-7 text-xs gap-1" onClick={() => copyCmd(fullInstallScript())}>
                  {copied ? <Check className="w-3 h-3 text-green-400" /> : <Copy className="w-3 h-3" />} Copy
                </Button>
              </div>
              <div className="p-4">
                <pre className="text-sm font-mono text-green-400/90 whitespace-pre-wrap">{fullInstallScript()}</pre>
                <p className="text-xs text-muted-foreground mt-4">Run this on any fresh machine to install Prosper as a <strong className="text-foreground">{selectedRole.label}</strong> node in one command.</p>
              </div>
            </div>
          </TabsContent>

          <TabsContent value="whats-installed" className="flex-1 min-h-0 mt-0">
            <ScrollArea className="h-full">
              <div className="space-y-4 pr-2">
                <div className="border rounded-xl p-4 bg-card">
                  <div className="flex items-center gap-2 mb-3">
                    <selectedRole.icon className="w-5 h-5 text-primary" />
                    <h3 className="font-semibold">{selectedRole.label} — What gets installed</h3>
                  </div>
                  <ul className="space-y-1.5">
                    {selectedRole.includes.map((item) => (
                      <li key={item} className="flex items-center gap-2 text-sm">
                        <Check className="w-3.5 h-3.5 text-green-400 shrink-0" />
                        {item}
                      </li>
                    ))}
                  </ul>
                </div>

                {selectedRole.heavy.length > 0 && (
                  <div className="border rounded-xl p-4 bg-card">
                    <div className="flex items-center gap-2 mb-3">
                      <AlertTriangle className="w-4 h-4 text-yellow-400" />
                      <h3 className="font-semibold text-yellow-400">Heavy Downloads</h3>
                      {skipHeavy && <Badge variant="outline" className="text-[10px] text-green-400 border-green-400/30">SKIPPED</Badge>}
                    </div>
                    <ul className="space-y-1.5">
                      {selectedRole.heavy.map((item) => (
                        <li key={item} className="flex items-center gap-2 text-sm text-muted-foreground">
                          <span className={skipHeavy ? "line-through opacity-50" : ""}>{item}</span>
                        </li>
                      ))}
                    </ul>
                    {!skipHeavy && (
                      <p className="text-xs text-muted-foreground mt-3">Enable <strong className="text-foreground">Skip heavy deps</strong> on the left to avoid these downloads. Cached after first install.</p>
                    )}
                  </div>
                )}

                <div className="border rounded-xl p-4 bg-card">
                  <h3 className="font-semibold mb-3">Cache Behaviour</h3>
                  <div className="space-y-2 text-sm text-muted-foreground">
                    <p><strong className="text-foreground">~/.prosper-cache/</strong> — cloudflared binary, pip wheels, npm cache</p>
                    <p>On reinstall, cached items are reused — no re-download needed.</p>
                    <p>Clear cache: <code className="font-mono text-xs bg-muted px-1 rounded">rm -rf ~/.prosper-cache</code></p>
                  </div>
                </div>

                <div className="border rounded-xl p-4 bg-card">
                  <h3 className="font-semibold mb-3">After Install</h3>
                  <div className="space-y-2 text-sm">
                    {role !== "agent" && <p>Orchestrator UI: <code className="font-mono text-xs bg-muted px-1 rounded">http://localhost:7860</code></p>}
                    {(role === "agent" || role === "full-stack") && <p>Agent health: <code className="font-mono text-xs bg-muted px-1 rounded">http://localhost:3001/health</code></p>}
                    <p>Then open <strong>Prosper UI</strong> and connect to your tunnel URL with the secret key.</p>
                  </div>
                </div>
              </div>
            </ScrollArea>
          </TabsContent>
        </Tabs>
      </div>
    </div>
  );
}
