import { useState } from "react";
import { prosperFetch } from "@/lib/prosper";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Switch } from "@/components/ui/switch";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Badge } from "@/components/ui/badge";
import { Box, Video, Loader2 } from "lucide-react";
import { toast } from "sonner";

function ModelTab() {
  const [prompt, setPrompt] = useState("");
  const [style, setStyle] = useState("organic");
  const [polish, setPolish] = useState(false);
  const [whatsapp, setWhatsapp] = useState(false);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<any>(null);

  const handle = async () => {
    if (!prompt.trim()) { toast.error("Prompt is required"); return; }
    setLoading(true);
    try {
      const r = await prosperFetch("/render", {
        method: "POST",
        body: JSON.stringify({ prompt, style, polish, whatsapp }),
      });
      setResult(r);
      toast.success("3D model generation started");
    } catch {}
    setLoading(false);
  };

  return (
    <div className="flex gap-6 h-full">
      <div className="w-80 flex-shrink-0 flex flex-col gap-5 overflow-y-auto pr-2 pb-4">
        <div className="p-3 rounded-lg bg-primary/5 border border-primary/10 text-xs text-muted-foreground">
          <strong className="text-foreground">Organic style</strong> uses Luma Genie for natural, curved forms (characters, creatures, furniture). <strong className="text-foreground">Geometric style</strong> uses Sloyd for architectural, mechanical shapes (buildings, gadgets, vehicles).
        </div>

        <div className="space-y-2">
          <Label>Prompt</Label>
          <Textarea
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            placeholder="A sleek modern gaming chair with RGB lighting strips..."
            className="min-h-[120px] resize-none"
          />
        </div>

        <div className="space-y-2">
          <Label>Style</Label>
          <Select value={style} onValueChange={setStyle}>
            <SelectTrigger><SelectValue /></SelectTrigger>
            <SelectContent>
              <SelectItem value="organic">Organic (Luma Genie — characters, nature, furniture)</SelectItem>
              <SelectItem value="geometric">Geometric (Sloyd — buildings, machines, vehicles)</SelectItem>
            </SelectContent>
          </Select>
        </div>

        <div className="flex items-center justify-between">
          <div>
            <Label className="text-sm">Blender Polish</Label>
            <p className="text-xs text-muted-foreground">Auto-refine with Blender after generation</p>
          </div>
          <Switch checked={polish} onCheckedChange={setPolish} />
        </div>

        <div className="flex items-center justify-between">
          <div>
            <Label className="text-sm">WhatsApp Delivery</Label>
            <p className="text-xs text-muted-foreground">Send model preview to WhatsApp on completion</p>
          </div>
          <Switch checked={whatsapp} onCheckedChange={setWhatsapp} />
        </div>

        <Button onClick={handle} disabled={loading || !prompt.trim()} className="gap-2">
          {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Box className="h-4 w-4" />}
          {loading ? "Generating Model…" : "Generate 3D Model"}
        </Button>
      </div>

      <div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card">
        <div className="border-b p-3 bg-muted/50 font-medium text-sm">Generation Result</div>
        <ScrollArea className="flex-1 p-4">
          {!result ? (
            <div className="flex flex-col items-center justify-center h-full opacity-30 py-16 gap-3">
              <Box className="h-16 w-16" />
              <p className="text-sm">Configure and generate a 3D model above</p>
            </div>
          ) : (
            <div className="space-y-4">
              <div className="flex gap-2 flex-wrap">
                {result.status && <Badge variant="outline">{result.status}</Badge>}
                {result.provider && <Badge variant="secondary">{result.provider}</Badge>}
                {result.style && <Badge variant="secondary">{result.style}</Badge>}
              </div>
              {result.model_url && (
                <div className="space-y-1">
                  <p className="text-xs font-medium text-muted-foreground">Model URL</p>
                  <a href={result.model_url} target="_blank" rel="noreferrer" className="text-primary text-sm hover:underline break-all">
                    {result.model_url}
                  </a>
                </div>
              )}
              {result.preview_url && (
                <div>
                  <p className="text-xs font-medium text-muted-foreground mb-2">Preview</p>
                  <img src={result.preview_url} alt="3D model preview" className="rounded-lg max-w-full border" />
                </div>
              )}
              {result.blender_polished && (
                <p className="text-xs text-green-500">✓ Blender polish applied</p>
              )}
              {result.whatsapp_sent && (
                <p className="text-xs text-green-500">✓ Sent to WhatsApp</p>
              )}
              <pre className="text-xs whitespace-pre-wrap text-muted-foreground">{JSON.stringify(result, null, 2)}</pre>
            </div>
          )}
        </ScrollArea>
      </div>
    </div>
  );
}

