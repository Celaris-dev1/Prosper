import { useState, useEffect } from "react";
import { prosperFetch } from "@/lib/prosper";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Slider } from "@/components/ui/slider";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Card, CardContent } from "@/components/ui/card";
import { ScrollArea } from "@/components/ui/scroll-area";
import { BookOpen, Calendar, Pause, Play, Trash2, RefreshCw, FastForward } from "lucide-react";
import { toast } from "sonner";
import { StatusDot } from "@/components/StatusDot";

export function LearnPage() {
  const [topic, setTopic] = useState("");
  const [seedUrls, setSeedUrls] = useState("");
  const [maxPages, setMaxPages] = useState([10]);
  const [interval, setInterval] = useState("daily");

  const [topics, setTopics] = useState<any[]>([]);
  const [schedules, setSchedules] = useState<any[]>([]);

  // Set initial topic from window property (set by chat command)
  useEffect(() => {
    const initialTopic = (window as any).initialLearnTopic;
    if (initialTopic) {
      setTopic(initialTopic);
      // Clear it so it doesn't persist
      delete (window as any).initialLearnTopic;
    }
  }, []);

  const fetchData = async () => {
    try {
      const [t, s] = await Promise.all([
        prosperFetch("/learn/topics").catch(()=>[]),
        prosperFetch("/learn/schedules").catch(()=>[])
      ]);
      setTopics(Array.isArray(t) ? t : []);
      setSchedules(Array.isArray(s) ? s : []);
    } catch(e) {}
  };

  useEffect(() => {
    fetchData();
  }, []);

  const handleLearn = async () => {
    if(!topic) return;
    try {
      const urls = seedUrls.split("\n").filter(x => x.trim());
      await prosperFetch("/learn", {
        method: "POST",
        body: JSON.stringify({ topic, seed_urls: urls, max_pages: maxPages[0] })
      });
      toast.success("Learning initiated");
      fetchData();
    } catch(e) {}
  };

  const handleSchedule = async () => {
    if(!topic) return;
    try {
      await prosperFetch("/learn/schedule", {
        method: "POST",
        body: JSON.stringify({ topic, interval })
      });
      toast.success("Schedule created");
      fetchData();
    } catch(e) {}
  };

  const handleForgetTopic = async (topicName: string) => {
    try {
      await prosperFetch(`/learn/forget/${encodeURIComponent(topicName)}`, { method: "POST" });
      toast.success(`Topic "${topicName}" removed`);
      fetchData();
    } catch(e) {}
  };

  const handleScheduleAction = async (id: string, action: "pause" | "resume" | "run-now") => {
    try {
      await prosperFetch(`/learn/schedule/${id}/${action}`, { method: "POST" });
      const labels = { pause: "Paused", resume: "Resumed", "run-now": "Running now" };
      toast.success(labels[action]);
      fetchData();
    } catch(e) {}
  };

  return (
    <div className="flex h-full w-full gap-6">
      <div className="w-1/3 flex flex-col gap-6 overflow-y-auto pr-2 pb-6">
        <div className="space-y-2">
          <Label>Topic</Label>
          <Input value={topic} onChange={(e) => setTopic(e.target.value)} placeholder="What should Prosper learn?" />
        </div>

        <div className="space-y-2">
          <Label>Seed URLs (One per line)</Label>
          <Textarea
            value={seedUrls}
            onChange={(e) => setSeedUrls(e.target.value)}
            placeholder="https://docs..."
            className="resize-none"
          />
        </div>

        <div className="space-y-4">
          <div className="flex justify-between">
            <Label>Max Pages to crawl</Label>
            <span className="text-xs text-muted-foreground">{maxPages[0]}</span>
          </div>
          <Slider value={maxPages} onValueChange={setMaxPages} max={50} min={1} step={1} />
        </div>

        <div className="flex gap-2">
            <Button onClick={handleLearn} className="flex-1" disabled={!topic}>
                <BookOpen className="w-4 h-4 mr-2" /> Learn Now
            </Button>
        </div>

        <div className="border-t my-2 pt-6 space-y-4">
            <h4 className="font-semibold text-sm">Schedule Learning</h4>
            <div className="space-y-2">
                <Label>Interval</Label>
                <Select value={interval} onValueChange={setInterval}>
                    <SelectTrigger><SelectValue/></SelectTrigger>
                    <SelectContent>
                        <SelectItem value="hourly">Hourly</SelectItem>
                        <SelectItem value="daily">Daily</SelectItem>
                        <SelectItem value="weekly">Weekly</SelectItem>
                    </SelectContent>
                </Select>
                <Button onClick={handleSchedule} variant="secondary" className="w-full" disabled={!topic}>
                    <Calendar className="w-4 h-4 mr-2" /> Schedule
                </Button>
            </div>
        </div>
      </div>

      <div className="flex-1 flex flex-col gap-6 min-h-0">
        <div className="flex-1 min-w-0 border rounded-xl bg-card overflow-hidden flex flex-col min-h-0">
            <div className="border-b p-3 bg-muted/50 font-medium text-sm flex items-center justify-between">
              <span>Active Knowledge Topics</span>
              <Button size="sm" variant="ghost" onClick={fetchData} className="h-7 gap-1.5">
                <RefreshCw className="h-3 w-3" /> Refresh
              </Button>
            </div>
            <ScrollArea className="flex-1 p-4">
                <div className="flex flex-col gap-3">
                    {topics.map((t, i) => (
                        <Card key={i}>
                            <CardContent className="p-4 flex items-center justify-between">
                                <div>
                                    <h5 className="font-semibold">{t.topic}</h5>
                                    <div className="flex gap-4 mt-2 text-xs text-muted-foreground">
                                        <span>Pages: {t.pages_crawled}</span>
                                        <span>Crystals: {t.crystals_extracted}</span>
                                    </div>
                                </div>
                                <div className="flex flex-col items-end gap-2">
                                    <div className="flex items-center gap-2 text-xs">
                                        <StatusDot status={t.status === 'learning' ? 'active' : 'online'} />
                                        {t.status}
                                    </div>
                                    <Button
                                      size="sm"
                                      variant="ghost"
                                      className="h-6 text-xs text-destructive gap-1"
                                      onClick={() => handleForgetTopic(t.topic)}
                                    >
                                      <Trash2 className="h-3 w-3" /> Forget
                                    </Button>
                                </div>
                            </CardContent>
                        </Card>
                    ))}
                    {topics.length === 0 && <div className="text-center p-8 text-muted-foreground border-dashed border rounded-lg">No topics currently being learned</div>}
                </div>
            </ScrollArea>
        </div>

        <div className="flex-1 min-w-0 border rounded-xl bg-card overflow-hidden flex flex-col min-h-0">
            <div className="border-b p-3 bg-muted/50 font-medium text-sm">Schedules</div>
            <ScrollArea className="flex-1 p-4">
                <div className="flex flex-col gap-3">
                    {schedules.map((s, i) => (
                        <Card key={i}>
                            <CardContent className="p-4 flex items-center justify-between">
                                <div className="flex items-center gap-4">
                                    <Calendar className="h-8 w-8 text-muted-foreground" />
                                    <div>
                                        <h5 className="font-medium">{s.topic}</h5>
                                        <p className="text-xs text-muted-foreground">
                                          Runs {s.interval}
                                          {s.status && ` · ${s.status}`}
                                        </p>
                                    </div>
                                </div>
                                <div className="flex gap-1">
                                    {s.status === "paused" ? (
                                      <Button
                                        variant="ghost"
                                        size="icon"
                                        title="Resume"
                                        onClick={() => handleScheduleAction(s.id, "resume")}
                                      >
                                        <Play className="h-4 w-4 text-green-500"/>
                                      </Button>
                                    ) : (
                                      <Button
                                        variant="ghost"
                                        size="icon"
                                        title="Pause"
                                        onClick={() => handleScheduleAction(s.id, "pause")}
                                      >
                                        <Pause className="h-4 w-4"/>
                                      </Button>
                                    )}
                                    <Button
                                      variant="ghost"
                                      size="icon"
                                      title="Run now"
                                      onClick={() => handleScheduleAction(s.id, "run-now")}
                                    >
                                      <FastForward className="h-4 w-4 text-primary"/>
                                    </Button>
                                    <Button
                                      variant="ghost"
                                      size="icon"
                                      title="Delete schedule"
                                      className="text-destructive"
                                      onClick={() => handleForgetTopic(s.topic)}
                                    >
                                      <Trash2 className="h-4 w-4"/>
                                    </Button>
                                </div>
                            </CardContent>
                        </Card>
                    ))}
                    {schedules.length === 0 && <div className="text-center p-8 text-muted-foreground border-dashed border rounded-lg">No schedules active</div>}
                </div>
            </ScrollArea>
        </div>
      </div>
    </div>
  );
}