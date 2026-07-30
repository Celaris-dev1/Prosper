import { useState } from "react";
import { prosperFetch } from "@/lib/prosper";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Card, CardContent } from "@/components/ui/card";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Badge } from "@/components/ui/badge";
import { Separator } from "@/components/ui/separator";
import {
  Search, FileText, Film, Box, Clapperboard, Play, RefreshCw,
  CheckCircle2, Circle, Loader2, ChevronDown, ChevronUp, Zap, Video
} from "lucide-react";
import { toast } from "sonner";

type StepStatus = "idle" | "running" | "done" | "error";

interface StepState {
  status: StepStatus;
  result: any;
  open: boolean;
}

const STEP_DEFS = [
  { id: "research",  label: "Research",       icon: Search,      desc: "Find angles, trends & competitor data for your topic" },
  { id: "script",    label: "Script",          icon: FileText,    desc: "Generate full script with hook, body & CTA" },
  { id: "titles",    label: "Titles & Hooks",  icon: Zap,         desc: "Generate viral title options and scroll-stopping hooks" },
  { id: "broll",     label: "B-Roll",          icon: Film,        desc: "Search stock footage that matches your script" },
  { id: "export",    label: "CapCut Export",   icon: Clapperboard,desc: "Generate a ready-to-open CapCut project file" },
];

function stepIcon(status: StepStatus, Icon: any) {
  if (status === "running") return <Loader2 className="h-5 w-5 animate-spin text-primary" />;
  if (status === "done")    return <CheckCircle2 className="h-5 w-5 text-green-500" />;
  if (status === "error")   return <Circle className="h-5 w-5 text-destructive" />;
  return <Icon className="h-5 w-5 text-muted-foreground" />;
}

function ResultBlock({ data }: { data: any }) {
  if (!data) return null;
  if (typeof data === "string") {
    return <pre className="text-xs whitespace-pre-wrap font-mono">{data}</pre>;
  }
  const text = data.result || data.script || data.content || data.summary || data.output;
  if (typeof text === "string") {
    return <pre className="text-xs whitespace-pre-wrap font-mono">{text}</pre>;
  }
  if (Array.isArray(data.clips || data.results || data.videos)) {
    const items = data.clips || data.results || data.videos;
    return (
      <div className="flex flex-col gap-2">
        {items.slice(0, 8).map((item: any, i: number) => (
          <div key={i} className="p-2 rounded bg-muted/50 text-xs">
            <div className="font-medium">{item.title || item.name || item.description || `Item ${i + 1}`}</div>
            {item.url && <a href={item.url} target="_blank" rel="noreferrer" className="text-primary underline truncate block">{item.url}</a>}
            {item.duration && <span className="text-muted-foreground">Duration: {item.duration}s</span>}
          </div>
        ))}
      </div>
    );
  }
  if (Array.isArray(data.titles || data.hooks)) {
    const items = data.titles || data.hooks;
    return (
      <div className="flex flex-col gap-1.5">
        {items.map((item: any, i: number) => (
          <div key={i} className="p-2 rounded bg-muted/50 text-xs font-medium">
            {typeof item === "string" ? item : item.title || item.hook || JSON.stringify(item)}
          </div>
        ))}
      </div>
    );
  }
  if (data.download_path || data.capcut_path || data.file) {
    return (
      <div className="p-3 rounded bg-green-500/10 border border-green-500/20 text-sm text-green-400 font-medium">
        ✓ CapCut project exported: {data.download_path || data.capcut_path || data.file}
      </div>
    );
  }
  return <pre className="text-xs whitespace-pre-wrap font-mono">{JSON.stringify(data, null, 2)}</pre>;
}