function VideoTab() {
  const [prompt, setPrompt] = useState("");
  const [imageUrl, setImageUrl] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<any>(null);

  const handle = async () => {
    if (!prompt.trim()) { toast.error("Prompt is required"); return; }
    setLoading(true);
    try {
      const r = await prosperFetch("/render/video", {
        method: "POST",
        body: JSON.stringify({
          prompt,
          image_url: imageUrl || undefined,
        }),
      });
      setResult(r);
      toast.success("Video generation started");
    } catch {}
    setLoading(false);
  };

  return (
    <div className="flex gap-6 h-full">
      <div className="w-80 flex-shrink-0 flex flex-col gap-5 overflow-y-auto pr-2 pb-4">
        <div className="p-3 rounded-lg bg-primary/5 border border-primary/10 text-xs text-muted-foreground">
          Uses <strong className="text-foreground">Luma Dream Machine</strong> to generate a short video trailer from a text prompt or image. Ideal for product demos, social content, and 3D model previews.
        </div>

        <div className="space-y-2">
          <Label>Prompt</Label>
          <Textarea
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            placeholder="A futuristic city at night with flying cars and neon reflections on wet streets..."
            className="min-h-[120px] resize-none"
          />
        </div>

        <div className="space-y-2">
          <Label>Image URL (optional)</Label>
          <Input
            value={imageUrl}
            onChange={(e) => setImageUrl(e.target.value)}
            placeholder="https://... (use as starting frame)"
          />
        </div>

        <Button onClick={handle} disabled={loading || !prompt.trim()} className="gap-2">
          {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Video className="h-4 w-4" />}
          {loading ? "Generating Video…" : "Generate Video"}
        </Button>
      </div>

      <div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card">
        <div className="border-b p-3 bg-muted/50 font-medium text-sm">Video Result</div>
        <ScrollArea className="flex-1 p-4">
          {!result ? (
            <div className="flex flex-col items-center justify-center h-full opacity-30 py-16 gap-3">
              <Video className="h-16 w-16" />
              <p className="text-sm">Configure and generate a video above</p>
            </div>
          ) : (
            <div className="space-y-4">
              <div className="flex gap-2 flex-wrap">
                {result.status && <Badge variant="outline">{result.status}</Badge>}
                {result.generation_id && <Badge variant="secondary" className="font-mono text-[10px]">{result.generation_id}</Badge>}
              </div>
              {result.video_url && (
                <div>
                  <p className="text-xs font-medium text-muted-foreground mb-2">Video</p>
                  <video src={result.video_url} controls className="rounded-lg max-w-full border w-full" />
                  <a href={result.video_url} target="_blank" rel="noreferrer" className="text-xs text-primary hover:underline mt-1 block">
                    Direct link
                  </a>
                </div>
              )}
              {!result.video_url && (
                <pre className="text-xs whitespace-pre-wrap">{JSON.stringify(result, null, 2)}</pre>
              )}
            </div>
          )}
        </ScrollArea>
      </div>
    </div>
  );
}

export function Render3DPage() {
  return (
    <div className="flex flex-col h-full gap-4">
      <div className="flex items-center gap-2">
        <Box className="h-5 w-5 text-primary" />
        <h2 className="font-semibold">3D & Video Render</h2>
        <span className="text-sm text-muted-foreground ml-1">— AI-generated 3D models and video trailers</span>
      </div>
      <Tabs defaultValue="model" className="flex-1 flex flex-col min-h-0">
        <TabsList className="self-start">
          <TabsTrigger value="model">3D Model</TabsTrigger>
          <TabsTrigger value="video">Video Trailer</TabsTrigger>
        </TabsList>
        <TabsContent value="model" className="flex-1 mt-0 min-h-0"><ModelTab /></TabsContent>
        <TabsContent value="video" className="flex-1 mt-0 min-h-0"><VideoTab /></TabsContent>
      </Tabs>
    </div>
  );
}
