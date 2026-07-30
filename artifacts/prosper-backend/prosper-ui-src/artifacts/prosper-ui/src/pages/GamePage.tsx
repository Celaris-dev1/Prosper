import { useState, useEffect, useRef } from "react";
import { prosperFetch } from "@/lib/prosper";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Switch } from "@/components/ui/switch";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Badge } from "@/components/ui/badge";
import { Separator } from "@/components/ui/separator";
import { ScrollArea } from "@/components/ui/scroll-area";
import { BuildFromMemorySelector, GDDBadge } from "@/components/GDDUpload";
import { toast } from "sonner";
import {
  Play, RefreshCw, GitBranch, Package, CheckCircle2, XCircle,
  Clock, Download, Trash2, Network, Coins, Database, Globe,
  CreditCard, Shirt, Award, Calendar, Settings as SettingsIcon,
  ChevronDown, Loader2, FileText, Sparkles, ArrowRight,
  ChevronRight as ChevronRightIcon, AlertTriangle, Shield, Terminal,
  Plus, Minus,
} from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";

// ── Types ────────────────────────────────────────────────────────────────────

interface Unit {
  id: string;
  title: string;
  kind: string;
  summary: string;
  deliverables: string[];
  depends_on: string[];
  contracts_in: string[];
  contracts_out: string[];
  platform: string;
  genre: string;
  platform_layer: string;
  patch_budget: number;
  priority: number;
  contracts_in_detail?: any[];
  contracts_out_detail?: any[];
  external_dependencies: string[];
  patch_budget_override: number | null;
  verify_after_build: boolean;
}

interface Plan {
  spec: {
    id: string;
    title: string;
    one_liner: string;
    description: string;
    constraints: string[];
    target_stack: Record<string, string>;
  };
  units: Unit[];
  rationale: string;
}

interface ProjectStatus {
  project_id: string;
  title: string;
  platform: string;
  genre: string;
  units: Array<{
    id: string;
    title: string;
    kind: string;
    status: string;
    depends_on: string[];
    contracts_out: string[];
    platform: string;
    genre: string;
    events?: any[];
  }>;
  progress: {
    done: number;
    total: number;
    pct: number;
  };
  events?: any[];
}

interface UnitDetail {
  id: string;
  title: string;
  kind: string;
  summary: string;
  deliverables: string[];
  depends_on: string[];
  contracts_in: string[];
  contracts_out: string[];
  platform: string;
  genre: string;
  platform_layer: string;
  patch_budget: number;
  priority: number;
  status: string;
  events: Array<{ time: number; kind: string; message: string; detail: string }>;
}

const PLATFORMS = [
  { value: "godot+gdscript", label: "Godot (GDScript)" },
  { value: "roblox+lua", label: "Roblox (Lua)" },
  { value: "phaser+js", label: "Phaser (JS)" },
  { value: "pygame", label: "Pygame (Python)" },
  { value: "unity+csharp", label: "Unity (C#)" },
];

const GENRES = ["rpg", "shooter", "platformer", "tycoon", "survival", "adventure", "simulation", "strategy"];

const STATUS_COLORS: Record<string, string> = {
  PENDING: "bg-muted text-muted-foreground",
  READY: "bg-blue-500/20 text-blue-400",
  BUILDING: "bg-blue-500/20 text-blue-400",
  AWAITING_REVIEW: "bg-amber-500/20 text-amber-400",
  APPROVED: "bg-green-500/20 text-green-400",
  REJECTED: "bg-red-500/20 text-red-400",
  BLOCKED: "bg-slate-500/20 text-slate-400",
  FAILED: "bg-red-500/20 text-red-400",
};

const KIND_ICONS: Record<string, any> = {
  contracts: FileText,
  service: SettingsIcon,
  frontend: Terminal,
  integration: AlertTriangle,
  infra: Shield,
  tests: CheckCircle2,
};

function StatusBadge({ status }: { status: string }) {
  return (
    <span className={`text-[10px] px-1.5 py-0.5 rounded-full ${STATUS_COLORS[status] || "bg-muted text-muted-foreground"}`}>
      {status}
    </span>
  );
}

