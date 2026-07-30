import { useState, useEffect } from "react";
import { prosperFetch } from "@/lib/prosper";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Card, CardContent } from "@/components/ui/card";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Badge } from "@/components/ui/badge";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { BrainCircuit, ThumbsUp, ThumbsDown, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { MarkdownRenderer } from "@/lib/markdown";

export function SkillsPage() {
  const [skills, setSkills] = useState<any[]>([]);
  const [stats, setStats] = useState<any>({});
  const [language, setLanguage] = useState("all");
  const [search, setSearch] = useState("");
  const [newSkillName, setNewSkillName] = useState("");
  const [newSkillDesc, setNewSkillDesc] = useState("");
  const [newSkillCode, setNewSkillCode] = useState("");

  const fetchData = async () => {
    try {
      const [sList, sStats] = await Promise.all([
        prosperFetch("/skills").catch(()=>[]),
        prosperFetch("/skills/stats").catch(()=>({}))
      ]);
      setSkills(Array.isArray(sList) ? sList : []);
      setStats(sStats);
    } catch(e) {}
  };

  useEffect(() => { fetchData(); }, []);

  const filteredSkills = skills.filter(s => {
      const matchLang = language === "all" || s.language?.toLowerCase() === language.toLowerCase();
      const matchSearch = search ? (s.name?.toLowerCase().includes(search.toLowerCase()) || s.description?.toLowerCase().includes(search.toLowerCase())) : true;
      return matchLang && matchSearch;
  });

  const handleAdd = async () => {
      if(!newSkillName || !newSkillCode) return;
      try {
          await prosperFetch("/skills", {
              method: "POST",
              body: JSON.stringify({ name: newSkillName, description: newSkillDesc, code: newSkillCode, language: "python" })
          });
          toast.success("Skill added");
          setNewSkillName(""); setNewSkillDesc(""); setNewSkillCode("");
          fetchData();
      } catch(e) {}
  };

  const handleFeedback = async (id: string, success: boolean) => {
      try {
          await prosperFetch(`/skills/${id}/feedback`, {
              method: "POST",
              body: JSON.stringify({ success })
          });
          toast.success("Feedback submitted");
          fetchData();
      } catch(e) {}
  };

  const handleDelete = async (id: string) => {
      try {
          await prosperFetch(`/skills/${id}`, { method: "DELETE" });
          toast.success("Skill deleted");
          fetchData();
      } catch(e) {}
  };

  return (
    <div className="flex h-full gap-6">
      <div className="w-1/3 flex flex-col gap-6 overflow-y-auto pr-2 pb-6">
          <div className="grid grid-cols-2 gap-4">
              <Card>
                  <CardContent className="p-4 flex flex-col items-center text-center">
                      <span className="text-2xl font-bold">{stats.total_skills || 0}</span>
                      <span className="text-xs text-muted-foreground">Total Skills</span>
                  </CardContent>
              </Card>
              <Card>
                  <CardContent className="p-4 flex flex-col items-center text-center">
                      <span className="text-2xl font-bold text-green-500">{stats.success_rate || '0%'}</span>
                      <span className="text-xs text-muted-foreground">Avg Success</span>
                  </CardContent>
              </Card>
          </div>

          <div className="border-t pt-6 space-y-4">
              <h4 className="font-semibold text-sm">Teach New Skill</h4>
              <div className="space-y-2">
                  <Label>Name</Label>
                  <Input value={newSkillName} onChange={e=>setNewSkillName(e.target.value)} placeholder="e.g. read_pdf" />
              </div>
              <div className="space-y-2">
                  <Label>Description</Label>
                  <Textarea value={newSkillDesc} onChange={e=>setNewSkillDesc(e.target.value)} placeholder="What does it do?" className="resize-none"/>
              </div>
              <div className="space-y-2">
                  <Label>Code (Python)</Label>
                  <Textarea value={newSkillCode} onChange={e=>setNewSkillCode(e.target.value)} placeholder="def read_pdf(file_path):..." className="min-h-[150px] font-mono text-xs"/>
              </div>
              <Button onClick={handleAdd} className="w-full" disabled={!newSkillName || !newSkillCode}>Save Skill</Button>
          </div>
      </div>

      <div className="flex-1 flex flex-col border bg-card rounded-xl overflow-hidden">
          <div className="p-3 border-b bg-muted/50 flex gap-4 items-center">
              <Input placeholder="Search skills..." className="max-w-xs" value={search} onChange={e=>setSearch(e.target.value)} />
              <Select value={language} onValueChange={setLanguage}>
                  <SelectTrigger className="w-[150px]"><SelectValue/></SelectTrigger>
                  <SelectContent>
                      <SelectItem value="all">All Languages</SelectItem>
                      <SelectItem value="python">Python</SelectItem>
                      <SelectItem value="typescript">TypeScript</SelectItem>
                  </SelectContent>
              </Select>
          </div>
          <ScrollArea className="flex-1 p-4">
              <div className="flex flex-col gap-4">
                  {filteredSkills.map((s,i) => (
                      <Card key={i}>
                          <CardContent className="p-4 flex flex-col gap-3 relative">
                              <div className="flex justify-between items-start">
                                  <div>
                                      <div className="flex items-center gap-2">
                                          <h5 className="font-semibold">{s.name}</h5>
                                          <Badge variant="outline" className="text-[10px] uppercase">{s.language || 'python'}</Badge>
                                      </div>
                                      <p className="text-sm text-muted-foreground mt-1">{s.description}</p>
                                  </div>
                                  <div className="flex gap-2">
                                      <Button variant="ghost" size="icon" onClick={()=>handleFeedback(s.id, true)}><ThumbsUp className="h-4 w-4 text-green-500"/></Button>
                                      <Button variant="ghost" size="icon" onClick={()=>handleFeedback(s.id, false)}><ThumbsDown className="h-4 w-4 text-destructive"/></Button>
                                      <Button variant="ghost" size="icon" onClick={()=>handleDelete(s.id)}><Trash2 className="h-4 w-4 text-destructive opacity-50 hover:opacity-100"/></Button>
                                  </div>
                              </div>
                              
                              <div className="flex items-center gap-2 text-xs">
                                  <span className="text-muted-foreground w-20">Reliability:</span>
                                  <div className="flex-1 h-1.5 bg-muted rounded-full overflow-hidden">
                                      <div className="h-full bg-green-500" style={{width: `${s.success_rate ? s.success_rate*100 : 100}%`}}></div>
                                  </div>
                                  <span>{s.success_rate ? Math.round(s.success_rate*100) : 100}%</span>
                              </div>

                              {s.code && (
                                  <details className="mt-2 text-sm border rounded bg-muted/30">
                                      <summary className="p-2 cursor-pointer text-muted-foreground select-none">View Code</summary>
                                      <div className="p-4 pt-0">
                                          <MarkdownRenderer content={`\`\`\`python\n${s.code}\n\`\`\``} />
                                      </div>
                                  </details>
                              )}
                          </CardContent>
                      </Card>
                  ))}
                  {filteredSkills.length === 0 && (
                      <div className="py-12 flex flex-col items-center text-muted-foreground border border-dashed rounded-lg">
                          <BrainCircuit className="h-10 w-10 mb-4 opacity-20" />
                          No skills found matching your criteria.
                      </div>
                  )}
              </div>
          </ScrollArea>
      </div>
    </div>
  );
}
