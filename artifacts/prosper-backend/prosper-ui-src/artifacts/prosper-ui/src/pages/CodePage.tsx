import { useState } from "react";
import { prosperFetch } from "@/lib/prosper";
import { MarkdownRenderer } from "@/lib/markdown";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Switch } from "@/components/ui/switch";
import { Badge } from "@/components/ui/badge";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Code2, Play } from "lucide-react";
import { CopyButton } from "@/components/CopyButton";
import { motion } from "framer-motion";

export function CodePage() {
  const [task, setTask] = useState("");
  const [language, setLanguage] = useState("Python");
  const [run, setRun] = useState(false);
  const [topics, setTopics] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<{ code: string; memory_used: string[] } | null>(null);

  const handleGenerate = async () => {
    if (!task) return;
    setLoading(true);
    setResult(null);

    try {
      const payload = {
        task,
        language,
        run,
        topics: topics ? topics.split(",").map(t => t.trim()) : undefined
      };

      const res = await prosperFetch("/code", {
        method: "POST",
        body: JSON.stringify(payload)
      });

      setResult({
        code: res.code || res.response || "",
        memory_used: res.memory_used || []
      });
    } catch (e) {
      // handled
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex h-full w-full gap-6">
      <div className="w-1/3 flex flex-col gap-6">
        <div className="space-y-2">
          <Label>Task Description</Label>
          <Textarea
            value={task}
            onChange={(e) => setTask(e.target.value)}
            placeholder="Describe the code you want Prosper to write..."
            className="min-h-[150px] resize-none"
          />
        </div>

        <div className="space-y-2">
          <Label>Language</Label>
          <Select value={language} onValueChange={setLanguage}>
            <SelectTrigger>
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="Python">Python</SelectItem>
              <SelectItem value="TypeScript">TypeScript</SelectItem>
              <SelectItem value="JavaScript">JavaScript</SelectItem>
              <SelectItem value="Bash">Bash</SelectItem>
              <SelectItem value="Go">Go</SelectItem>
              <SelectItem value="Rust">Rust</SelectItem>
            </SelectContent>
          </Select>
        </div>

        <div className="space-y-2">
          <Label>Memory Topics (comma-separated)</Label>
          <Input 
            value={topics} 
            onChange={(e) => setTopics(e.target.value)} 
            placeholder="e.g. auth_utils, db_schema"
          />
        </div>

        <div className="flex items-center space-x-2 border p-3 rounded-lg">
          <Switch id="run-code" checked={run} onCheckedChange={setRun} />
          <Label htmlFor="run-code">Execute after generation</Label>
        </div>

        <Button onClick={handleGenerate} disabled={loading || !task} className="w-full">
          {loading ? "Generating..." : <><Code2 className="w-4 h-4 mr-2"/> Generate Code</>}
        </Button>
      </div>

      <div className="flex-1 min-w-0 bg-card border rounded-xl flex flex-col min-h-0">
         <div className="border-b p-3 bg-muted/50 flex justify-between items-center">
            <h3 className="font-semibold text-sm">Output</h3>
            {result && <CopyButton text={result.code} />}
         </div>
         <ScrollArea className="flex-1 p-6">
             {loading ? (
                 <div className="flex flex-col items-center justify-center h-full text-muted-foreground gap-4 mt-20">
                    <span className="relative flex h-4 w-4">
                        <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-primary opacity-75"></span>
                        <span className="relative inline-flex rounded-full h-4 w-4 bg-primary"></span>
                    </span>
                    Writing code...
                 </div>
             ) : result ? (
                 <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="flex flex-col gap-4">
                     <div className="rounded-xl overflow-hidden">
                        <MarkdownRenderer content={`\`\`\`${language.toLowerCase()}\n${result.code}\n\`\`\``} />
                     </div>
                     {result.memory_used.length > 0 && (
                         <div className="flex flex-col gap-2 mt-4">
                             <Label className="text-xs text-muted-foreground">Memory Crystals Utilized</Label>
                             <div className="flex flex-wrap gap-2">
                                 {result.memory_used.map(tag => (
                                     <Badge key={tag} variant="outline" className="text-xs text-primary border-primary/30 bg-primary/5">{tag}</Badge>
                                 ))}
                             </div>
                         </div>
                     )}
                 </motion.div>
             ) : (
                <div className="text-muted-foreground text-center mt-20 flex flex-col items-center gap-2">
                    <Code2 className="w-8 h-8 opacity-20" />
                    Describe a task to generate code.
                </div>
             )}
         </ScrollArea>
      </div>
    </div>
  );
}
