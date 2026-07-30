import { useState } from "react";
import { prosperFetch } from "@/lib/prosper";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Card, CardContent } from "@/components/ui/card";
import { ScrollArea } from "@/components/ui/scroll-area";
import { MousePointer, Play } from "lucide-react";
import { toast } from "sonner";
import { MarkdownRenderer } from "@/lib/markdown";

const ACTIONS = ["click", "type", "navigate", "screenshot", "extract", "scroll", "wait", "whatsapp"];

export function ActPage() {
  const [url, setUrl] = useState("");
  const [action, setAction] = useState("click");
  const [selector, setSelector] = useState("");
  const [value, setValue] = useState("");
  const [note, setNote] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<any>(null);

  const handleRun = async () => {
    if (!url && action !== "whatsapp") { toast.error("URL is required"); return; }
    setLoading(true);
    try {
      const res = await prosperFetch("/act", {
        method: "POST",
        body: JSON.stringify({ url, action, selector: selector || undefined, value: value || undefined, note: note || undefined }),
      });
      setResult(res);
    } catch {}
    setLoading(false);
  };

  return (
    <div className="flex h-full w-full gap-6">
      <div className="w-80 flex-shrink-0 flex flex-col gap-4">
        <div className="flex items-center gap-2 mb-1">
          <MousePointer className="h-5 w-5 text-primary" />
          <h2 className="font-semibold">Act — Browser Automation</h2>
        </div>
        <p className="text-sm text-muted-foreground">Control a browser or send WhatsApp messages via Puppeteer automation.</p>

        <div className="space-y-2">
          <Label>Action</Label>
          <Select value={action} onValueChange={setAction}>
            <SelectTrigger><SelectValue /></SelectTrigger>
            <SelectContent>
              {ACTIONS.map(a => <SelectItem key={a} value={a}>{a}</SelectItem>)}
            </SelectContent>
          </Select>
        </div>
        {action !== "whatsapp" && (
          <div className="space-y-2">
            <Label>URL</Label>
            <Input value={url} onChange={e => setUrl(e.target.value)} placeholder="https://example.com" />
          </div>
        )}
        <div className="space-y-2">
          <Label>CSS Selector <span className="text-muted-foreground">(optional)</span></Label>
          <Input value={selector} onChange={e => setSelector(e.target.value)} placeholder="#submit-btn, .nav-link" />
        </div>
        {(action === "type" || action === "whatsapp") && (
          <div className="space-y-2">
            <Label>{action === "whatsapp" ? "Phone + Message" : "Value to type"}</Label>
            <Input value={value} onChange={e => setValue(e.target.value)} placeholder={action === "whatsapp" ? "+1234567890||Hello world" : "text to type"} />
          </div>
        )}
        <div className="space-y-2">
          <Label>Note <span className="text-muted-foreground">(optional context)</span></Label>
          <Textarea value={note} onChange={e => setNote(e.target.value)} placeholder="Extract all product prices from the table…" className="min-h-[60px]" />
        </div>
        <Button onClick={handleRun} disabled={loading} className="gap-2">
          <Play className="h-4 w-4" />{loading ? "Running…" : "Execute"}
        </Button>
      </div>

      <div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card min-w-0">
        <div className="border-b p-3 bg-muted/50 font-medium text-sm">Output</div>
        <ScrollArea className="flex-1 p-4">
          {!result && <div className="text-muted-foreground text-center py-16 text-sm">Configure an action and click Execute</div>}
          {result && (
            <div className="flex flex-col gap-4">
              {result.screenshot && (
                <div>
                  <div className="text-xs font-bold uppercase tracking-wider text-muted-foreground mb-2">Screenshot</div>
                  <img src={`data:image/png;base64,${result.screenshot}`} alt="screenshot" className="rounded-lg border w-full object-contain max-h-96" />
                </div>
              )}
              {result.extracted && (
                <div>
                  <div className="text-xs font-bold uppercase tracking-wider text-muted-foreground mb-2">Extracted Data</div>
                  <Card><CardContent className="p-3"><MarkdownRenderer content={typeof result.extracted === "string" ? result.extracted : JSON.stringify(result.extracted, null, 2)} /></CardContent></Card>
                </div>
              )}
              {result.result && (
                <div>
                  <div className="text-xs font-bold uppercase tracking-wider text-muted-foreground mb-2">Result</div>
                  <pre className="text-xs bg-muted rounded-lg p-3 whitespace-pre-wrap">{typeof result.result === "string" ? result.result : JSON.stringify(result.result, null, 2)}</pre>
                </div>
              )}
              {result.error && <div className="text-destructive text-sm">❌ {result.error}</div>}
            </div>
          )}
        </ScrollArea>
      </div>
    </div>
  );
}
