import { useState } from "react";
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
import { Play, GitBranch, Package, CheckCircle, XCircle, Clock, Download, Trash2, RefreshCw, ChevronRight, AlertTriangle, Shield, FileText, Terminal, Settings } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";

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
  const [platform, setPlatform] = useState("godot+gdscript");
  const [genre, setGenre] = useState("rpg");
  const [multiplayer, setMultiplayer] = useState(false);
  const [autoApprove, setAutoApprove] = useState(false);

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
        for (const u of status.units) statesFromServer[u.id] = u.status || "PENDING";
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

  const addConstraint = () => {
    if (constraintInput.trim()) {
      setConstraints([...constraints, constraintInput.trim()]);
      setConstraintInput("");
    }
  };

  const selectUnit = (unit: Unit) => {
    setSelectedUnit(unit);
  };

  const doneCount = Object.values(unitStates).filter((s) => s === "DONE" || s === "APPROVED").length;
  const totalUnits = plan?.units?.length || 0;
  const runningCount = Object.values(unitStates).filter((s) => s === "BUILDING" || s === "RUNNING").length;
  const awaitingCount = Object.values(unitStates).filter((s) => s === "AWAITING_REVIEW").length;
  const failedCount = Object.values(unitStates).filter((s) => s === "FAILED").length;

  const getStatusColor = (status: string) => STATUS_COLORS[status] || "bg-muted text-muted-foreground";

  return (
    <div className="flex h-full gap-4">
      {/* Left Sidebar - Project Config */}
      <div className="w-80 flex flex-col gap-3 shrink-0">
        <div className="space-y-1">
          <Label className="text-xs text-muted-foreground">Project Goal</Label>
          <Textarea
            value={goal}
            onChange={(e) => setGoal(e.target.value)}
            placeholder="e.g. Build a SaaS dashboard with auth, billing, and analytics in React + FastAPI"
            className="resize-none text-sm min-h-24"
          />
        </div>

        <div className="space-y-1">
          <Label className="text-xs text-muted-foreground">Constraints</Label>
          <div className="flex gap-1.5">
            <Input
              value={constraintInput}
              onChange={(e) => setConstraintInput(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && addConstraint()}
              placeholder="e.g. Use PostgreSQL"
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
                <SelectItem value="godot+gdscript" className="text-xs">Godot (GDScript)</SelectItem>
                <SelectItem value="roblox+lua" className="text-xs">Roblox (Lua)</SelectItem>
                <SelectItem value="phaser+js" className="text-xs">Phaser (JS)</SelectItem>
                <SelectItem value="pygame" className="text-xs">Pygame (Python)</SelectItem>
                <SelectItem value="unity+csharp" className="text-xs">Unity (C#)</SelectItem>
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
          {planLoading ? "Planning..." : "Generate Plan"}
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
                  <p className="text-sm">Describe your project and generate a plan</p>
                  <p className="text-xs">Conductor will decompose it into buildable units with dependencies</p>
                </div>
              ) : (
                <div className="space-y-2 pr-2">
                  <AnimatePresence>
                    {plan.units.map((unit, i) => {
                      const state = unitStates[unit.id] || unit.status || "PENDING";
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
                <div className="text-center text-muted-foreground text-sm py-20 opacity-40">Generate a plan to see contracts</div>
              ) : (
                <div className="space-y-2">
                  {plan.units.map(unit => {
                    if (unit.contracts_out.length === 0) return null;
                    return (
                      <div key={unit.id} className="border rounded-xl p-4 bg-card">
                        <div className="flex items-center gap-2 mb-2">
                          <FileText className="w-4 h-4 text-purple-400" />
                          <span className="font-medium text-sm">{unit.title}</span>
                          <Badge variant="outline" className="text-[10px] ml-auto">{unit.contracts_out.length} contracts</Badge>
                        </div>
                        <div className="flex flex-wrap gap-1 mt-2">
                          {unit.contracts_out.map(c => (
                            <span key={c} className="text-[10px] px-2 py-0.5 bg-purple-500/10 text-purple-400 border border-purple-500/20 rounded">{c}</span>
                          ))}
                        </div>
                      </div>
                    )
                  })}

                  {plan.units.every(u => u.contracts_out.length === 0) && (
                    <div className="text-center text-muted-foreground text-sm py-20 opacity-40">No contracts generated yet</div>
                  )}
                </div>
              )}
            </ScrollArea>
          </TabsContent>

          {/* Events Tab */}
          <TabsContent value="events" className="flex-1 min-h-0 mt-0 border rounded-xl bg-card overflow-hidden">
            <ScrollArea className="h-full p-4">
              {!plan ? (
                <div className="text-center text-muted-foreground text-sm py-20 opacity-40">Generate a plan to see events</div>
              ) : (
                <div className="space-y-2">
                  {plan.units.map(unit => {
                    const hasEvents = unitStates[unit.id];
                    if (!hasEvents) return null;
                    const state = unitStates[unit.id];
                    return (
                      <div key={unit.id} className="border rounded-xl p-4 bg-card">
                        <div className="flex items-center gap-2 mb-2">
                          <span className="font-medium text-sm">{unit.title}</span>
                          <Badge variant="outline" className="text-[10px]">{unit.kind}</Badge>
                          <span className={`text-[10px] px-1.5 py-0.5 rounded-full ${getStatusColor(state)}`}>{state}</span>
                        </div>
                        <div className="flex flex-col gap-1 ml-5 text-xs">
                          {unitErrors[unit.id] && <p className="text-red-400 font-mono">{unitErrors[unit.id]}</p>}
                          {unit.depends_on.length > 0 && <p className="text-muted-foreground">Depends on: {unit.depends_on.join(", ")}</p>}
                          {unit.contracts_out.length > 0 && <p className="text-muted-foreground">Contracts: {unit.contracts_out.join(", ")}</p>}
                          <p className="text-muted-foreground">Platform: {unit.platform} · Genre: {unit.genre} · Layer: {unit.platform_layer}</p>
                        </div>
                      </div>
                    );
                  })}
                  {plan.units.every(u => !unitStates[u.id]) && (
                    <div className="text-center text-muted-foreground text-sm py-20 opacity-40">Build units to see event stream</div>
                  )}
                </div>
              )}
            </ScrollArea>
          </TabsContent>
        </Tabs>
      </div>
    </div>
  );
}