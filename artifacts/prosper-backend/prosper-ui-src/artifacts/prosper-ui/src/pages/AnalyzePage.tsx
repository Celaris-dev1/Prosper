import { useState, useRef } from "react";
import { prosperFetch } from "@/lib/prosper";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Card, CardContent } from "@/components/ui/card";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Badge } from "@/components/ui/badge";
import { BarChart2, Upload } from "lucide-react";
import { toast } from "sonner";
import { MarkdownRenderer } from "@/lib/markdown";

const ANALYSIS_TYPES = ["auto", "descriptive", "correlation", "distribution", "outliers", "time_series", "regression"];

export function AnalyzePage() {
  const [filepath, setFilepath] = useState("");
  const [analysisType, setAnalysisType] = useState("auto");
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<any>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  const uploadAndAnalyze = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const fd = new FormData();
    fd.append("file", file);
    try {
      toast.info("Uploading…");
      const up = await prosperFetch("/files/upload", { method: "POST", body: fd });
      setFilepath(up.path || up.filename || file.name);
      toast.success("File ready");
    } catch {}
    if (fileRef.current) fileRef.current.value = "";
  };

  const handleAnalyze = async () => {
    if (!filepath) { toast.error("Provide a file path or upload a file"); return; }
    setLoading(true);
    try {
      const res = await prosperFetch("/analyze", {
        method: "POST",
        body: JSON.stringify({ filepath, analysis_type: analysisType, question: question || undefined }),
      });
      setResult(res);
    } catch {}
    setLoading(false);
  };

  return (
    <div className="flex h-full w-full gap-6">
      <div className="w-80 flex-shrink-0 flex flex-col gap-4">
        <div className="flex items-center gap-2 mb-1">
          <BarChart2 className="h-5 w-5 text-primary" />
          <h2 className="font-semibold">Analyze</h2>
        </div>
        <p className="text-sm text-muted-foreground">Deep data analysis with Pandas/NumPy + LLM synthesis. Supports CSV, JSON, Excel.</p>

        <div className="space-y-2">
          <Label>Data File Path</Label>
          <div className="flex gap-2">
            <Input value={filepath} onChange={e => setFilepath(e.target.value)} placeholder="/uploads/data.csv" className="flex-1" />
            <Button variant="outline" size="icon" onClick={() => fileRef.current?.click()}><Upload className="h-4 w-4" /></Button>
          </div>
          <input ref={fileRef} type="file" className="hidden" accept=".csv,.json,.xlsx,.xls" onChange={uploadAndAnalyze} />
          <p className="text-xs text-muted-foreground">Or upload a file and its path will be filled automatically</p>
        </div>

        <div className="space-y-2">
          <Label>Analysis Type</Label>
          <Select value={analysisType} onValueChange={setAnalysisType}>
            <SelectTrigger><SelectValue /></SelectTrigger>
            <SelectContent>
              {ANALYSIS_TYPES.map(t => <SelectItem key={t} value={t}>{t}</SelectItem>)}
            </SelectContent>
          </Select>
        </div>

        <div className="space-y-2">
          <Label>Question <span className="text-muted-foreground">(optional)</span></Label>
          <Textarea value={question} onChange={e => setQuestion(e.target.value)} placeholder="Which products have the highest churn? What's the trend over time?" className="min-h-[80px]" />
        </div>

        <Button onClick={handleAnalyze} disabled={loading} className="gap-2">
          <BarChart2 className="h-4 w-4" />{loading ? "Analyzing…" : "Analyze"}
        </Button>
      </div>

      <div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card min-w-0">
        <div className="border-b p-3 bg-muted/50 font-medium text-sm flex items-center justify-between">
          <span>Results</span>
          {result?.analysis_type && <Badge variant="outline">{result.analysis_type}</Badge>}
        </div>
        <ScrollArea className="flex-1 p-4">
          {!result && <div className="text-muted-foreground text-center py-16 text-sm">Upload a file and run analysis</div>}
          {result && (
            <div className="flex flex-col gap-4">
              {result.synthesis && (
                <Card><CardContent className="p-4">
                  <div className="text-xs font-bold uppercase tracking-wider text-muted-foreground mb-3">Synthesis</div>
                  <MarkdownRenderer content={result.synthesis} />
                </CardContent></Card>
              )}
              {result.stats && (
                <Card><CardContent className="p-4">
                  <div className="text-xs font-bold uppercase tracking-wider text-muted-foreground mb-3">Statistics</div>
                  <pre className="text-xs whitespace-pre-wrap">{JSON.stringify(result.stats, null, 2)}</pre>
                </CardContent></Card>
              )}
              {result.findings && (
                <Card><CardContent className="p-4">
                  <div className="text-xs font-bold uppercase tracking-wider text-muted-foreground mb-3">Findings</div>
                  <MarkdownRenderer content={result.findings} />
                </CardContent></Card>
              )}
              {!result.synthesis && !result.stats && !result.findings && (
                <pre className="text-xs whitespace-pre-wrap">{JSON.stringify(result, null, 2)}</pre>
              )}
            </div>
          )}
        </ScrollArea>
      </div>
    </div>
  );
}