export function VideoWorkflowPage() {
  const [topic,    setTopic]    = useState("");
  const [platform, setPlatform] = useState("youtube");
  const [duration, setDuration] = useState("8");
  const [style,    setStyle]    = useState("educational");
  const [running,  setRunning]  = useState(false);

  const initSteps = (): Record<string, StepState> =>
    Object.fromEntries(STEP_DEFS.map(s => [s.id, { status: "idle", result: null, open: false }]));

  const [steps, setSteps] = useState<Record<string, StepState>>(initSteps);

  const patch = (id: string, update: Partial<StepState>) =>
    setSteps(prev => ({ ...prev, [id]: { ...prev[id], ...update } }));

  const reset = () => setSteps(initSteps());

  const runStep = async (id: string, body: object, endpoint: string) => {
    patch(id, { status: "running", open: true });
    try {
      const res = await prosperFetch(endpoint, { method: "POST", body: JSON.stringify(body) });
      patch(id, { status: "done", result: res });
      return res;
    } catch (e: any) {
      patch(id, { status: "error", result: { error: e?.message || "Failed" } });
      throw e;
    }
  };

  const runPipeline = async () => {
    if (!topic.trim()) { toast.error("Enter a topic first"); return; }
    reset();
    setRunning(true);

    try {
      // Step 1 — Research
      const research = await runStep("research", {
        query: `${topic} video content strategy trends`,
        depth: "standard",
        sources: ["web", "youtube"],
      }, "/search");
      const researchSummary = research?.summary || research?.result || topic;

      // Step 2 — Script
      const scriptRes = await runStep("script", {
        topic,
        platform,
        duration_minutes: parseInt(duration),
        style,
        context: typeof researchSummary === "string" ? researchSummary.slice(0, 800) : undefined,
      }, "/viral/script");
      const scriptText = scriptRes?.script || scriptRes?.result || scriptRes?.content || "";

      // Step 3 — Titles & Hooks
      const titlesRes = await runStep("titles", {
        topic,
        platform,
        style,
        count: 8,
      }, "/viral/titles");
      await runStep("titles", {
        topic,
        platform,
        style,
        count: 5,
      }, "/viral/hooks");
      void titlesRes;

      // Step 4 — B-Roll
      const brollQuery = typeof scriptText === "string" && scriptText.length > 30
        ? scriptText.slice(0, 300)
        : topic;
      await runStep("broll", {
        query: brollQuery,
        count: 10,
        platform,
        duration_max: 15,
      }, "/broll/search");

      // Step 5 — CapCut Export
      await runStep("export", {
        topic,
        script: typeof scriptText === "string" ? scriptText : JSON.stringify(scriptText),
        platform,
        duration_minutes: parseInt(duration),
        style,
        include_broll: true,
      }, "/capcut/export");

      toast.success("Video pipeline complete!");
    } catch {
      toast.error("Pipeline stopped at a failed step. You can re-run individual steps below.");
    }

    setRunning(false);
  };

  const doneCount = STEP_DEFS.filter(s => steps[s.id].status === "done").length;
  const anyRun    = STEP_DEFS.some(s => steps[s.id].status !== "idle");

  return (
    <div className="flex flex-col h-full gap-4">
      <div className="flex items-center gap-2">
        <Video className="h-5 w-5 text-primary" />
        <h2 className="font-semibold">Video Workflow</h2>
        <span className="text-sm text-muted-foreground ml-1">— Research → Script → B-Roll → Export in one pipeline</span>
        {anyRun && (
          <Badge variant="outline" className="ml-auto">
            {doneCount} / {STEP_DEFS.length} steps done
          </Badge>
        )}
      </div>

      <div className="flex gap-6 flex-1 min-h-0">
        {/* ── Left: Config ─────────────────────────────────────── */}
        <div className="w-72 shrink-0 flex flex-col gap-4 overflow-y-auto pr-1 pb-4">
          <Card>
            <CardContent className="p-4 flex flex-col gap-4">
              <div className="space-y-1.5">
                <Label>Topic</Label>
                <Input
                  value={topic}
                  onChange={e => setTopic(e.target.value)}
                  placeholder="e.g. How to lose fat without dieting"
                />
              </div>

              <div className="space-y-1.5">
                <Label>Platform</Label>
                <Select value={platform} onValueChange={setPlatform}>
                  <SelectTrigger><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="youtube">YouTube (long-form)</SelectItem>
                    <SelectItem value="tiktok">TikTok (short-form)</SelectItem>
                    <SelectItem value="instagram">Instagram Reels</SelectItem>
                    <SelectItem value="linkedin">LinkedIn</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              <div className="space-y-1.5">
                <Label>Target Duration (minutes)</Label>
                <Select value={duration} onValueChange={setDuration}>
                  <SelectTrigger><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="1">1 min (short)</SelectItem>
                    <SelectItem value="3">3 min</SelectItem>
                    <SelectItem value="5">5 min</SelectItem>
                    <SelectItem value="8">8 min</SelectItem>
                    <SelectItem value="12">12 min</SelectItem>
                    <SelectItem value="20">20 min (deep dive)</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              <div className="space-y-1.5">
                <Label>Style</Label>
                <Select value={style} onValueChange={setStyle}>
                  <SelectTrigger><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="educational">Educational</SelectItem>
                    <SelectItem value="entertaining">Entertaining</SelectItem>
                    <SelectItem value="motivational">Motivational</SelectItem>
                    <SelectItem value="documentary">Documentary</SelectItem>
                    <SelectItem value="tutorial">Tutorial / How-To</SelectItem>
                    <SelectItem value="storytelling">Storytelling</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              <Separator />

              <Button
                onClick={runPipeline}
                disabled={running || !topic.trim()}
                className="gap-2 w-full"
              >
                {running
                  ? <><Loader2 className="h-4 w-4 animate-spin" /> Running Pipeline…</>
                  : <><Play className="h-4 w-4" /> Run Full Pipeline</>
                }
              </Button>

              {anyRun && !running && (
                <Button variant="outline" size="sm" className="gap-2 w-full" onClick={reset}>
                  <RefreshCw className="h-3.5 w-3.5" /> Reset
                </Button>
              )}
            </CardContent>
          </Card>

          <div className="p-3 rounded-lg bg-primary/8 border border-primary/15 text-xs text-primary/80 space-y-1">
            <p className="font-semibold">What this pipeline does</p>
            <ol className="list-decimal list-inside space-y-0.5 text-muted-foreground">
              <li>Researches trends & competitor angles</li>
              <li>Writes a full script with hook + CTA</li>
              <li>Generates 8 viral title variations</li>
              <li>Finds matching b-roll footage</li>
              <li>Exports a CapCut project file</li>
            </ol>
          </div>
        </div>

        {/* ── Right: Pipeline Steps ────────────────────────────── */}
        <div className="flex-1 min-w-0">
          <ScrollArea className="h-full pr-2">
            <div className="flex flex-col gap-3 pb-6">
              {STEP_DEFS.map((def, idx) => {
                const s = steps[def.id];
                const isActive = s.status === "running";
                const isDone   = s.status === "done";
                const isError  = s.status === "error";

                return (
                  <Card
                    key={def.id}
                    className={`transition-all ${
                      isActive ? "border-primary/50 bg-primary/5" :
                      isDone   ? "border-green-500/30 bg-green-500/3" :
                      isError  ? "border-destructive/40" : ""
                    }`}
                  >
                    <CardContent className="p-0">
                      {/* Step Header */}
                      <button
                        className="w-full flex items-center gap-3 p-4 text-left"
                        onClick={() => patch(def.id, { open: !s.open })}
                        disabled={s.status === "idle"}
                      >
                        <div className="flex items-center justify-center h-7 w-7 rounded-full bg-muted text-xs font-bold shrink-0">
                          {idx + 1}
                        </div>
                        {stepIcon(s.status, def.icon)}
                        <div className="flex-1 min-w-0">
                          <div className="flex items-center gap-2">
                            <span className="font-medium text-sm">{def.label}</span>
                            {s.status === "idle"    && <Badge variant="outline" className="text-[10px]">Pending</Badge>}
                            {s.status === "running" && <Badge className="text-[10px] bg-primary/20 text-primary border-primary/30">Running…</Badge>}
                            {s.status === "done"    && <Badge className="text-[10px] bg-green-500/15 text-green-500 border-green-500/30">Done</Badge>}
                            {s.status === "error"   && <Badge variant="destructive" className="text-[10px]">Failed</Badge>}
                          </div>
                          <p className="text-xs text-muted-foreground mt-0.5">{def.desc}</p>
                        </div>
                        {s.result && (
                          s.open
                            ? <ChevronUp className="h-4 w-4 text-muted-foreground shrink-0" />
                            : <ChevronDown className="h-4 w-4 text-muted-foreground shrink-0" />
                        )}
                      </button>

                      {/* Step Result */}
                      {s.open && s.result && (
                        <div className="border-t px-4 pb-4 pt-3">
                          <ResultBlock data={s.result} />
                        </div>
                      )}
                    </CardContent>
                  </Card>
                );
              })}

              {/* All done banner */}
              {doneCount === STEP_DEFS.length && (
                <div className="p-4 rounded-xl border border-green-500/30 bg-green-500/8 text-center">
                  <CheckCircle2 className="h-6 w-6 text-green-500 mx-auto mb-2" />
                  <p className="font-semibold text-green-500">Pipeline Complete</p>
                  <p className="text-xs text-muted-foreground mt-1">
                    Your CapCut project file is ready. Open CapCut and import it to finish editing.
                  </p>
                </div>
              )}
            </div>
          </ScrollArea>
        </div>
      </div>
    </div>
  );
}
