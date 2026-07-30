import { useState, useEffect } from "react";
import { useStream } from "@/lib/useStream";
import { MarkdownRenderer } from "@/lib/markdown";
import { prosperFetch } from "@/lib/prosper";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Input } from "@/components/ui/input";
import { Switch } from "@/components/ui/switch";
import { Label } from "@/components/ui/label";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { CopyButton } from "@/components/CopyButton";
import { X } from "lucide-react";
import { ScrollArea } from "@/components/ui/scroll-area";
import { motion } from "framer-motion";

export function ThinkPage() {
  const [goal, setGoal] = useState("");
  const [constraintInput, setConstraintInput] = useState("");
  const [constraints, setConstraints] = useState<string[]>([]);
  const [stream, setStream] = useState(true);
  const [output, setOutput] = useState("");

  const { isStreaming, content: streamedContent, startStream, setContent } = useStream({
      onComplete: (full) => {
          setOutput(full);
          setContent("");
      }
  });

  // Check for initial goal from window (set by chat command)
  useEffect(() => {
    const initialGoal = (window as any).initialThinkQuery;
    if (initialGoal) {
      setGoal(initialGoal);
      // Clear it so it doesn't persist
      delete (window as any).initialThinkQuery;
    }
  }, []);

  const handleAddConstraint = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && constraintInput.trim()) {
      e.preventDefault();
      if (!constraints.includes(constraintInput.trim())) {
        setConstraints([...constraints, constraintInput.trim()]);
      }
      setConstraintInput("");
    }
  };

  const removeConstraint = (c: string) => {
    setConstraints(constraints.filter((x) => x !== c));
  };

  const handleThink = async (v2: boolean) => {
    setOutput("");
    const path = v2 ? "/think/v2" : "/think";
    const payload = { goal, constraints, stream };

    if (stream) {
        await startStream(path, payload);
    } else {
        try {
            const res = await prosperFetch(path, {
                method: "POST",
                body: JSON.stringify(payload)
            });
            setOutput(res.response || res.result || JSON.stringify(res));
        } catch(e) {}
    }
  };

  return (
    <div className="flex h-full w-full gap-6">
      <div className="w-1/3 flex flex-col gap-6">
        <div className="space-y-2">
          <Label>Goal</Label>
          <Textarea 
            placeholder="What do you want Prosper to think about?" 
            value={goal}
            onChange={(e) => setGoal(e.target.value)}
            className="min-h-[150px] resize-none"
          />
        </div>

        <div className="space-y-2">
          <Label>Constraints (Press Enter to add)</Label>
          <Input 
            value={constraintInput}
            onChange={(e) => setConstraintInput(e.target.value)}
            onKeyDown={handleAddConstraint}
            placeholder="e.g. Use Python, No external APIs..."
          />
          <div className="flex flex-wrap gap-2 mt-2">
            {constraints.map((c) => (
              <Badge key={c} variant="secondary" className="gap-1 px-2 py-1">
                {c}
                <X 
                  className="h-3 w-3 cursor-pointer hover:text-destructive" 
                  onClick={() => removeConstraint(c)}
                />
              </Badge>
            ))}
          </div>
        </div>

        <div className="flex items-center space-x-2 border p-3 rounded-lg">
          <Switch id="stream-mode" checked={stream} onCheckedChange={setStream} />
          <Label htmlFor="stream-mode">Stream Response</Label>
        </div>

        <Tabs defaultValue="v1" className="w-full">
          <TabsList className="grid w-full grid-cols-2">
            <TabsTrigger value="v1">Think V1</TabsTrigger>
            <TabsTrigger value="v2">Think V2 (Self-Correcting)</TabsTrigger>
          </TabsList>
          <TabsContent value="v1">
             <Button className="w-full mt-2" onClick={() => handleThink(false)} disabled={isStreaming || !goal}>
                 Start Thinking
             </Button>
          </TabsContent>
          <TabsContent value="v2">
             <Button className="w-full mt-2" onClick={() => handleThink(true)} disabled={isStreaming || !goal}>
                 Start Thinking (V2)
             </Button>
          </TabsContent>
        </Tabs>
      </div>

      <div className="flex-1 min-w-0 bg-card border rounded-xl overflow-hidden flex flex-col relative">
        <div className="border-b p-3 bg-muted/50 flex justify-between items-center">
            <h3 className="font-semibold text-sm">Output</h3>
            {(output || streamedContent) && (
                <CopyButton text={output || streamedContent} />
            )}
        </div>
        <ScrollArea className="flex-1 p-6">
            <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
                {isStreaming ? (
                    <div>
                        <MarkdownRenderer content={streamedContent} />
                        <span className="inline-block w-2 h-4 bg-primary animate-pulse ml-1 align-middle"></span>
                    </div>
                ) : output ? (
                    <MarkdownRenderer content={output} />
                ) : (
                    <div className="text-muted-foreground text-center mt-20">
                        Enter a goal and start thinking.
                    </div>
                )}
            </motion.div>
        </ScrollArea>
      </div>
    </div>
  );
}