function ConductorTab() {
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [platform, setPlatform] = useState("godot+gdscript");
  const [genre, setGenre] = useState("rpg");
  const [multiplayer, setMultiplayer] = useState(false);
  const [maxPlayers, setMaxPlayers] = useState("4");
  const [extraSystems, setExtraSystems] = useState("");
  const [gddId, setGddId] = useState<string | null>(null);
  const [selectedGDD, setSelectedGDD] = useState<any>(null);
  const [autoApprove, setAutoApprove] = useState(false);
  const [loading, setLoading] = useState(false);
  const [job, setJob] = useState<ProjectStatus | null>(null);
  const [selectedUnit, setSelectedUnit] = useState<any>(null);
  const [jobs, setJobs] = useState<any[]>([]);
  const [unitDetail, setUnitDetail] = useState<UnitDetail | null>(null);
  const [activeTab, setActiveTab] = useState("units");
  const [stuckUnits, setStuckUnits] = useState<string[]>([]);
  const [awaitingUnits, setAwaitingUnits] = useState<string[]>([]);
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const eventsEndRef = useRef<HTMLDivElement>(null);

  const fetchJobs = async () => {
    try {
      const res = await prosperFetch("/api/conductor/projects");
      setJobs(res.projects || []);
    } catch (_) {}
  };

  useEffect(() => { fetchJobs(); }, []);
  useEffect(() => { eventsEndRef.current?.scrollIntoView({ behavior: "smooth" }); }, [job?.units?.length]);

  const poll = async (projectId: string) => {
    try {
      const status = await prosperFetch(`/api/conductor/status/${projectId}`);
      setJob(status);
      if (selectedUnit) {
        const detail = await prosperFetch(`/api/conductor/unit/${projectId}/${selectedUnit.id}`);
        setSelectedUnit(detail);
      }
      // Health check — show stuck/awaiting units
      try {
        const health = await prosperFetch(`/api/conductor/health/${projectId}`);
        setStuckUnits(health.stuck_building || []);
        setAwaitingUnits(health.awaiting_review || []);
      } catch (_) {}
      if (status.progress?.done === status.progress?.total && status.progress?.total > 0) {
        if (pollRef.current) clearInterval(pollRef.current);
        setLoading(false);
        fetchJobs();
        toast.success(`${status.title} — all systems built!`);
      } else if (status.progress?.done > 0 && status.progress?.done === status.progress?.total) {
        const hasFailed = status.units.some((u: any) => u.status === "FAILED");
        if (hasFailed) {
          if (pollRef.current) clearInterval(pollRef.current);
          setLoading(false);
          toast.error("Conductor build failed — check events");
        }
      }
    } catch (_) {}
  };

  const startBuild = async () => {
    if (!title.trim() || !description.trim()) { toast.error("Title and description required"); return; }
    setLoading(true);
    setJob(null);
    try {
      const extras = extraSystems.split(",").map(s => s.trim()).filter(Boolean);
      const res = await prosperFetch("/api/conductor/start", {
        method: "POST",
        body: JSON.stringify({ title, description, platform, genre, multiplayer, max_players: parseInt(maxPlayers), extra_systems: extras, gdd_id: gddId, auto_approve: autoApprove }),
      });
      toast.success(`${res.system_count} systems queued — building…`);
      pollRef.current = setInterval(() => poll(res.project_id), 3000);
      const status = await prosperFetch(`/api/conductor/status/${res.project_id}`);
      setJob(status);
    } catch (_) { setLoading(false); }
  };

  const loadJob = async (projectId: string) => {
    try {
      const status = await prosperFetch(`/api/conductor/status/${projectId}`);
      setJob(status);
      setSelectedUnit(null);
    } catch (_) {}
  };

  const loadUnitDetail = async (projectId: string, unitId: string) => {
    try {
      const detail = await prosperFetch(`/api/conductor/unit/${projectId}/${unitId}`);
      setSelectedUnit(detail);
    } catch (_) {}
  };

  const handleDownload = async () => {
    if (!job || job.progress.done !== job.progress.total) return;
    try {
      const base = localStorage.getItem("prosper_baseUrl")?.replace(/\/$/, "") || "";
      const secret = localStorage.getItem("prosper_secret") || "";
      const res = await fetch(`${base}/api/conductor/download/${job.project_id}`, { headers: { "X-Prosper-Secret": secret } });
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${job.title.toLowerCase().replace(/ /g, "-")}.zip`;
      a.click();
      URL.revokeObjectURL(url);
      toast.success("ZIP downloaded");
    } catch (e) {
      toast.error("Download failed");
    }
  };

  const approveUnit = async (unitId: string) => {
    try {
      await prosperFetch("/api/conductor/approve", {
        method: "POST",
        body: JSON.stringify({ project_id: job?.project_id, unit_id: unitId }),
      });
      toast.success("Unit approved");
      if (job?.project_id) {
        const status = await prosperFetch(`/api/conductor/status/${job.project_id}`);
        setJob(status);
      }
    } catch (_) { toast.error("Failed to approve"); }
  };

  const rejectUnit = async (unitId: string) => {
    try {
      await prosperFetch("/api/conductor/reject", {
        method: "POST",
        body: JSON.stringify({ project_id: job?.project_id, unit_id: unitId }),
      });
      toast.success("Unit rejected");
      if (job?.project_id) {
        const status = await prosperFetch(`/api/conductor/status/${job.project_id}`);
        setJob(status);
      }
    } catch (_) { toast.error("Failed to reject"); }
  };

  const replayUnit = async (unitId: string) => {
    try {
      await prosperFetch("/api/conductor/replay", {
        method: "POST",
        body: JSON.stringify({ project_id: job?.project_id, unit_id: unitId }),
      });
      toast.success("Unit marked for rebuild");
      if (job?.project_id) {
        const status = await prosperFetch(`/api/conductor/status/${job.project_id}`);
        setJob(status);
      }
    } catch (_) { toast.error("Failed to replay"); }
  };

  const doneCount = job?.units.filter(u => u.status === "APPROVED" || u.status === "DONE").length ?? 0;
  const totalCount = job?.units.length ?? 0;
  const pct = totalCount > 0 ? Math.round((doneCount / totalCount) * 100) : 0;

  return (
    <div className="flex gap-5 h-full">
      {/* Left — form + history */}
      <div className="w-72 flex-shrink-0 flex flex-col gap-3">
        <div className="space-y-2">
          <Label>Game Title</Label>
          <input
            className="w-full h-9 rounded-md border bg-background px-3 text-sm"
            value={title} onChange={e => setTitle(e.target.value)}
            placeholder="Eclipse: Stellar Conquest"
          />
        </div>
        <div className="space-y-2">
          <Label>Full Game Description</Label>
          <Textarea
            value={description}
            onChange={e => setDescription(e.target.value)}
            placeholder="Describe your game in detail — mechanics, systems, progression, win conditions, art style…"
            className="min-h-[120px] text-xs resize-none"
          />
        </div>
        <BuildFromMemorySelector
          selectedGDD={selectedGDD}
          onSelectGDD={(gdd: any) => {
            setSelectedGDD(gdd);
            setGddId(gdd?.gdd_id ?? null);
          }}
        />
        <div className="grid grid-cols-2 gap-2">
          <div className="space-y-1.5">
            <Label className="text-xs">Platform</Label>
            <Select value={platform} onValueChange={setPlatform}>
              <SelectTrigger className="h-8 text-xs"><SelectValue /></SelectTrigger>
              <SelectContent>
                {PLATFORMS.map(p => <SelectItem key={p.value} value={p.value} className="text-xs">{p.label}</SelectItem>)}
              </SelectContent>
            </Select>
          </div>
          <div className="space-y-1.5">
            <Label className="text-xs">Genre</Label>
            <Select value={genre} onValueChange={setGenre}>
              <SelectTrigger className="h-8 text-xs"><SelectValue /></SelectTrigger>
              <SelectContent>
                {GENRES.map(g => <SelectItem key={g} value={g} className="text-xs">{g}</SelectItem>)}
              </SelectContent>
            </Select>
          </div>
        </div>

        <div className="border rounded-xl p-3 space-y-3">
          <div className="flex items-center gap-3">
            <Switch id="cond-multi" checked={multiplayer} onCheckedChange={setMultiplayer} />
            <div>
              <Label htmlFor="cond-multi" className="cursor-pointer text-xs">Multiplayer</Label>
              <p className="text-[10px] text-muted-foreground">Adds auth + world server + persistence</p>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <Switch id="cond-approve" checked={autoApprove} onCheckedChange={setAutoApprove} />
            <div>
              <Label htmlFor="cond-approve" className="cursor-pointer text-xs">Auto-approve all units</Label>
              <p className="text-[10px] text-muted-foreground">Skip gate review, approve every unit automatically</p>
            </div>
          </div>
          {multiplayer && (
            <div className="space-y-1.5">
              <Label className="text-xs">Max Players</Label>
              <Select value={maxPlayers} onValueChange={setMaxPlayers}>
                <SelectTrigger className="h-8 text-xs"><SelectValue /></SelectTrigger>
                <SelectContent>
                  {["4","8","16","32","64","200"].map(n => <SelectItem key={n} value={n} className="text-xs">{n}</SelectItem>)}
                </SelectContent>
              </Select>
            </div>
          )}
        </div>

        <div className="space-y-1.5">
          <Label className="text-xs">Extra Systems <span className="text-muted-foreground">(comma-separated)</span></Label>
          <input
            className="w-full h-9 rounded-md border bg-background px-3 text-xs"
            value={extraSystems} onChange={e => setExtraSystems(e.target.value)}
            placeholder="crafting system, dialogue trees, leaderboard"
          />
        </div>

        <Button onClick={startBuild} disabled={loading || !title.trim() || !description.trim()} className="gap-2">
          {loading ? <><RefreshCw className="w-4 h-4 animate-spin" /> Building…</> : <><GitBranch className="w-4 h-4" /> Start Conductor Build</>}
        </Button>

        <Separator />

        <div className="flex-1 overflow-hidden flex flex-col gap-1.5">
          <div className="flex items-center justify-between">
            <Label className="text-[10px] uppercase tracking-widest opacity-50">Recent Jobs</Label>
            <button onClick={fetchJobs} className="text-muted-foreground hover:text-foreground"><RefreshCw className="w-3 h-3" /></button>
          </div>
          <ScrollArea className="flex-1">
            <div className="flex flex-col gap-1.5 pr-2">
              {jobs.slice(0, 8).map(j => (
                <button key={j.id} onClick={() => loadJob(j.id)}
                  className="text-left border rounded-xl p-3 hover:border-primary/40 transition-colors">
                  <div className="text-xs font-medium truncate">{j.title}</div>
                  <div className="flex items-center gap-2 mt-1">
                    <span className="text-[10px] text-muted-foreground font-mono">{j.platform}</span>
                    <StatusBadge status={j.status} />
                    <span className="text-[10px] text-muted-foreground ml-auto">{j.progress?.done}/{j.progress?.total}</span>
                  </div>
                </button>
              ))}
              {jobs.length === 0 && <div className="text-xs text-muted-foreground text-center py-4 border-dashed border rounded-xl">No jobs yet</div>}
            </div>
          </ScrollArea>
        </div>
      </div>

      {/* Right — job detail */}
      <div className="flex-1 min-w-0 flex flex-col gap-3">
        {!job ? (
          <div className="flex-1 border border-dashed rounded-xl flex flex-col items-center justify-center gap-3 text-muted-foreground">
            <Network className="w-12 h-12 opacity-20" />
            <p className="text-sm">Conductor builds large games system-by-system</p>
            <p className="text-xs opacity-60 text-center max-w-xs">
              Each system gets the output of its dependencies as context — enabling 10,000+ line codebases
            </p>
          </div>
        ) : (
          <>
            {/* Health alerts */}
            {stuckUnits.length > 0 && (
              <div className="flex items-center gap-2 text-xs bg-amber-500/10 border border-amber-500/20 rounded-xl px-3 py-2">
                <Clock className="w-3.5 h-3.5 text-amber-400" />
                <span className="text-amber-300">{stuckUnits.length} unit{stuckUnits.length > 1 ? "s" : ""} stuck building — auto-reset next drive cycle </span>
                <span className="text-amber-400/60 font-mono text-[10px]">{stuckUnits.join(", ")}</span>
              </div>
            )}
            {awaitingUnits.length > 0 && (
              <div className="flex items-center gap-2 text-xs bg-purple-500/10 border border-purple-500/20 rounded-xl px-3 py-2">
                <AlertTriangle className="w-3.5 h-3.5 text-purple-400" />
                <span className="text-purple-300">{awaitingUnits.length} unit{awaitingUnits.length > 1 ? "s" : ""} awaiting gate review </span>
                <span className="text-purple-400/60 font-mono text-[10px]">{awaitingUnits.join(", ")}</span>
              </div>
            )}
            {/* Header */}
            <div className="flex items-center gap-3 border rounded-xl px-4 py-3 bg-card">
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2">
                  <span className="font-semibold truncate">{job.title}</span>
                  <StatusBadge status={job.progress?.pct === 100 ? "done" : job.progress?.done > 0 ? "running" : "pending"} />
                  {job.genre && <span className="text-[10px] text-muted-foreground font-mono">{job.genre}</span>}
                  {job.progress && <span className="text-[10px] text-muted-foreground font-mono ml-auto">{job.progress.done}/{job.progress.total} systems</span>}
                </div>
                <div className="flex items-center gap-3 mt-1 text-xs text-muted-foreground">
                  <span className="font-mono">{job.platform}</span>
                  <span>·</span>
                  <span>{job.genre}</span>
                  <span>·</span>
                  <span>{job.units?.length} units</span>
                </div>
              </div>
              {job.progress?.done === job.progress.total && job.progress?.total > 0 && (
                <Button size="sm" onClick={handleDownload} className="gap-2 shrink-0">
                  <Download className="w-4 h-4" /> Download ZIP
                </Button>
              )}
            </div>

            {/* Content */}
            <div className="flex-1 min-h-0 grid grid-cols-2 gap-3">
              {/* Left: Unit list + detail */}
              <div className="flex flex-col gap-3 min-h-0">
                {/* Unit list */}
                <div className="border rounded-xl flex flex-col bg-card overflow-hidden flex-1">
                  <div className="border-b px-3 py-2 bg-muted/50 text-xs font-medium flex items-center gap-2">
                    <Network className="w-3.5 h-3.5" /> Build Pipeline
                    <span className="ml-auto text-[10px] text-muted-foreground">
                      {job.progress?.done}/{job.progress?.total} · {job.progress?.pct}%
                    </span>
                  </div>
                  <ScrollArea className="flex-1">
                    <div className="p-3 space-y-2">
                      {job.units?.map((unit, i) => (
                        <motion.button
                          key={unit.id}
                          onClick={() => loadUnitDetail(job.project_id, unit.id)}
                          className={`text-left border rounded-xl p-3 transition-colors w-full ${
                            selectedUnit?.id === unit.id
                              ? "ring-1 ring-primary/50 border-primary/60 bg-primary/5"
                              : "hover:border-primary/30"
                          }`}
                          initial={{ opacity: 0, y: 8 }}
                          animate={{ opacity: 1, y: 0 }}
                          transition={{ delay: i * 0.05 }}
                        >
                          <div className="flex items-center gap-2">
                            {(() => { const Icon = KIND_ICONS[unit.kind] || SettingsIcon; return <Icon className={`w-3.5 h-3.5 shrink-0 ${({
                              PENDING: "text-slate-400",
                              READY: "text-blue-400",
                              BUILDING: "text-blue-400",
                              AWAITING_REVIEW: "text-amber-400",
                              APPROVED: "text-green-400",
                              REJECTED: "text-red-400",
                              BLOCKED: "text-slate-400",
                              FAILED: "text-red-400",
                            } as Record<string, string>)[unit.status] || "text-muted-foreground"}`} />; })()}
                            <span className="text-xs font-medium truncate flex-1">{unit.title}</span>
                            <Badge variant="outline" className="text-[10px] shrink-0">{unit.kind}</Badge>
                            <span className={`text-[10px] px-1.5 py-0.5 rounded-full shrink-0 ${STATUS_COLORS[unit.status] || "bg-muted text-muted-foreground"}`}>
                              {unit.status}
                            </span>
                          </div>
                          <div className="flex items-center gap-2 mt-1 ml-5">
                            {unit.depends_on?.length > 0 && (
                              <span className="text-[10px] text-muted-foreground flex items-center gap-1">
                                <ChevronRightIcon className="w-2.5 h-2.5" />
                                depends: {unit.depends_on.join(", ")}
                              </span>
                            )}
                            {unit.status === "APPROVED" && unit.contracts_out?.length > 0 && (
                              <span className="text-[10px] text-green-400 flex items-center gap-1">
                                <CheckCircle2 className="w-2.5 h-2.5" /> {unit.contracts_out.length} contracts
                              </span>
                            )}
                          </div>
                        </motion.button>
                      ))}
                      {job.units?.length === 0 && (
                        <div className="text-xs text-muted-foreground text-center py-8 border-dashed border rounded-xl">No units in this build</div>
                      )}
                    </div>
                  </ScrollArea>
                </div>

                {/* Selected unit detail */}
                {selectedUnit && (
                  <div className="border rounded-xl bg-card p-4 space-y-3">
                    <div className="flex items-center justify-between">
                      <div>
                        <div className="font-medium text-sm">{selectedUnit.title}</div>
                        <div className="text-[10px] text-muted-foreground flex items-center gap-2">
                          <span>{selectedUnit.kind}</span>
                          <span>•</span>
                          <span>{selectedUnit.platform_layer}</span>
                          <span>•</span>
                          <span>patch budget: {selectedUnit.patch_budget}</span>
                        </div>
                      </div>
                      <div className="flex items-center gap-2">
                        <Badge variant="outline" className="text-[10px]">{selectedUnit.status}</Badge>
                        {selectedUnit.status === "AWAITING_REVIEW" && (
                          <div className="flex items-center gap-2">
                            <Button size="sm" variant="default" onClick={() => approveUnit(selectedUnit.id)} className="gap-1">
                              <CheckCircle2 className="w-3 h-3" /> Approve
                            </Button>
                            <Button size="sm" variant="destructive" onClick={() => rejectUnit(selectedUnit.id)} className="gap-1">
                              <XCircle className="w-3 h-3" /> Reject
                            </Button>
                          </div>
                        )}
                        {selectedUnit.status === "REJECTED" && (
                          <Button size="sm" variant="outline" onClick={() => replayUnit(selectedUnit.id)} className="gap-1">
                            <RefreshCw className="w-3 h-3" /> Rebuild
                          </Button>
                        )}
                        {selectedUnit.status === "PENDING" || selectedUnit.status === "READY" && (
                          <Button size="sm" variant="outline" onClick={() => replayUnit(selectedUnit.id)} className="gap-1">
                            <RefreshCw className="w-3 h-3" /> Rebuild
                          </Button>
                        )}
                      </div>
                    </div>

                    {/* Dependencies */}
                    {selectedUnit.depends_on?.length > 0 && (
                      <div className="border rounded-lg p-3 bg-muted/30">
                        <div className="text-xs font-medium mb-2">Dependencies</div>
                        <div className="flex flex-wrap gap-1">
                          {selectedUnit.depends_on.map((d: string) => (
                            <Badge key={d} variant="outline" className="text-[10px]">{d}</Badge>
                          ))}
                        </div>
                      </div>
                    )}

                    {/* Contracts out */}
                    {selectedUnit.contracts_out?.length > 0 && (
                      <div className="border rounded-lg p-3 bg-muted/30">
                        <div className="text-xs font-medium mb-2">Produces Contracts</div>
                        <div className="flex flex-wrap gap-1">
                          {selectedUnit.contracts_out.map((c: string) => (
                            <Badge key={c} variant="secondary" className="text-[10px]">{c}</Badge>
                          ))}
                        </div>
                      </div>
                    )}

                    {/* Deliverables */}
                    {selectedUnit.deliverables?.length > 0 && (
                      <div className="border rounded-lg p-3 bg-muted/30">
                        <div className="text-xs font-medium mb-2">Deliverables</div>
                        <ul className="text-xs text-muted-foreground space-y-1 ml-4 list-disc">
                          {selectedUnit.deliverables.map((d: string) => <li key={d}>{d}</li>)}
                        </ul>
                      </div>
                    )}

                    {/* Events */}
                    {selectedUnit.events?.length > 0 && (
                      <div className="border rounded-lg bg-card">
                        <div className="border-b px-3 py-2 bg-muted/50 text-xs font-medium">Events</div>
                        <ScrollArea className="max-h-48">
                          <div className="p-3 space-y-1">
                            {selectedUnit.events.slice(-20).map((ev: any, i: number) => (
                              <div key={i} className="flex items-start gap-2 text-[10px]">
                                <span className="text-muted-foreground font-mono">{new Date(ev.time * 1000).toLocaleTimeString()}</span>
                                <span className="text-muted-foreground">[{selectedUnit.id}]</span>
                                <span className="truncate">{ev.message}</span>
                                {ev.detail && <span className="text-muted-foreground/60"> — {ev.detail}</span>}
                              </div>
                            ))}
                          </div>
                        </ScrollArea>
                      </div>
                    )}
                  </div>
                )}
              </div>

              {/* Right: Contracts tab */}
              <div className="min-h-0">
                <Tabs defaultValue="contracts" className="h-full flex flex-col">
                  <TabsList className="grid w-full grid-cols-2">
                    <TabsTrigger value="contracts">Contracts</TabsTrigger>
                    <TabsTrigger value="events">Events</TabsTrigger>
                  </TabsList>

                  <TabsContent value="contracts" className="flex-1 min-h-0">
                    <ScrollArea className="h-full">
                      <div className="p-3 space-y-2">
                        <div className="text-center text-muted-foreground text-sm py-8">
                          Select a project to see contracts
                        </div>
                      </div>
                    </ScrollArea>
                  </TabsContent>

                  <TabsContent value="events" className="flex-1 min-h-0">
                    <ScrollArea className="h-full">
                      <div className="p-3 space-y-1.5">
                        {job?.units?.flatMap((u: any) => u.events?.slice(-5).map((ev: any, i: number) => (
                          <div key={`${u.id}-${i}`} className="flex items-start gap-2 text-[10px]">
                            <span className="text-muted-foreground font-mono">{new Date(ev.time * 1000).toLocaleTimeString()}</span>
                            <span className="text-muted-foreground">[{u.id}]</span>
                            <span className="truncate">{ev.message}</span>
                          </div>
                        ))) || []}
                        {job?.events?.map((ev: any, i: number) => (
                          <div key={i} className="flex items-start gap-2 text-[10px]">
                            <span className="text-muted-foreground font-mono">{new Date(ev.time * 1000).toLocaleTimeString()}</span>
                            <span className="truncate">{ev.message}</span>
                            {ev.detail && <span className="text-muted-foreground/60"> — {ev.detail}</span>}
                          </div>
                        ))}
                        {!job?.units?.some((u: any) => u.events?.length) && !job?.events?.length && (
                          <div className="text-center text-muted-foreground text-sm py-8">No events yet</div>
                        )}
                      </div>
                    </ScrollArea>
                  </TabsContent>
                </Tabs>
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  );
}

export { ConductorTab as GamePage };
export default ConductorTab;
