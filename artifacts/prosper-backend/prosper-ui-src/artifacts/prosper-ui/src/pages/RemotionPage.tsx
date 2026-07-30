import { useState } from "react";
import { prosperFetch } from "@/lib/prosper";
import { usePersist } from "@/lib/usePersist";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Badge } from "@/components/ui/badge";
import { toast } from "sonner";
import { Plus, Trash2, Play, Code2, RefreshCw, Film } from "lucide-react";
import { motion } from "framer-motion";

const TEMPLATES = [
  { id: "blank", label: "Blank", desc: "Empty canvas" },
  { id: "intro", label: "Intro", desc: "Animated title card" },
  { id: "outro", label: "Outro", desc: "Subscribe prompt" },
  { id: "lower-third", label: "Lower Third", desc: "Name / title bar" },
  { id: "title-card", label: "Title Card", desc: "Typewriter headline" },
  { id: "social-post", label: "Social Post", desc: "Square 1:1 reel" },
];

const ANIMATIONS = ["fade", "slide-up", "slide-in", "scale-in", "typewriter"];
const TEXT_STYLES = ["title", "subtitle", "caption", "lower-third", "callout"];

interface TextLayer {
  id: string;
  text: string;
  style: string;
  start_frame: number;
  duration_frames: number;
  animation: string;
  color: string;
  font_size: number;
  position_y: number;
}

function newLayer(): TextLayer {
  return {
    id: crypto.randomUUID(),
    text: "Your text here",
    style: "title",
    start_frame: 0,
    duration_frames: 60,
    animation: "fade",
    color: "#FFFFFF",
    font_size: 72,
    position_y: 0.5,
  };
}

