import { useEffect, useState } from "react";
import { prosperFetch } from "@/lib/prosper";
import { usePersist } from "@/lib/usePersist";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Badge } from "@/components/ui/badge";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Switch } from "@/components/ui/switch";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { toast } from "sonner";
import { Play, GitBranch, Package, CheckCircle, XCircle, Clock, Download, Trash2, RefreshCw, ChevronRight, AlertTriangle, Shield, FileText, Terminal, Settings, Activity, Gamepad2, MessageSquareWarning, Wrench, FastForward, X } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";
import { JulesPanel, repairStateFrom } from "@/components/Jules";
import { GamePlayer, backendUrl } from "@/components/GamePlayer";

interface Unit {
  id: string;
  title: string;
  kind: string;
  status: string;
  depends_on: string[];
  contracts_out: string[];
  platform: string;
  genre: string;
  platform_layer: string;
  deliverables: string[];
  summary: string;
  patch_budget: number;
  priority: number;
  contracts_in: string[];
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
  service: Settings,
  frontend: Terminal,
  integration: AlertTriangle,
  infra: Shield,
  tests: CheckCircle,
};

interface UnitResult {
  state: string;
  verdicts?: Record<string, string>;
  notes?: string[];
  failed?: string[];
}
interface ServerEvent {
  id: number;
  kind: string;
  unit_id?: string | null;
  created_at?: string | null;
  payload?: Record<string, any>;
}

