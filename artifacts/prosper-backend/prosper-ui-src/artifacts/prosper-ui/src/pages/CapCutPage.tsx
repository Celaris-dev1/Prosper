import { useState } from "react";
import { prosperFetch } from "@/lib/prosper";
import { usePersist } from "@/lib/usePersist";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Badge } from "@/components/ui/badge";
import { toast } from "sonner";
import { Plus, Trash2, Download, Film, FileText, Grid3X3, Clapperboard } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";

interface Segment {
  id: string;
  start_s: number;
  end_s: number;
  speaker_text: string;
  broll_description: string;
  text_overlay: string;
  transition: "cut" | "fade" | "dissolve" | "wipe" | "zoom";
  music_mood: string;
}

function newSeg(startAt = 0): Segment {
  return { id: crypto.randomUUID(), start_s: startAt, end_s: startAt + 5, speaker_text: "", broll_description: "", text_overlay: "", transition: "cut", music_mood: "" };
}

export function CapCutPage() {
  const [title, setTitle] = usePersist("capcut_title", "My Video Project");
  const [platform, setPlatform] = usePersist<"youtube" | "tiktok" | "instagram" | "shorts">("capcut_platform", "youtube");
  const [fps, setFps] = usePersist<24 | 25 | 30 | 60>("capcut_fps", 30);
  const [resolution, setResolution] = usePersist("capcut_res", "1080p");
  const [segments, setSegments] = usePersist<Segment[]>("capcut_segments", [newSeg(0)]);
  const [output, setOutput] = usePersist<any>("capcut_output", null);
  const [loading, setLoading] = useState(false);
  const [activeAction, setActiveAction] = useState<string>("");

  const addSeg = () => {
    const last = segments[segments.length - 1];
    setSegments([...segments, newSeg(last ? last.end_s : 0)]);
  };

  const removeSeg = (id: string) => setSegments(segments.filter((s) => s.id !== id));

  const updateSeg = (id: string, key: keyof Segment, value: any) =>
    setSegments(segments.map((s) => (s.id === id ? { ...s, [key]: value } : s)));

  const apiSegments = segments.map(({ id: _id, ...s }) => s);

  const doAction = async (action: string, endpoint: string, extra: any = {}) => {
    setLoading(true);
    setActiveAction(action);
    try {
      const body = { title, segments: apiSegments, fps, resolution, platform, ...extra };
      const res = await prosperFetch(endpoint, { method: "POST", body: JSON.stringify(body) });
      setOutput({ action, data: res });
      toast.success(`${action} generated`);
    } catch {}
    finally { setLoading(false); setActiveAction(""); }
  };

  const downloadText = (content: string, filename: string, mime = "application/json") => {
    const blob = new Blob([content], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url; a.download = filename; a.click();
    URL.revokeObjectURL(url);
  };

  const totalDuration = segments.length > 0 ? Math.max(...segments.map((s) => s.end_s)) : 0;

  return (
    <div className="flex h-full gap-4">
      <div className="w-80 flex flex-col gap-3 shrink-0">
        <div className="space-y-1">
          <Label className="text-xs text-muted-foreground">Project Title</Label>
          <Input value={title} onChange={(e) => setTitle(e.target.value)} className="font-mono text-sm" />
        </div>
        <div className="grid grid-cols-2 gap-2">
          <div className="space-y-1">
            <Label className="text-xs text-muted-foreground">Platform</Label>
            <Select value={platform} onValueChange={(v: any) => setPlatform(v)}>
              <SelectTrigger className="text-xs"><SelectValue /></SelectTrigger>
              <SelectContent>
                <SelectItem value="youtube">YouTube</SelectItem>
                <SelectItem value="tiktok">TikTok</SelectItem>
                <SelectItem value="instagram">Instagram</SelectItem>
                <SelectItem value="shorts">Shorts</SelectItem>
              </SelectContent>
            </Select>
          </div>
          <div className="space-y-1">
            <Label className="text-xs text-muted-foreground">Resolution</Label>
            <Select value={resolution} onValueChange={setResolution}>
              <SelectTrigger className="text-xs"><SelectValue /></SelectTrigger>
              <SelectContent>
                <SelectItem value="1080p">1080p</SelectItem>
                <SelectItem value="4k">4K</SelectItem>
                <SelectItem value="1080x1920">9:16 (Short)</SelectItem>
                <SelectItem value="1080x1080">1:1 (Square)</SelectItem>
              </SelectContent>
            </Select>
          </div>
        </div>
        <div className="flex items-center justify-between">
          <div className="text-xs text-muted-foreground font-mono">
            {segments.length} segments · {totalDuration.toFixed(1)}s total
          </div>
          <Button size="sm" variant="outline" onClick={addSeg} className="h-7 text-xs gap-1">
            <Plus className="w-3 h-3" /> Add Segment
          </Button>
        </div>
        <div className="flex flex-col gap-2 overflow-y-auto flex-1">
          <AnimatePresence>
            {segments.map((seg, i) => (
              <motion.div
                key={seg.id}
                initial={{ opacity: 0, x: -10 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -10 }}
                className="bg-card border rounded-lg p-3 space-y-2"
              >
                <div className="flex items-center justify-between">
                  <span className="text-xs font-mono text-primary">Segment {i + 1}</span>
                  <Button variant="ghost" size="icon" className="h-5 w-5 text-muted-foreground hover:text-destructive" onClick={() => removeSeg(seg.id)}>
                    <Trash2 className="w-3 h-3" />
                  </Button>
                </div>
                <div className="grid grid-cols-2 gap-1">
                  <div>
                    <Label className="text-[10px] text-muted-foreground">Start (s)</Label>
                    <Input type="number" value={seg.start_s} onChange={(e) => updateSeg(seg.id, "start_s", parseFloat(e.target.value) || 0)} className="h-7 text-xs font-mono" />
                  </div>
                  <div>
                    <Label className="text-[10px] text-muted-foreground">End (s)</Label>
                    <Input type="number" value={seg.end_s} onChange={(e) => updateSeg(seg.id, "end_s", parseFloat(e.target.value) || 0)} className="h-7 text-xs font-mono" />
                  </div>
                </div>
                <div>
                  <Label className="text-[10px] text-muted-foreground">B-Roll Description</Label>
                  <Input value={seg.broll_description} onChange={(e) => updateSeg(seg.id, "broll_description", e.target.value)} placeholder="e.g. Close-up of athlete training" className="h-7 text-xs" />
                </div>
                <div>
                  <Label className="text-[10px] text-muted-foreground">Speaker Text</Label>
                  <Input value={seg.speaker_text} onChange={(e) => updateSeg(seg.id, "speaker_text", e.target.value)} placeholder="What the host says..." className="h-7 text-xs" />
                </div>
                <div>
                  <Label className="text-[10px] text-muted-foreground">Text Overlay</Label>
                  <Input value={seg.text_overlay} onChange={(e) => updateSeg(seg.id, "text_overlay", e.target.value)} placeholder="On-screen text" className="h-7 text-xs" />
                </div>
                <div className="grid grid-cols-2 gap-1">
                  <div>
                    <Label className="text-[10px] text-muted-foreground">Transition</Label>
                    <Select value={seg.transition} onValueChange={(v: any) => updateSeg(seg.id, "transition", v)}>
                      <SelectTrigger className="h-7 text-xs"><SelectValue /></SelectTrigger>
                      <SelectContent>
                        {["cut", "fade", "dissolve", "wipe", "zoom"].map((t) => (
                          <SelectItem key={t} value={t}>{t}</SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                  <div>
                    <Label className="text-[10px] text-muted-foreground">Music Mood</Label>
                    <Input value={seg.music_mood} onChange={(e) => updateSeg(seg.id, "music_mood", e.target.value)} placeholder="upbeat, tense..." className="h-7 text-xs" />
                  </div>
                </div>
              </motion.div>
            ))}
          </AnimatePresence>
        </div>
        <div className="grid grid-cols-2 gap-2 pt-2 border-t">
          <Button size="sm" onClick={() => doAction("CapCut Project", "/capcut/project")} disabled={loading} className="text-xs gap-1">
            <Clapperboard className="w-3 h-3" />
            {activeAction === "CapCut Project" ? "Building..." : "CapCut JSON"}
          </Button>
          <Button size="sm" variant="outline" onClick={() => doAction("FCPXML", "/capcut/fcpxml", { fps: 24, resolution: "1920x1080" })} disabled={loading} className="text-xs gap-1">
            <Film className="w-3 h-3" />
            {activeAction === "FCPXML" ? "Building..." : "FCPXML"}
          </Button>
          <Button size="sm" variant="outline" onClick={() => doAction("SRT Subtitles", "/capcut/srt")} disabled={loading} className="text-xs gap-1">
            <FileText className="w-3 h-3" />
            {activeAction === "SRT Subtitles" ? "Building..." : "SRT"}
          </Button>
          <Button size="sm" variant="outline" onClick={() => doAction("Storyboard", "/capcut/storyboard", { include_ai_prompts: true })} disabled={loading} className="text-xs gap-1">
            <Grid3X3 className="w-3 h-3" />
            {activeAction === "Storyboard" ? "Building..." : "Storyboard"}
          </Button>
        </div>
      </div>

      <div className="flex-1 min-w-0 border rounded-xl bg-card overflow-hidden flex flex-col min-h-0">
        <div className="border-b px-4 py-2.5 bg-muted/30 flex items-center justify-between shrink-0">
          <span className="text-sm font-medium text-muted-foreground">
            {output ? output.action : "Output"}
          </span>
          {output && (
            <Button
              size="sm"
              variant="ghost"
              className="h-7 text-xs gap-1"
              onClick={() => {
                const content = typeof output.data === "string" ? output.data : JSON.stringify(output.data, null, 2);
                const ext = output.action === "SRT Subtitles" ? "srt" : output.action === "FCPXML" ? "fcpxml" : "json";
                downloadText(content, `${title.replace(/\s+/g, "_")}_${output.action.toLowerCase().replace(/\s+/g, "_")}.${ext}`);
              }}
            >
              <Download className="w-3 h-3" /> Download
            </Button>
          )}
        </div>
        <ScrollArea className="flex-1 p-4">
          {output ? (
            <motion.pre
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="text-xs font-mono text-foreground/80 whitespace-pre-wrap break-all leading-relaxed"
            >
              {typeof output.data === "string" ? output.data : JSON.stringify(output.data, null, 2)}
            </motion.pre>
          ) : (
            <div className="flex flex-col items-center justify-center h-full text-muted-foreground opacity-40 gap-3">
              <Clapperboard className="w-12 h-12" />
              <p className="text-sm">Build your timeline on the left, then export</p>
              <p className="text-xs">CapCut JSON · FCPXML · SRT · Storyboard</p>
            </div>
          )}
        </ScrollArea>
      </div>
    </div>
  );
}