export function RemotionPage() {
  const [compositionId, setCompositionId] = usePersist("remotion_id", "MyComposition");
  const [template, setTemplate] = usePersist("remotion_template", "intro");
  const [width, setWidth] = usePersist("remotion_width", 1920);
  const [height, setHeight] = usePersist("remotion_height", 1080);
  const [fps, setFps] = usePersist("remotion_fps", 30);
  const [durationFrames, setDurationFrames] = usePersist("remotion_dur", 300);
  const [bgColor, setBgColor] = usePersist("remotion_bg", "#000000");
  const [textLayers, setTextLayers] = usePersist<TextLayer[]>("remotion_layers", [newLayer()]);
  const [composition, setComposition] = usePersist<any>("remotion_comp", null);
  const [renders, setRenders] = usePersist<any[]>("remotion_renders", []);
  const [loading, setLoading] = useState(false);
  const [renderLoading, setRenderLoading] = useState(false);

  const addLayer = () => setTextLayers([...textLayers, newLayer()]);
  const removeLayer = (id: string) => setTextLayers(textLayers.filter((l) => l.id !== id));
  const updateLayer = (id: string, key: keyof TextLayer, val: any) =>
    setTextLayers(textLayers.map((l) => (l.id === id ? { ...l, [key]: val } : l)));

  const compose = async () => {
    setLoading(true);
    try {
      const res = await prosperFetch("/remotion/compose", {
        method: "POST",
        body: JSON.stringify({
          composition_id: compositionId,
          width, height, fps,
          duration_frames: durationFrames,
          background_color: bgColor,
          template,
          text_layers: textLayers.map(({ id: _id, ...l }) => l),
        }),
      });
      setComposition(res);
      toast.success("Composition generated");
    } catch {}
    finally { setLoading(false); }
  };

  const render = async () => {
    if (!composition) { toast.error("Generate composition first"); return; }
    setRenderLoading(true);
    try {
      const res = await prosperFetch("/remotion/render", {
        method: "POST",
        body: JSON.stringify({ composition: { ...composition.composition, composition_id: compositionId, template, text_layers: textLayers.map(({ id: _id, ...l }) => l) } }),
      });
      setRenders([res, ...renders.slice(0, 9)]);
      toast.success(`Render ${res.status === "RENDERING" ? "started" : res.status}`);
    } catch {}
    finally { setRenderLoading(false); }
  };

  const loadRenders = async () => {
    try {
      const res = await prosperFetch("/remotion/renders");
      if (res.renders) setRenders(res.renders);
    } catch {}
  };

  return (
    <div className="flex h-full gap-4">
      <div className="w-80 flex flex-col gap-3 shrink-0 overflow-y-auto">
        <div>
          <Label className="text-xs text-muted-foreground mb-2 block">Template</Label>
          <div className="grid grid-cols-2 gap-1.5">
            {TEMPLATES.map((t) => (
              <button
                key={t.id}
                onClick={() => setTemplate(t.id)}
                className={`text-left p-2 rounded-lg border text-xs transition-all ${
                  template === t.id ? "border-primary bg-primary/10 text-primary" : "border-border bg-card text-muted-foreground hover:border-primary/40"
                }`}
              >
                <div className="font-medium">{t.label}</div>
                <div className="opacity-60 text-[10px]">{t.desc}</div>
              </button>
            ))}
          </div>
        </div>

        <div className="space-y-2 border-t pt-3">
          <Label className="text-xs text-muted-foreground">Composition ID</Label>
          <Input value={compositionId} onChange={(e) => setCompositionId(e.target.value)} className="font-mono text-sm h-8" />
          <div className="grid grid-cols-2 gap-2">
            <div>
              <Label className="text-[10px] text-muted-foreground">Width</Label>
              <Input type="number" value={width} onChange={(e) => setWidth(+e.target.value)} className="h-7 text-xs font-mono" />
            </div>
            <div>
              <Label className="text-[10px] text-muted-foreground">Height</Label>
              <Input type="number" value={height} onChange={(e) => setHeight(+e.target.value)} className="h-7 text-xs font-mono" />
            </div>
            <div>
              <Label className="text-[10px] text-muted-foreground">FPS</Label>
              <Input type="number" value={fps} onChange={(e) => setFps(+e.target.value)} className="h-7 text-xs font-mono" />
            </div>
            <div>
              <Label className="text-[10px] text-muted-foreground">Frames</Label>
              <Input type="number" value={durationFrames} onChange={(e) => setDurationFrames(+e.target.value)} className="h-7 text-xs font-mono" />
            </div>
          </div>
          <div className="flex items-center gap-2">
            <Label className="text-[10px] text-muted-foreground">Background</Label>
            <input type="color" value={bgColor} onChange={(e) => setBgColor(e.target.value)} className="h-7 w-12 rounded border border-border bg-transparent cursor-pointer" />
            <span className="text-xs font-mono text-muted-foreground">{bgColor}</span>
          </div>
        </div>

        <div className="border-t pt-3 space-y-2">
          <div className="flex items-center justify-between">
            <Label className="text-xs text-muted-foreground">Text Layers</Label>
            <Button size="sm" variant="outline" onClick={addLayer} className="h-6 text-[10px] gap-1 px-2">
              <Plus className="w-3 h-3" /> Add
            </Button>
          </div>
          {textLayers.map((l, i) => (
            <div key={l.id} className="bg-card border rounded-lg p-2 space-y-1.5">
              <div className="flex items-center justify-between">
                <span className="text-[10px] font-mono text-primary">Layer {i + 1}</span>
                <Button variant="ghost" size="icon" className="h-4 w-4 text-muted-foreground hover:text-destructive" onClick={() => removeLayer(l.id)}>
                  <Trash2 className="w-2.5 h-2.5" />
                </Button>
              </div>
              <Input value={l.text} onChange={(e) => updateLayer(l.id, "text", e.target.value)} placeholder="Layer text" className="h-6 text-xs" />
              <div className="grid grid-cols-2 gap-1">
                <Select value={l.style} onValueChange={(v) => updateLayer(l.id, "style", v)}>
                  <SelectTrigger className="h-6 text-[10px]"><SelectValue /></SelectTrigger>
                  <SelectContent>{TEXT_STYLES.map((s) => <SelectItem key={s} value={s}>{s}</SelectItem>)}</SelectContent>
                </Select>
                <Select value={l.animation} onValueChange={(v) => updateLayer(l.id, "animation", v)}>
                  <SelectTrigger className="h-6 text-[10px]"><SelectValue /></SelectTrigger>
                  <SelectContent>{ANIMATIONS.map((a) => <SelectItem key={a} value={a}>{a}</SelectItem>)}</SelectContent>
                </Select>
              </div>
              <div className="grid grid-cols-3 gap-1">
                <div>
                  <Label className="text-[9px] text-muted-foreground">Start</Label>
                  <Input type="number" value={l.start_frame} onChange={(e) => updateLayer(l.id, "start_frame", +e.target.value)} className="h-6 text-[10px] font-mono" />
                </div>
                <div>
                  <Label className="text-[9px] text-muted-foreground">Dur</Label>
                  <Input type="number" value={l.duration_frames} onChange={(e) => updateLayer(l.id, "duration_frames", +e.target.value)} className="h-6 text-[10px] font-mono" />
                </div>
                <div>
                  <Label className="text-[9px] text-muted-foreground">Size</Label>
                  <Input type="number" value={l.font_size} onChange={(e) => updateLayer(l.id, "font_size", +e.target.value)} className="h-6 text-[10px] font-mono" />
                </div>
              </div>
              <div className="flex items-center gap-2">
                <input type="color" value={l.color} onChange={(e) => updateLayer(l.id, "color", e.target.value)} className="h-5 w-8 rounded border border-border bg-transparent cursor-pointer" />
                <Label className="text-[10px] text-muted-foreground">Y pos:</Label>
                <Input type="number" step={0.1} min={0} max={1} value={l.position_y} onChange={(e) => updateLayer(l.id, "position_y", +e.target.value)} className="h-5 text-[10px] font-mono w-16" />
              </div>
            </div>
          ))}
        </div>

        <div className="flex gap-2 pt-2 border-t">
          <Button className="flex-1 text-xs gap-1" onClick={compose} disabled={loading}>
            <Code2 className="w-3 h-3" />
            {loading ? "Generating..." : "Generate"}
          </Button>
          <Button variant="outline" className="flex-1 text-xs gap-1" onClick={render} disabled={renderLoading || !composition}>
            <Play className="w-3 h-3" />
            {renderLoading ? "Rendering..." : "Render MP4"}
          </Button>
        </div>
      </div>

      <div className="flex-1 flex flex-col min-h-0">
        <Tabs defaultValue="code" className="flex-1 flex flex-col min-h-0">
          <TabsList className="self-start mb-3">
            <TabsTrigger value="code">React Component</TabsTrigger>
            <TabsTrigger value="config">Composition JSON</TabsTrigger>
            <TabsTrigger value="renders" onClick={loadRenders}>Render Jobs</TabsTrigger>
          </TabsList>

          <TabsContent value="code" className="flex-1 min-h-0 mt-0 border rounded-xl bg-card overflow-hidden flex flex-col">
            <div className="border-b px-4 py-2 text-xs text-muted-foreground font-mono bg-muted/30 shrink-0">
              {compositionId}.tsx · {(durationFrames / fps).toFixed(1)}s · {width}×{height}
            </div>
            <ScrollArea className="flex-1 p-4">
              {composition?.react_component ? (
                <motion.pre initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="text-xs font-mono text-green-400/90 whitespace-pre-wrap">
                  {composition.react_component}
                </motion.pre>
              ) : (
                <div className="flex flex-col items-center justify-center h-full text-muted-foreground opacity-40 gap-3">
                  <Film className="w-10 h-10" />
                  <p className="text-sm">Configure your composition and click Generate</p>
                </div>
              )}
            </ScrollArea>
          </TabsContent>

          <TabsContent value="config" className="flex-1 min-h-0 mt-0 border rounded-xl bg-card overflow-hidden">
            <ScrollArea className="h-full p-4">
              {composition ? (
                <pre className="text-xs font-mono text-foreground/80 whitespace-pre-wrap">
                  {JSON.stringify(composition.composition, null, 2)}
                </pre>
              ) : (
                <div className="text-center text-muted-foreground text-sm py-20 opacity-40">Generate a composition first</div>
              )}
            </ScrollArea>
          </TabsContent>

          <TabsContent value="renders" className="flex-1 min-h-0 mt-0 border rounded-xl bg-card overflow-hidden">
            <ScrollArea className="h-full p-4">
              {renders.length === 0 ? (
                <div className="flex flex-col items-center justify-center h-full text-muted-foreground opacity-40 gap-3">
                  <RefreshCw className="w-8 h-8" />
                  <p className="text-sm">No render jobs yet</p>
                </div>
              ) : (
                <div className="space-y-2">
                  {renders.map((r, i) => (
                    <div key={i} className="bg-muted/30 border rounded-lg p-3 flex items-center justify-between">
                      <div>
                        <p className="text-sm font-mono">{r.render_id || r.output || `Job ${i + 1}`}</p>
                        <p className="text-xs text-muted-foreground">{r.output || r.composition}</p>
                      </div>
                      <Badge variant={r.status === "RENDERING" ? "default" : r.status === "QUEUED_OFFLINE" ? "outline" : "secondary"}>
                        {r.status}
                      </Badge>
                    </div>
                  ))}
                </div>
              )}
            </ScrollArea>
          </TabsContent>
        </Tabs>
      </div>
    </div>
  );
}