export function ConductorPage() {
  const [goal, setGoal] = usePersist("conductor_goal", "");
  const [constraints, setConstraints] = usePersist<string[]>("conductor_constraints", []);
  const [constraintInput, setConstraintInput] = usePersist("conductor_constraint_input", "");
  const [plan, setPlan] = usePersist<Plan | null>("conductor_plan", null);
  const [unitStates, setUnitStates] = usePersist<Record<string, string>>("conductor_unit_states", {});
  const [unitErrors, setUnitErrors] = usePersist<Record<string, string>>("conductor_unit_errors", {});
  const [planLoading, setPlanLoading] = useState(false);
  const [buildingUnit, setBuildingUnit] = useState<string | null>(null);
  const [selectedUnit, setSelectedUnit] = useState<Unit | null>(null);
  const [activeTab, setActiveTab] = useState("units");
  const [platform, setPlatform] = useState("phaser+js");
  const [genre, setGenre] = useState("platformer");
  const [multiplayer, setMultiplayer] = useState(false);
  const [autoApprove, setAutoApprove] = useState(false);
  const [unitResults, setUnitResults] = useState<Record<string, UnitResult>>({});
  const [events, setEvents] = useState<ServerEvent[]>([]);
  const [rebuilding, setRebuilding] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [playOpen, setPlayOpen] = useState(false);
  const [health, setHealth] = useState<{ stuck_building: string[]; awaiting_review: string[]; failed: string[] } | null>(null);
  const [unitDetail, setUnitDetail] = useState<any | null>(null);
  const [contractList, setContractList] = useState<any[]>([]);
  const [contractBody, setContractBody] = useState<{ id: string; body: string } | null>(null);
  const [problem, setProblem] = useState("");
  const [fixing, setFixing] = useState<"" | "regen" | "patch" | "continue">("");

  // Resolve the true playable index.html path for a build output.
  // The build output layout is nested (e.g. …/units/game-frontend/frontend/index.html)
  // rather than a single root index.html, so we probe a few known candidates.
  const candidatePlayPaths = (id: string) => [
    `/builds/${id}/units/index.html`,
    `/builds/${id}/units/game-frontend/frontend/index.html`,
    `/builds/${id}/units/frontend-game/frontend/index.html`,
    `/builds/${id}/units/frontend-game/frontend/game.html`,
    `/builds/${id}/index.html`,
  ];
  const [playUrl, setPlayUrl] = useState<string | null>(null);
  const [projects, setProjects] = useState<{ id: string; title: string; verdict: string | null; repairing: boolean; playable: boolean }[]>([]);
  const [lastPlayable, setLastPlayable] = useState<number | null>(null);

  const loadProjects = async () => {
    try {
      const res = await prosperFetch("/api/conductor/projects");
      setProjects(res.projects || []);
    } catch { /* toasted */ }
  };
  useEffect(() => { loadProjects(); }, []);

  const openProject = async (id: string) => {
    try {
      const status = await prosperFetch(`/api/conductor/status/${id}`);
      setPlan({
        spec: { id, title: status.title, one_liner: "", description: "", constraints: [], target_stack: {} },
        units: status.units,
        rationale: "",
      });
      const st: Record<string, string> = {};
      for (const u of status.units) st[u.id] = String(u.status || "PENDING").toUpperCase();
      setUnitStates(st);
      setUnitErrors({});
      setEvents([]);
      setPlayOpen(false);
      setLastPlayable(null);
    } catch { /* toasted */ }
  };

  // Live view: unit states and the event stream (drives the Jules panel).
  useEffect(() => {
    if (!plan) return;
    let stop = false;
    const tick = async () => {
      try {
        const [status, ev, hl] = await Promise.all([
          prosperFetch(`/api/conductor/status/${plan.spec.id}`),
          prosperFetch(`/api/conductor/events/${plan.spec.id}?limit=300`),
          prosperFetch(`/api/conductor/health/${plan.spec.id}`).catch(() => null),
        ]);
        if (stop) return;
        if (hl) setHealth(hl);
        const st: Record<string, string> = {};
        for (const u of status.units || []) st[u.id] = String(u.status || "PENDING").toUpperCase();
        setUnitStates(st);
        const list: ServerEvent[] = ev.events || [];
        setEvents(list);
        const play = list.find((e) => e.kind === "browser.play");
        if (play && play.payload?.verdict === "playable" && play.id !== lastPlayable) {
          if (lastPlayable !== null) toast.success(`${plan.spec.title} is playable`, { action: { label: "Play", onClick: () => findPlayable() } });
          setLastPlayable(play.id);
        }
      } catch { /* backend busy; next tick */ }
    };
    tick();
    const t = setInterval(tick, 6000);
    return () => { stop = true; clearInterval(t); };
  }, [plan?.spec.id, lastPlayable]);

  const repair = repairStateFrom(events);
  const latestPlay = events.find((e) => e.kind === "browser.play");
  const gamePlayable = latestPlay?.payload?.verdict === "playable";

  const findPlayable = async () => {
    if (!plan) return;
    // The backend already knows where the playable file is; ask it first. The /builds mount only answers GET, so probing uses GET too.
    const known = projects.find((x) => x.id === plan.spec.id) as { play_url?: string | null } | undefined;
    const fresh = known?.play_url ? known : (await prosperFetch("/api/conductor/projects").then((r) => (r.projects || []).find((x: any) => x.id === plan.spec.id)).catch(() => undefined));
    const candidates = [fresh?.play_url, ...candidatePlayPaths(plan.spec.id)].filter(Boolean) as string[];
    for (const p of candidates) {
      try {
        const r = await fetch(backendUrl(p), { method: "GET", cache: "no-store" });
        if (r.ok) { setPlayUrl(p); setPlayOpen(true); return; }
      } catch { /* keep probing */ }
    }
    toast.error("No playable HTML found in this build output");
  };

  const refreshVerification = async () => {
    if (!plan) return;
    setRefreshing(true);
    try {
      const [res, ev] = await Promise.all([
        prosperFetch(`/api/conductor/results/${plan.spec.id}`),
        prosperFetch(`/api/conductor/events/${plan.spec.id}?limit=100`),
      ]);
      setUnitResults(res.units || {});
      setEvents(ev.events || []);
    } catch (e: any) {
      console.warn("refreshVerification failed", e);
    } finally {
      setRefreshing(false);
    }
  };

  useEffect(() => {
    if (activeTab === "events") refreshVerification();
  }, [activeTab, plan?.spec.id]);

  const rebuildFresh = async () => {
    if (!plan) return;
    setRebuilding(true);
    try {
      const res = await prosperFetch("/api/conductor/rebuild", {
        method: "POST",
        body: JSON.stringify({ project_id: plan.spec.id }),
      });
      const status = await prosperFetch(`/api/conductor/status/${res.project_id}`);
      const freshPlan: Plan = {
        spec: {
          id: res.project_id,
          title: status.title,
          one_liner: "",
          description: "",
          constraints: [],
          target_stack: {}
        },
        units: status.units,
        rationale: ""
      };
      setPlan(freshPlan);
      const statesFromServer: Record<string, string> = {};
      for (const u of status.units) statesFromServer[u.id] = String(u.status || "PENDING").toUpperCase();
      setUnitStates(statesFromServer);
      setUnitErrors({});
      setUnitResults({});
      setEvents([]);
      toast.success(`Fresh rebuild queued — ${res.project_id.slice(0, 12)}…`);
    } catch (e: any) {
      toast.error(e.message || "Failed to start fresh rebuild");
    } finally {
      setRebuilding(false);
    }
  };

  const planProject = async () => {
    if (!goal.trim()) return;
    setPlanLoading(true);
    try {
      const res = await prosperFetch("/api/conductor/start", {
        method: "POST",
        body: JSON.stringify({
          title: goal.slice(0, 60) || "Untitled Project",
          description: goal.trim(),
          platform: platform,
          genre: genre,
          multiplayer: multiplayer,
          max_players: 4,
          auto_approve: autoApprove,
          constraints: constraints,
        }),
      });
      // The new API returns { job_id, system_count, systems, message }
      // Fetch the actual plan from the job
      if (res.project_id) {
        const status = await prosperFetch(`/api/conductor/status/${res.project_id}`);
        setPlan({
          spec: {
            id: res.project_id,
            title: status.title,
            one_liner: "",
            description: "",
            constraints: [],
            target_stack: {}
          },
          units: status.units,
          rationale: ""
        });
        const statesFromServer: Record<string, string> = {};
        for (const u of status.units) statesFromServer[u.id] = String(u.status || "PENDING").toUpperCase();
        setUnitStates(statesFromServer);
        setUnitErrors({});
      }
      toast.success(`Plan ready — ${res.system_count} systems queued`);
    } catch (e: any) {
      toast.error(e.message || "Failed to generate plan");
    } finally {
      setPlanLoading(false);
    }
  };

  const buildUnit = async (unitId: string) => {
    if (!plan) return;
    setBuildingUnit(unitId);
    setUnitStates((prev) => ({ ...prev, [unitId]: "BUILDING" }));
    try {
      const res = await prosperFetch("/api/conductor/approve", {
        method: "POST",
        body: JSON.stringify({ project_id: plan.spec.id, unit_id: unitId }),
      });
      // Poll for completion
      const status = await prosperFetch(`/api/conductor/status/${plan.spec.id}`);
      const updatedUnit = status.units.find((u: any) => u.id === unitId);
      const state = updatedUnit?.status || "DONE";
      setUnitStates((prev) => ({ ...prev, [unitId]: state }));
      if (updatedUnit?.error) setUnitErrors((prev) => ({ ...prev, [unitId]: updatedUnit.error }));
      toast[state === "DONE" || state === "APPROVED" ? "success" : "error"](`Unit ${unitId}: ${state}`);
    } catch (e: any) {
      setUnitStates((prev) => ({ ...prev, [unitId]: "FAILED" }));
      toast.error(e.message || "Build failed");
    } finally {
      setBuildingUnit(null);
    }
  };

  const buildAll = async () => {
    if (!plan) return;
    for (const unit of plan.units) {
      const state = unitStates[unit.id];
      if (state === "PENDING" || state === "READY") {
        await buildUnit(unit.id);
      }
    }
  };

  const approveUnit = async (unitId: string) => {
    if (!plan) return;
    try {
      await prosperFetch("/api/conductor/approve", {
        method: "POST",
        body: JSON.stringify({ project_id: plan.spec.id, unit_id: unitId }),
      });
      const status = await prosperFetch(`/api/conductor/status/${plan.spec.id}`);
      const updatedUnit = status.units.find((u: any) => u.id === unitId);
      setUnitStates((prev) => ({ ...prev, [unitId]: updatedUnit?.status || "APPROVED" }));
      toast.success(`Unit ${unitId} approved`);
    } catch (e: any) {
      toast.error(e.message || "Failed to approve");
    }
  };

  const rejectUnit = async (unitId: string) => {
    if (!plan) return;
    try {
      await prosperFetch("/api/conductor/reject", {
        method: "POST",
        body: JSON.stringify({ project_id: plan.spec.id, unit_id: unitId }),
      });
      const status = await prosperFetch(`/api/conductor/status/${plan.spec.id}`);
      const updatedUnit = status.units.find((u: any) => u.id === unitId);
      setUnitStates((prev) => ({ ...prev, [unitId]: updatedUnit?.status || "REJECTED" }));
      toast.success(`Unit ${unitId} rejected`);
    } catch (e: any) {
      toast.error(e.message || "Failed to reject");
    }
  };

  const replayUnit = async (unitId: string) => {
    if (!plan) return;
    try {
      await prosperFetch("/api/conductor/replay", {
        method: "POST",
        body: JSON.stringify({ project_id: plan.spec.id, unit_id: unitId }),
      });
      setUnitStates((prev) => ({ ...prev, [unitId]: "PENDING" }));
      toast.success(`Unit ${unitId} marked for rebuild`);
    } catch (e: any) {
      toast.error(e.message || "Failed to replay");
    }
  };

  const exportZip = async () => {
    if (!plan) return;
    try {
      const baseUrl = localStorage.getItem("prosper_baseUrl")?.replace(/\/$/, "");
      const secret = localStorage.getItem("prosper_secret");
      const res = await fetch(`${baseUrl}/api/conductor/download/${plan.spec.id}`, {
        headers: { "X-Prosper-Secret": secret || "" },
      });
      if (res.status === 410) {
        const d = await res.json().catch(() => ({}));
        throw new Error(`This build is not shippable yet: ${String(d?.detail?.reason || "it has not passed the playability check").replace(/_/g, " ")}`);
      }
      if (!res.ok) throw new Error(`Export failed: ${res.status}`);
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${plan.spec.id}.zip`;
      a.click();
      URL.revokeObjectURL(url);
      toast.success("ZIP downloaded");
    } catch (e: any) {
      toast.error(e.message || "Export failed");
    }
  };

  const refreshStatus = async () => {
    if (!plan) return;
    const status = await prosperFetch(`/api/conductor/status/${plan.spec.id}`);
    const st: Record<string, string> = {};
    for (const u of status.units || []) st[u.id] = String(u.status || "PENDING").toUpperCase();
    setUnitStates(st);
  };

  /** Continue a stalled build: regenerate whatever is pending, re-merge and re-check the game. */
  const continueBuild = async () => {
    if (!plan) return;
    setFixing("continue");
    try {
      await prosperFetch("/api/conductor/continue", { method: "POST", body: JSON.stringify({ project_id: plan.spec.id, unit_id: "" }) });
      toast.success("Build continued");
      await refreshStatus();
    } catch { /* toasted */ } finally { setFixing(""); }
  };

  /** Say what is wrong in plain words: Prosper picks the units that own it, re-arms them, then continues the build. */
  const sendFeedback = async () => {
    if (!plan || problem.trim().length < 5) return;
    setFixing("regen");
    try {
      const r = await prosperFetch(`/api/conductor/feedback/${plan.spec.id}`, { method: "POST", body: JSON.stringify({ feedback: problem.trim() }) });
      toast.success(`Regenerating: ${(r.units_to_regen || []).join(", ") || "no units matched"}`);
      await prosperFetch("/api/conductor/continue", { method: "POST", body: JSON.stringify({ project_id: plan.spec.id, unit_id: "" }) });
      setProblem("");
      await refreshStatus();
    } catch { /* toasted */ } finally { setFixing(""); }
  };

  /** Quick patch: edit the merged scene directly and re-check it, without regenerating units. */
  const quickPatch = async () => {
    if (!plan || problem.trim().length < 5) return;
    setFixing("patch");
    try {
      const r = await prosperFetch(`/api/conductor/fix/${plan.spec.id}`, { method: "POST", body: JSON.stringify({ feedback: problem.trim(), max_attempts: 3 }) });
      toast[r?.playable || r?.verdict === "playable" ? "success" : "message"](r?.message || "Patch attempted");
      setProblem("");
    } catch { /* toasted */ } finally { setFixing(""); }
  };

  const openContracts = async () => {
    if (!plan) return;
    try {
      const r = await prosperFetch(`/api/conductor/contracts/${plan.spec.id}`);
      setContractList(r.contracts || []);
    } catch { /* toasted */ }
  };
  const openContract = async (id: string) => {
    if (!plan) return;
    try {
      const r = await prosperFetch(`/api/conductor/contract/${plan.spec.id}/${id}`);
      setContractBody({ id, body: r.body });
    } catch { /* toasted */ }
  };
  useEffect(() => { if (activeTab === "contracts") openContracts(); }, [activeTab, plan?.spec.id]);

  const addConstraint = () => {
    if (constraintInput.trim()) {
      setConstraints([...constraints, constraintInput.trim()]);
      setConstraintInput("");
    }
  };

  const selectUnit = async (unit: Unit) => {
    if (selectedUnit?.id === unit.id) { setSelectedUnit(null); setUnitDetail(null); return; }
    setSelectedUnit(unit);
    setUnitDetail(null);
    if (!plan) return;
    try { setUnitDetail(await prosperFetch(`/api/conductor/unit/${plan.spec.id}/${unit.id}`)); } catch { /* toasted */ }
  };

  const doneCount = Object.values(unitStates).filter((s) => s === "DONE" || s === "APPROVED").length;
  const totalUnits = plan?.units?.length || 0;
  const runningCount = Object.values(unitStates).filter((s) => s === "BUILDING" || s === "RUNNING").length;
  const awaitingCount = Object.values(unitStates).filter((s) => s === "AWAITING_REVIEW").length;
  const failedCount = Object.values(unitStates).filter((s) => s === "FAILED").length;

  const getStatusColor = (status: string) => STATUS_COLORS[status] || "bg-muted text-muted-foreground";

  const verificationChips = (res?: UnitResult, unitId?: string) => {
    if (!res || !res.verdicts || Object.keys(res.verdicts).length === 0) return null;
    const notes = res.notes?.join(" · ") || (unitId ? `Unit ${unitId}: build result` : "");
    return (
      <div className="flex flex-wrap gap-1 mt-1.5" title={notes}>
        {Object.entries(res.verdicts).map(([stage, verdict]) => {
          let cls = "bg-slate-500/20 text-slate-400";
          if (verdict === "APPROVED" || verdict === "AUTO_APPROVED") cls = "bg-green-500/20 text-green-400";
          else if (verdict === "PARKED") cls = "bg-amber-500/20 text-amber-400";
          else if (verdict === "REJECTED" || verdict === "FAILED" || verdict === "HARD") cls = "bg-red-500/20 text-red-400";
          else if (verdict === "SOFT") cls = "bg-yellow-500/20 text-yellow-400";
          return (
            <span key={stage} className={`text-[9px] px-1.5 py-0.5 rounded-full font-mono uppercase ${cls}`}>
              {stage} {verdict}
            </span>
          );
        })}
        {res.failed && res.failed.length > 0 && (
          <span className="text-[9px] px-1.5 py-0.5 rounded-full font-mono uppercase bg-red-500/20 text-red-400">
            failed: {res.failed.join(",")}
          </span>
        )}
      </div>
    );
  };

  return (
    <div className="flex h-full gap-4">
      {/* Left Sidebar - Project Config */}
      <div className="w-80 flex flex-col gap-3 shrink-0">
        <div className="space-y-1">
          <Label className="text-xs text-muted-foreground">Open a project</Label>
          <Select value={plan?.spec.id || ""} onValueChange={openProject} onOpenChange={(o) => o && loadProjects()}>
            <SelectTrigger className="h-8 text-xs"><SelectValue placeholder="Choose a build…" /></SelectTrigger>
            <SelectContent>
              {projects.slice(0, 60).map((p) => (
                <SelectItem key={p.id} value={p.id} className="text-xs">
                  {p.playable ? "▶ " : p.repairing ? "🔧 " : ""}{p.title} <span className="opacity-50 font-mono">{p.id.slice(0, 8)}</span>
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        <div className="space-y-1">
          <Label className="text-xs text-muted-foreground">What should the game be?</Label>
          <Textarea
            value={goal}
            onChange={(e) => setGoal(e.target.value)}
            placeholder="e.g. A neon twin-stick shooter where each wave rewrites one rule"
            className="resize-none text-sm min-h-24"
          />
        </div>

        <div className="space-y-1">
          <Label className="text-xs text-muted-foreground">Must-haves</Label>
          <div className="flex gap-1.5">
            <Input
              value={constraintInput}
              onChange={(e) => setConstraintInput(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && addConstraint()}
              placeholder="e.g. Works on a phone"
              className="text-xs h-8"
            />
            <Button size="sm" variant="outline" onClick={addConstraint} className="h-8 text-xs px-2">Add</Button>
          </div>
          {constraints.length > 0 && (
            <div className="flex flex-wrap gap-1 mt-1">
              {constraints.map((c, i) => (
                <span key={i} className="flex items-center gap-1 bg-primary/10 text-primary text-[10px] px-2 py-0.5 rounded-full">
                  {c}
                  <button onClick={() => setConstraints(constraints.filter((_, j) => j !== i))} className="opacity-60 hover:opacity-100">×</button>
                </span>
              ))}
            </div>
          )}
        </div>

        <div className="grid grid-cols-2 gap-2">
          <div className="space-y-1">
            <Label className="text-xs">Platform</Label>
            <Select value={platform} onValueChange={setPlatform}>
              <SelectTrigger className="h-8 text-xs"><SelectValue /></SelectTrigger>
              <SelectContent>
                <SelectItem value="phaser+js" className="text-xs">2D web (Phaser)</SelectItem>
                <SelectItem value="threejs" className="text-xs">3D web (three.js)</SelectItem>
                <SelectItem value="godot+gdscript" className="text-xs" disabled>Godot — coming soon</SelectItem>
                <SelectItem value="roblox+lua" className="text-xs" disabled>Roblox — coming soon</SelectItem>
              </SelectContent>
            </Select>
          </div>
          <div className="space-y-1">
            <Label className="text-xs">Genre</Label>
            <Select value={genre} onValueChange={setGenre}>
              <SelectTrigger className="h-8 text-xs"><SelectValue /></SelectTrigger>
              <SelectContent>
                <SelectItem value="rpg" className="text-xs">RPG</SelectItem>
                <SelectItem value="shooter" className="text-xs">Shooter</SelectItem>
                <SelectItem value="platformer" className="text-xs">Platformer</SelectItem>
                <SelectItem value="tycoon" className="text-xs">Tycoon</SelectItem>
                <SelectItem value="survival" className="text-xs">Survival</SelectItem>
                <SelectItem value="adventure" className="text-xs">Adventure</SelectItem>
                <SelectItem value="simulation" className="text-xs">Simulation</SelectItem>
                <SelectItem value="strategy" className="text-xs">Strategy</SelectItem>
              </SelectContent>
            </Select>
          </div>
        </div>

        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Switch id="cond-mp" checked={multiplayer} onCheckedChange={setMultiplayer} />
            <Label htmlFor="cond-mp" className="cursor-pointer text-xs">Multiplayer</Label>
          </div>
          <div className="flex items-center gap-2">
            <Switch id="cond-aa" checked={autoApprove} onCheckedChange={setAutoApprove} />
            <Label htmlFor="cond-aa" className="cursor-pointer text-xs">Auto-approve</Label>
          </div>
        </div>

        <Button onClick={planProject} disabled={planLoading || !goal.trim()} className="gap-2 w-full">
          <GitBranch className="w-4 h-4" />
          {planLoading ? "Starting…" : "Start build"}
        </Button>

        {plan && (
          <div className="border-t pt-3 space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-xs font-mono text-muted-foreground">Project: {plan.spec.id.slice(0, 12)}…</span>
              <Badge variant="outline" className="text-[10px]">{doneCount}/{totalUnits} done</Badge>
            </div>

            {totalUnits > 0 && (
              <div className="w-full bg-muted rounded-full h-1.5">
                <div
                  className="bg-primary h-1.5 rounded-full transition-all"
                  style={{ width: `${(doneCount / totalUnits) * 100}%` }}
                />
              </div>
            )}

            {awaitingCount > 0 && (
              <div className="flex items-center gap-1.5 text-[10px] bg-amber-500/10 border border-amber-500/20 rounded-lg px-2 py-1.5">
                <AlertTriangle className="w-3 h-3 text-amber-400" />
                <span>{awaitingCount} unit{awaitingCount > 1 ? "s" : ""} awaiting gate review</span>
              </div>
            )}
            {failedCount > 0 && (
              <div className="flex items-center gap-1.5 text-[10px] bg-red-500/10 border border-red-500/20 rounded-lg px-2 py-1.5">
                <XCircle className="w-3 h-3 text-red-400" />
                <span>{failedCount} unit{failedCount > 1 ? "s" : ""} failed — stuck, auto-reset next cycle</span>
              </div>
            )}

            {health && health.stuck_building.length > 0 && (
              <div className="flex items-center gap-1.5 text-[10px] bg-blue-500/10 border border-blue-500/20 rounded-lg px-2 py-1.5">
                <Clock className="w-3 h-3 text-blue-400" />
                <span>{health.stuck_building.length} building: {health.stuck_building.slice(0, 3).join(", ")}</span>
              </div>
            )}

            <Button size="sm" variant="outline" className="w-full text-xs gap-1.5" onClick={refreshVerification} disabled={refreshing || !plan}>
              <Activity className={`w-3 h-3 ${refreshing ? "animate-spin" : ""}`} />
              {refreshing ? "Refreshing…" : "Refresh Verification"}
            </Button>

            <div className="flex gap-2">
              <Button size="sm" variant="outline" className="flex-1 text-xs gap-1" onClick={buildAll} disabled={!!buildingUnit}>
                <Play className="w-3 h-3" />
                Build All
              </Button>
              <Button size="sm" variant="outline" className="flex-1 text-xs gap-1" onClick={exportZip} disabled={doneCount === 0}>
                <Download className="w-3 h-3" />
                Export ZIP
              </Button>
            </div>

            <Button size="sm" variant={gamePlayable ? "default" : "outline"} className="w-full text-xs gap-1.5" onClick={() => playOpen ? setPlayOpen(false) : findPlayable()} disabled={doneCount === 0 && !gamePlayable}>
              <Gamepad2 className={`w-3 h-3 ${playOpen ? "text-green-400" : ""}`} />
              {playOpen ? "Close Game Preview" : "Play in Browser"}
            </Button>

            <Button size="sm" variant="outline" className="w-full text-xs gap-1 text-amber-400/90" onClick={rebuildFresh} disabled={rebuilding || !plan}>
              <RefreshCw className={`w-3 h-3 ${rebuilding ? "animate-spin" : ""}`} />
              {rebuilding ? "Queuing fresh rebuild…" : "Rebuild Fresh (new project)"}
            </Button>

            <Button size="sm" variant="outline" className="w-full text-xs gap-1.5" onClick={continueBuild} disabled={!!fixing}>
              <FastForward className={`w-3 h-3 ${fixing === "continue" ? "animate-pulse" : ""}`} />
              {fixing === "continue" ? "Continuing…" : "Continue build"}
            </Button>

            <div className="rounded-xl border p-3 space-y-2">
              <Label className="text-xs flex items-center gap-1.5"><MessageSquareWarning className="w-3.5 h-3.5 text-primary" /> Something wrong with the game?</Label>
              <Textarea value={problem} onChange={(e) => setProblem(e.target.value)} placeholder="e.g. The enemies can't be killed" className="resize-none text-xs min-h-16" />
              <div className="flex gap-2">
                <Button size="sm" className="flex-1 text-xs gap-1" onClick={sendFeedback} disabled={!!fixing || problem.trim().length < 5}>
                  <RefreshCw className={`w-3 h-3 ${fixing === "regen" ? "animate-spin" : ""}`} /> Fix it
                </Button>
                <Button size="sm" variant="outline" className="flex-1 text-xs gap-1" onClick={quickPatch} disabled={!!fixing || problem.trim().length < 5} title="Patch the finished scene directly, faster but narrower">
                  <Wrench className={`w-3 h-3 ${fixing === "patch" ? "animate-pulse" : ""}`} /> Quick patch
                </Button>
              </div>
            </div>

            <Button
              size="sm"
              variant="ghost"
              className="w-full text-xs text-muted-foreground gap-1"
              onClick={() => { setPlan(null); setUnitStates({}); setUnitErrors({}); }}
            >
              <Trash2 className="w-3 h-3" /> Clear Plan
            </Button>
          </div>
        )}
      </div>

      {/* Main Content - Units Tabs */}
      <div className="flex-1 flex flex-col min-h-0">
        {/* In-browser game player: above the tabs so it is the first thing seen */}
        {playOpen && playUrl && plan && (
          <div className="mb-3 scroll-mt-20" ref={(el) => { el?.scrollIntoView({ behavior: "smooth", block: "start" }); }}>
            <GamePlayer src={playUrl} title={plan.spec.title} onClose={() => setPlayOpen(false)} />
          </div>
        )}
        <AnimatePresence>
          {repair && <JulesPanel state={repair} onPlay={gamePlayable ? () => findPlayable() : undefined} />}
        </AnimatePresence>
        <Tabs defaultValue="units" className="flex-1 flex flex-col min-h-0" onValueChange={setActiveTab}>
          <TabsList className="self-start mb-3">
            <TabsTrigger value="units">Units {plan && `(${totalUnits})`}</TabsTrigger>
            <TabsTrigger value="rationale">Rationale</TabsTrigger>
            <TabsTrigger value="spec">Spec</TabsTrigger>
            <TabsTrigger value="contracts">Contracts</TabsTrigger>
            <TabsTrigger value="events">Events</TabsTrigger>
          </TabsList>

          {/* Units Tab */}
          <TabsContent value="units" className="flex-1 min-h-0 mt-0">
            <ScrollArea className="h-full">
              {!plan ? (
                <div className="flex flex-col items-center justify-center h-48 text-muted-foreground opacity-40 gap-3">
                  <Package className="w-10 h-10" />
                  <p className="text-sm">Describe your game and start a build</p>
                  <p className="text-xs">Conductor splits it into systems, builds each one, then plays the result to check it works</p>
                </div>
              ) : (
                <div className="space-y-2 pr-2">
                  {selectedUnit && (
                    <div className="rounded-xl border border-primary/30 bg-primary/5 p-4 text-xs space-y-2">
                      <div className="flex items-center gap-2">
                        <span className="font-medium text-sm">{selectedUnit.title || selectedUnit.id}</span>
                        <button className="ml-auto text-muted-foreground hover:text-foreground" onClick={() => { setSelectedUnit(null); setUnitDetail(null); }} aria-label="Close details"><X className="h-3.5 w-3.5" /></button>
                      </div>
                      {!unitDetail ? <div className="text-muted-foreground">Loading…</div> : (
                        <>
                          <p className="text-muted-foreground">{unitDetail.summary}</p>
                          {unitDetail.deliverables?.length > 0 && <div><span className="text-muted-foreground">Deliverables: </span>{unitDetail.deliverables.join(", ")}</div>}
                          {unitDetail.contracts_in?.length > 0 && <div><span className="text-muted-foreground">Uses: </span>{unitDetail.contracts_in.join(", ")}</div>}
                          {(unitDetail.events || []).slice(0, 6).map((e: any, i: number) => (
                            <div key={i} className="font-mono text-[10px] text-muted-foreground">{String(e.kind || "")} {e.created_at ? `· ${new Date(e.created_at).toLocaleTimeString()}` : ""}</div>
                          ))}
                        </>
                      )}
                    </div>
                  )}
                  <AnimatePresence>
                    {plan.units.map((unit, i) => {
                      const state = String(unitStates[unit.id] || unit.status || "PENDING").toUpperCase();
                      const isBuilding = buildingUnit === unit.id;
                      const isSelected = selectedUnit?.id === unit.id;

                      return (
                        <motion.div
                          key={unit.id}
                          initial={{ opacity: 0, y: 8 }}
                          animate={{ opacity: 1, y: 0 }}
                          transition={{ delay: i * 0.05 }}
                          onClick={() => selectUnit(unit)}
                          className={`border rounded-xl p-4 bg-card flex items-start gap-4 transition-colors ${isSelected ? "ring-1 ring-primary/50 bg-primary/5" : "hover:bg-muted/50"} cursor-pointer`}
                        >
                          <div className="mt-0.5">
                            {isBuilding ? (
                              <RefreshCw className="w-4 h-4 text-blue-400 animate-spin" />
                            ) : state === "DONE" || state === "APPROVED" ? (
                              <CheckCircle className="w-4 h-4 text-green-400" />
                            ) : state === "FAILED" || state === "REJECTED" ? (
                              <XCircle className="w-4 h-4 text-red-400" />
                            ) : state === "AWAITING_REVIEW" ? (
                              <AlertTriangle className="w-4 h-4 text-amber-400" />
                            ) : state === "BLOCKED" ? (
                              <Shield className="w-4 h-4 text-slate-400" />
                            ) : (
                              <Clock className="w-4 h-4 text-muted-foreground" />
                            )}
                          </div>
                          <div className="flex-1 min-w-0">
                            <div className="flex items-center gap-2 mb-1">
                              <span className="font-medium text-sm truncate">{unit.title || unit.id}</span>
                              <Badge variant="outline" className="text-[10px] shrink-0">{unit.kind}</Badge>
                              <Badge variant="outline" className="text-[10px] shrink-0">{unit.platform_layer}</Badge>
                              <span className={`text-[10px] px-1.5 py-0.5 rounded-full shrink-0 ${getStatusColor(state)}`}>
                                {state}
                              </span>
                            </div>
                            {unit.summary && <p className="text-xs text-muted-foreground line-clamp-1">{unit.summary}</p>}
                            {unit.depends_on.length > 0 && (
                              <div className="text-[10px] text-muted-foreground mt-1">
                                depends on: {unit.depends_on.join(", ")}
                              </div>
                            )}
                            {unit.contracts_out.length > 0 && (
                              <div className="text-[10px] text-muted-foreground mt-1">
                                contracts: {unit.contracts_out.join(", ")}
                              </div>
                            )}
                            {unitErrors[unit.id] && (
                              <p className="text-xs text-red-400 font-mono mt-1 truncate">{unitErrors[unit.id]}</p>
                            )}
                            {verificationChips(unitResults[unit.id], unit.id)}
                          </div>
                          <div className="flex flex-col items-end gap-1 shrink-0">
                            {state === "PENDING" || state === "READY" ? (
                              <Button
                                size="sm"
                                variant="outline"
                                className="text-xs shrink-0"
                                disabled={isBuilding || !!buildingUnit}
                                onClick={(e) => { e.stopPropagation(); buildUnit(unit.id); }}
                              >
                                {isBuilding ? "Building..." : "Build"}
                              </Button>
                            ) : state === "AWAITING_REVIEW" ? (
                              <div className="flex flex-col gap-1">
                                <Button size="sm" className="text-xs gap-1" onClick={(e) => { e.stopPropagation(); approveUnit(unit.id); }}>
                                  <CheckCircle className="w-3 h-3" /> Approve
                                </Button>
                                <Button size="sm" variant="outline" className="text-xs" onClick={(e) => { e.stopPropagation(); rejectUnit(unit.id); }}>
                                  <XCircle className="w-3 h-3" /> Reject
                                </Button>
                              </div>
                            ) : state === "DONE" || state === "APPROVED" ? (
                              <Button size="sm" variant="outline" className="text-xs shrink-0" onClick={(e) => { e.stopPropagation(); replayUnit(unit.id); }}>
                                <RefreshCw className="w-3 h-3" /> Rebuild
                              </Button>
                            ) : state === "FAILED" || state === "REJECTED" ? (
                              <Button size="sm" variant="outline" className="text-xs shrink-0" onClick={(e) => { e.stopPropagation(); replayUnit(unit.id); }}>
                                <RefreshCw className="w-3 h-3" /> Retry
                              </Button>
                            ) : (
                              <span className="text-[10px] text-muted-foreground shrink-0">building…</span>
                            )}
                          </div>
                        </motion.div>
                      );
                    })}
                  </AnimatePresence>
                </div>
              )}
            </ScrollArea>
          </TabsContent>

          {/* Rationale Tab */}
          <TabsContent value="rationale" className="flex-1 min-h-0 mt-0 border rounded-xl bg-card overflow-hidden">
            <ScrollArea className="h-full p-4">
              {plan?.rationale ? (
                <p className="text-sm text-muted-foreground leading-relaxed whitespace-pre-wrap">{plan.rationale}</p>
              ) : (
                <div className="text-center text-muted-foreground text-sm py-20 opacity-40">Generate a plan to see the rationale</div>
              )}
            </ScrollArea>
          </TabsContent>

          {/* Spec Tab */}
          <TabsContent value="spec" className="flex-1 min-h-0 mt-0 border rounded-xl bg-card overflow-hidden">
            <ScrollArea className="h-full p-4">
              {plan?.spec ? (
                <pre className="text-xs font-mono text-foreground/80 whitespace-pre-wrap">{JSON.stringify(plan.spec, null, 2)}</pre>
              ) : (
                <div className="text-center text-muted-foreground text-sm py-20 opacity-40">No spec yet</div>
              )}
            </ScrollArea>
          </TabsContent>

          {/* Contracts Tab */}
          <TabsContent value="contracts" className="flex-1 min-h-0 mt-0">
            <ScrollArea className="h-full p-4">
              {!plan ? (
                <div className="text-center text-muted-foreground text-sm py-20 opacity-40">Start a build to see contracts</div>
              ) : contractList.length === 0 ? (
                <div className="text-center text-muted-foreground text-sm py-20 opacity-40">No contracts yet</div>
              ) : (
                <div className="space-y-2">
                  {contractList.map((c) => (
                    <button key={c.id} onClick={() => openContract(c.id)} className="w-full text-left border rounded-xl p-3 bg-card hover:border-primary/40 transition-colors">
                      <div className="flex items-center gap-2">
                        <FileText className="w-4 h-4 text-primary" />
                        <span className="font-mono text-xs">{c.id}</span>
                        <Badge variant="outline" className="text-[10px] ml-auto">{c.kind} · v{c.version}</Badge>
                      </div>
                      {c.owner_unit && <div className="text-[10px] text-muted-foreground mt-1">owned by {c.owner_unit}</div>}
                      {contractBody && contractBody.id === c.id && <pre className="mt-2 max-h-72 overflow-auto rounded-lg bg-muted p-2.5 font-mono text-[11px] whitespace-pre-wrap">{contractBody.body}</pre>}
                    </button>
                  ))}
                </div>
              )}
            </ScrollArea>
          </TabsContent>

          {/* Events Tab */}
          <TabsContent value="events" className="flex-1 min-h-0 mt-0 border rounded-xl bg-card overflow-hidden">
            <div className="flex items-center justify-between px-4 pt-3">
              <span className="text-xs text-muted-foreground">Live build + verification event stream (newest first)</span>
              <Button size="sm" variant="ghost" className="text-xs gap-1" onClick={refreshVerification} disabled={refreshing}>
                <Activity className={`w-3 h-3 ${refreshing ? "animate-spin" : ""}`} />
                Refresh
              </Button>
            </div>
            <ScrollArea className="h-full p-4">
              {!plan ? (
                <div className="text-center text-muted-foreground text-sm py-20 opacity-40">Generate a plan to see events</div>
              ) : events.length === 0 ? (
                <div className="text-center text-muted-foreground text-sm py-20 opacity-40">No events yet — build units to see the stream</div>
              ) : (
                <div className="space-y-1.5">
                  {events.map(ev => {
                    const kind = ev.kind;
                    const t = ev.created_at ? new Date(ev.created_at).toLocaleTimeString() : "";
                    const payload = ev.payload ? JSON.stringify(ev.payload) : "";
                    let dotCls = "bg-slate-400";
                    if (kind.includes("fail") || kind.includes("security_fail") || kind.includes("reject")) dotCls = "bg-red-400";
                    else if (kind.includes("start") || kind.includes("stale")) dotCls = "bg-blue-400";
                    else if (kind.includes("approve") || kind.includes("built") || kind.includes("complete")) dotCls = "bg-green-400";
                    else if (kind.includes("review") || kind.includes("quarantin") || kind.includes("contract")) dotCls = "bg-amber-400";
                    let label = kind.replace(/\./g, " · ");
                    if (ev.unit_id) label += ` · ${ev.unit_id}`;
                    return (
                      <div key={ev.id} className="flex items-start gap-2.5 border rounded-lg px-3 py-2 bg-card/60">
                        <span className={`w-2 h-2 rounded-full mt-1.5 shrink-0 ${dotCls}`} />
                        <div className="flex-1 min-w-0">
                          <div className="flex items-center gap-2">
                            <span className="font-mono text-[11px] text-foreground/90 shrink-0">{label}</span>
                            {t && <span className="text-[10px] text-muted-foreground ml-auto shrink-0">{t}</span>}
                          </div>
                          {payload && payload !== "{}" && (
                            <pre className="text-[10px] font-mono text-muted-foreground mt-1 whitespace-pre-wrap break-words">{payload}</pre>
                          )}
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </ScrollArea>
          </TabsContent>
        </Tabs>

      </div>
    </div>
  );
}