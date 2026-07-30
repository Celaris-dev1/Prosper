import { useState } from "react";
import { prosperFetch } from "@/lib/prosper";
import { usePersist } from "@/lib/usePersist";
import { MarkdownRenderer } from "@/lib/markdown";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Card, CardContent } from "@/components/ui/card";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Badge } from "@/components/ui/badge";
import { toast } from "sonner";
import { Sparkles, Youtube, TrendingUp, Users, BarChart2, Repeat2 } from "lucide-react";
import { motion } from "framer-motion";

function ResultPanel({ loading, result, placeholder }: { loading: boolean; result: any; placeholder: string }) {
  const text = result
    ? typeof result === "string"
      ? result
      : result.script || result.hooks || result.titles || result.thumbnail_concept || result.ai_analysis || result.comparison_analysis || JSON.stringify(result, null, 2)
    : null;
  return (
    <div className="flex-1 min-w-0 border rounded-xl bg-card overflow-hidden flex flex-col min-h-0">
      <ScrollArea className="flex-1 p-5">
        {loading ? (
          <div className="flex flex-col items-center justify-center h-40 text-muted-foreground gap-3">
            <span className="relative flex h-3 w-3">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-primary opacity-75" />
              <span className="relative inline-flex rounded-full h-3 w-3 bg-primary" />
            </span>
            Generating...
          </div>
        ) : text ? (
          <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
            <MarkdownRenderer content={text} />
          </motion.div>
        ) : (
          <div className="h-40 flex items-center justify-center text-muted-foreground text-sm opacity-40">
            {placeholder}
          </div>
        )}
      </ScrollArea>
    </div>
  );
}

/* ── VIRAL TABS ─────────────────────────────────────── */

function ScriptTab() {
  const [topic, setTopic] = usePersist("viral_script_topic", "");
  const [platform, setPlatform] = usePersist("viral_script_platform", "youtube");
  const [style, setStyle] = usePersist("viral_script_style", "educational");
  const [duration, setDuration] = usePersist("viral_script_dur", "7");
  const [result, setResult] = usePersist<any>("viral_script_result", null);
  const [loading, setLoading] = useState(false);

  const run = async () => {
    if (!topic.trim()) return;
    setLoading(true);
    try {
      const res = await prosperFetch("/viral/script", {
        method: "POST",
        body: JSON.stringify({ topic, platform, style, duration_minutes: parseFloat(duration), include_broll_cues: true }),
      });
      setResult(res);
    } catch {} finally { setLoading(false); }
  };

  return (
    <div className="flex h-full gap-4">
      <div className="w-64 flex flex-col gap-3 shrink-0">
        <div className="space-y-1"><Label className="text-xs text-muted-foreground">Topic</Label>
          <Textarea value={topic} onChange={(e) => setTopic(e.target.value)} placeholder="What's the video about?" className="resize-none min-h-20 text-sm" /></div>
        <div className="space-y-1"><Label className="text-xs text-muted-foreground">Platform</Label>
          <Select value={platform} onValueChange={setPlatform}>
            <SelectTrigger className="text-xs"><SelectValue /></SelectTrigger>
            <SelectContent><SelectItem value="youtube">YouTube</SelectItem><SelectItem value="tiktok">TikTok</SelectItem><SelectItem value="instagram">Instagram</SelectItem><SelectItem value="podcast">Podcast</SelectItem></SelectContent>
          </Select></div>
        <div className="space-y-1"><Label className="text-xs text-muted-foreground">Style</Label>
          <Select value={style} onValueChange={setStyle}>
            <SelectTrigger className="text-xs"><SelectValue /></SelectTrigger>
            <SelectContent><SelectItem value="educational">Educational</SelectItem><SelectItem value="entertainment">Entertainment</SelectItem><SelectItem value="storytime">Storytime</SelectItem><SelectItem value="tutorial">Tutorial</SelectItem><SelectItem value="documentary">Documentary</SelectItem><SelectItem value="vlog">Vlog</SelectItem></SelectContent>
          </Select></div>
        <div className="space-y-1"><Label className="text-xs text-muted-foreground">Duration (min)</Label>
          <Input value={duration} onChange={(e) => setDuration(e.target.value)} type="number" min="0.5" max="60" step="0.5" className="text-sm" /></div>
        <Button onClick={run} disabled={loading || !topic.trim()} className="gap-2"><Sparkles className="w-4 h-4" />{loading ? "Writing..." : "Generate Script"}</Button>
      </div>
      <ResultPanel loading={loading} result={result} placeholder="Full video script with timestamps and B-roll cues" />
    </div>
  );
}

function HooksTab() {
  const [topic, setTopic] = usePersist("viral_hooks_topic", "");
  const [platform, setPlatform] = usePersist("viral_hooks_platform", "youtube");
  const [style, setStyle] = usePersist("viral_hooks_style", "all");
  const [count, setCount] = usePersist("viral_hooks_count", "10");
  const [result, setResult] = usePersist<any>("viral_hooks_result", null);
  const [loading, setLoading] = useState(false);

  const run = async () => {
    if (!topic.trim()) return;
    setLoading(true);
    try {
      const res = await prosperFetch("/viral/hooks", { method: "POST", body: JSON.stringify({ topic, platform, style, count: parseInt(count) }) });
      setResult(res);
    } catch {} finally { setLoading(false); }
  };

  return (
    <div className="flex h-full gap-4">
      <div className="w-64 flex flex-col gap-3 shrink-0">
        <div className="space-y-1"><Label className="text-xs text-muted-foreground">Topic</Label><Textarea value={topic} onChange={(e) => setTopic(e.target.value)} placeholder="Video topic" className="resize-none min-h-20 text-sm" /></div>
        <div className="space-y-1"><Label className="text-xs text-muted-foreground">Platform</Label>
          <Select value={platform} onValueChange={setPlatform}><SelectTrigger className="text-xs"><SelectValue /></SelectTrigger><SelectContent><SelectItem value="youtube">YouTube</SelectItem><SelectItem value="tiktok">TikTok</SelectItem><SelectItem value="shorts">Shorts</SelectItem><SelectItem value="instagram">Instagram</SelectItem><SelectItem value="any">Any</SelectItem></SelectContent></Select></div>
        <div className="space-y-1"><Label className="text-xs text-muted-foreground">Hook Style</Label>
          <Select value={style} onValueChange={setStyle}><SelectTrigger className="text-xs"><SelectValue /></SelectTrigger><SelectContent><SelectItem value="all">All styles</SelectItem><SelectItem value="question">Question</SelectItem><SelectItem value="controversy">Controversy</SelectItem><SelectItem value="story">Story</SelectItem><SelectItem value="statistic">Statistic</SelectItem><SelectItem value="challenge">Challenge</SelectItem></SelectContent></Select></div>
        <div className="space-y-1"><Label className="text-xs text-muted-foreground">Count</Label><Input value={count} onChange={(e) => setCount(e.target.value)} type="number" min="1" max="30" className="text-sm" /></div>
        <Button onClick={run} disabled={loading || !topic.trim()} className="gap-2"><Sparkles className="w-4 h-4" />{loading ? "Generating..." : "Generate Hooks"}</Button>
      </div>
      <ResultPanel loading={loading} result={result} placeholder="Scroll-stopping hooks ranked by virality potential" />
    </div>
  );
}

function TitlesTab() {
  const [topic, setTopic] = usePersist("viral_titles_topic", "");
  const [style, setStyle] = usePersist("viral_titles_style", "all");
  const [keyword, setKeyword] = usePersist("viral_titles_keyword", "");
  const [count, setCount] = usePersist("viral_titles_count", "15");
  const [result, setResult] = usePersist<any>("viral_titles_result", null);
  const [loading, setLoading] = useState(false);

  const run = async () => {
    if (!topic.trim()) return;
    setLoading(true);
    try {
      const res = await prosperFetch("/viral/titles", { method: "POST", body: JSON.stringify({ topic, style, count: parseInt(count), target_keyword: keyword || undefined }) });
      setResult(res);
    } catch {} finally { setLoading(false); }
  };

  return (
    <div className="flex h-full gap-4">
      <div className="w-64 flex flex-col gap-3 shrink-0">
        <div className="space-y-1"><Label className="text-xs text-muted-foreground">Topic</Label><Textarea value={topic} onChange={(e) => setTopic(e.target.value)} placeholder="Video topic" className="resize-none min-h-20 text-sm" /></div>
        <div className="space-y-1"><Label className="text-xs text-muted-foreground">Style</Label>
          <Select value={style} onValueChange={setStyle}><SelectTrigger className="text-xs"><SelectValue /></SelectTrigger><SelectContent><SelectItem value="all">All</SelectItem><SelectItem value="clickbait">Clickbait</SelectItem><SelectItem value="seo">SEO</SelectItem><SelectItem value="emotional">Emotional</SelectItem><SelectItem value="curiosity">Curiosity</SelectItem><SelectItem value="listicle">Listicle</SelectItem></SelectContent></Select></div>
        <div className="space-y-1"><Label className="text-xs text-muted-foreground">Target Keyword (optional)</Label><Input value={keyword} onChange={(e) => setKeyword(e.target.value)} placeholder="e.g. learn guitar fast" className="text-sm" /></div>
        <div className="space-y-1"><Label className="text-xs text-muted-foreground">Count</Label><Input value={count} onChange={(e) => setCount(e.target.value)} type="number" min="1" max="50" className="text-sm" /></div>
        <Button onClick={run} disabled={loading || !topic.trim()} className="gap-2"><TrendingUp className="w-4 h-4" />{loading ? "Generating..." : "Generate Titles"}</Button>
      </div>
      <ResultPanel loading={loading} result={result} placeholder="SEO + viral title variations with CTR ratings" />
    </div>
  );
}

function ThumbnailTab() {
  const [title, setTitle] = usePersist("viral_thumb_title", "");
  const [style, setStyle] = usePersist("viral_thumb_style", "mrbeast");
  const [platform, setPlatform] = usePersist("viral_thumb_platform", "youtube");
  const [colorMood, setColorMood] = usePersist("viral_thumb_color", "");
  const [result, setResult] = usePersist<any>("viral_thumb_result", null);
  const [loading, setLoading] = useState(false);

  const run = async () => {
    if (!title.trim()) return;
    setLoading(true);
    try {
      const res = await prosperFetch("/viral/thumbnail", { method: "POST", body: JSON.stringify({ title, style, platform, color_mood: colorMood || undefined }) });
      setResult(res);
    } catch {} finally { setLoading(false); }
  };

  return (
    <div className="flex h-full gap-4">
      <div className="w-64 flex flex-col gap-3 shrink-0">
        <div className="space-y-1"><Label className="text-xs text-muted-foreground">Video Title</Label><Input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Your video title" className="text-sm" /></div>
        <div className="space-y-1"><Label className="text-xs text-muted-foreground">Thumbnail Style</Label>
          <Select value={style} onValueChange={setStyle}><SelectTrigger className="text-xs"><SelectValue /></SelectTrigger><SelectContent><SelectItem value="mrbeast">MrBeast</SelectItem><SelectItem value="minimalist">Minimalist</SelectItem><SelectItem value="text-heavy">Text Heavy</SelectItem><SelectItem value="reaction">Reaction</SelectItem><SelectItem value="split-screen">Split Screen</SelectItem><SelectItem value="custom">Custom</SelectItem></SelectContent></Select></div>
        <div className="space-y-1"><Label className="text-xs text-muted-foreground">Platform</Label>
          <Select value={platform} onValueChange={setPlatform}><SelectTrigger className="text-xs"><SelectValue /></SelectTrigger><SelectContent><SelectItem value="youtube">YouTube</SelectItem><SelectItem value="tiktok">TikTok</SelectItem><SelectItem value="instagram">Instagram</SelectItem></SelectContent></Select></div>
        <div className="space-y-1"><Label className="text-xs text-muted-foreground">Color Mood (optional)</Label><Input value={colorMood} onChange={(e) => setColorMood(e.target.value)} placeholder="e.g. neon cyberpunk" className="text-sm" /></div>
        <Button onClick={run} disabled={loading || !title.trim()} className="gap-2"><Sparkles className="w-4 h-4" />{loading ? "Designing..." : "Design Thumbnail"}</Button>
      </div>
      <ResultPanel loading={loading} result={result} placeholder="Thumbnail concept + AI image prompt + psychology" />
    </div>
  );
}

function RepurposeTab() {
  const [sourceText, setSourceText] = usePersist("viral_repurpose_text", "");
  const [sourceType, setSourceType] = usePersist("viral_repurpose_type", "article");
  const [targetPlatform, setTargetPlatform] = usePersist("viral_repurpose_platform", "youtube");
  const [targetDuration, setTargetDuration] = usePersist("viral_repurpose_dur", "8");
  const [result, setResult] = usePersist<any>("viral_repurpose_result", null);
  const [loading, setLoading] = useState(false);

  const run = async () => {
    if (!sourceText.trim()) return;
    setLoading(true);
    try {
      const res = await prosperFetch("/viral/repurpose", { method: "POST", body: JSON.stringify({ source_text: sourceText, source_type: sourceType, target_platform: targetPlatform, target_duration_minutes: parseFloat(targetDuration) }) });
      setResult(res);
    } catch {} finally { setLoading(false); }
  };

  return (
    <div className="flex h-full gap-4">
      <div className="w-64 flex flex-col gap-3 shrink-0">
        <div className="space-y-1"><Label className="text-xs text-muted-foreground">Source Content</Label><Textarea value={sourceText} onChange={(e) => setSourceText(e.target.value)} placeholder="Paste article, blog post, tweet thread..." className="resize-none min-h-32 text-sm" /></div>
        <div className="space-y-1"><Label className="text-xs text-muted-foreground">Source Type</Label>
          <Select value={sourceType} onValueChange={setSourceType}><SelectTrigger className="text-xs"><SelectValue /></SelectTrigger><SelectContent><SelectItem value="article">Article</SelectItem><SelectItem value="blog">Blog</SelectItem><SelectItem value="tweet_thread">Tweet Thread</SelectItem><SelectItem value="reddit_post">Reddit Post</SelectItem><SelectItem value="research_paper">Research Paper</SelectItem></SelectContent></Select></div>
        <div className="space-y-1"><Label className="text-xs text-muted-foreground">Target Platform</Label>
          <Select value={targetPlatform} onValueChange={setTargetPlatform}><SelectTrigger className="text-xs"><SelectValue /></SelectTrigger><SelectContent><SelectItem value="youtube">YouTube</SelectItem><SelectItem value="tiktok">TikTok</SelectItem><SelectItem value="shorts">Shorts</SelectItem></SelectContent></Select></div>
        <div className="space-y-1"><Label className="text-xs text-muted-foreground">Duration (min)</Label><Input value={targetDuration} onChange={(e) => setTargetDuration(e.target.value)} type="number" min="0.5" max="30" step="0.5" className="text-sm" /></div>
        <Button onClick={run} disabled={loading || !sourceText.trim()} className="gap-2"><Repeat2 className="w-4 h-4" />{loading ? "Repurposing..." : "Repurpose"}</Button>
      </div>
      <ResultPanel loading={loading} result={result} placeholder="Text → viral video script" />
    </div>
  );
}

/* ── YOUTUBE TABS ───────────────────────────────────── */

function AnalyzeTab() {
  const [url, setUrl] = usePersist("yt_analyze_url", "");
  const [result, setResult] = usePersist<any>("yt_analyze_result", null);
  const [loading, setLoading] = useState(false);

  const run = async () => {
    if (!url.trim()) return;
    setLoading(true);
    try {
      const res = await prosperFetch("/youtube/analyze", { method: "POST", body: JSON.stringify({ url: url.trim(), include_transcript: true, include_comments: true, generate_summary: true }) });
      setResult(res);
    } catch {} finally { setLoading(false); }
  };

  return (
    <div className="flex flex-col h-full gap-4">
      <div className="flex gap-3 items-end">
        <div className="flex-1 space-y-1"><Label className="text-xs text-muted-foreground">YouTube URL</Label>
          <Input value={url} onChange={(e) => setUrl(e.target.value)} onKeyDown={(e) => e.key === "Enter" && run()} placeholder="https://youtube.com/watch?v=..." /></div>
        <Button onClick={run} disabled={loading || !url.trim()} className="gap-2"><Youtube className="w-4 h-4" />{loading ? "Analyzing..." : "Analyze"}</Button>
      </div>
      {result && !loading && (
        <div className="grid grid-cols-4 gap-3 shrink-0">
          {[
            { label: "Views", value: result.views?.toLocaleString() || "N/A" },
            { label: "Likes", value: result.likes?.toLocaleString() || "N/A" },
            { label: "Comments", value: result.comments_count?.toLocaleString() || "N/A" },
            { label: "Duration", value: result.duration || "N/A" },
          ].map(({ label, value }) => (
            <Card key={label}><CardContent className="p-3"><div className="text-xs text-muted-foreground">{label}</div><div className="text-lg font-bold font-mono">{value}</div></CardContent></Card>
          ))}
        </div>
      )}
      {result?.thumbnail && <img src={result.thumbnail} alt={result.title} className="rounded-lg w-64 shrink-0 object-cover" />}
      <ResultPanel loading={loading} result={result?.ai_analysis ? { ai_analysis: result.ai_analysis } : result} placeholder="AI analysis with hook breakdown, engagement patterns, and takeaways" />
    </div>
  );
}

function ChannelTab() {
  const [channelId, setChannelId] = usePersist("yt_channel_id", "");
  const [maxVideos, setMaxVideos] = usePersist("yt_channel_max", "10");
  const [result, setResult] = usePersist<any>("yt_channel_result", null);
  const [loading, setLoading] = useState(false);

  const run = async () => {
    if (!channelId.trim()) return;
    setLoading(true);
    try {
      const res = await prosperFetch("/youtube/channel", { method: "POST", body: JSON.stringify({ channel_id: channelId.trim(), max_videos: parseInt(maxVideos), order: "viewCount" }) });
      setResult(res);
    } catch {} finally { setLoading(false); }
  };

  return (
    <div className="flex flex-col h-full gap-4">
      <div className="flex gap-3 items-end">
        <div className="flex-1 space-y-1"><Label className="text-xs text-muted-foreground">Channel ID or @handle</Label>
          <Input value={channelId} onChange={(e) => setChannelId(e.target.value)} onKeyDown={(e) => e.key === "Enter" && run()} placeholder="@mkbhd or UCxxxxxx..." /></div>
        <div className="w-24 space-y-1"><Label className="text-xs text-muted-foreground">Top N</Label><Input value={maxVideos} onChange={(e) => setMaxVideos(e.target.value)} type="number" min="1" max="50" /></div>
        <Button onClick={run} disabled={loading || !channelId.trim()} className="gap-2"><Users className="w-4 h-4" />{loading ? "Loading..." : "Analyze"}</Button>
      </div>
      {result && (
        <div className="grid grid-cols-3 gap-3 shrink-0">
          {[
            { label: "Channel", value: result.channel_name },
            { label: "Subscribers", value: result.subscribers?.toLocaleString() || "N/A" },
            { label: "Total Views", value: result.total_views?.toLocaleString() || "N/A" },
          ].map(({ label, value }) => (
            <Card key={label}><CardContent className="p-3"><div className="text-xs text-muted-foreground">{label}</div><div className="text-base font-bold truncate">{value}</div></CardContent></Card>
          ))}
        </div>
      )}
      <div className="flex-1 min-w-0 border rounded-xl bg-card overflow-hidden min-h-0">
        <ScrollArea className="h-full p-4">
          {loading ? <div className="text-center text-muted-foreground text-sm py-12">Loading channel...</div>
            : result?.videos?.length > 0 ? (
              <div className="space-y-2">
                {result.videos.map((v: any, i: number) => (
                  <div key={v.video_id} className="flex items-center gap-3 border rounded-lg p-3 bg-muted/20">
                    <span className="text-xs font-mono text-muted-foreground w-5 text-right">{i + 1}</span>
                    {v.thumbnail && <img src={v.thumbnail} alt={v.title} className="w-20 h-12 object-cover rounded" />}
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium truncate">{v.title}</p>
                      <div className="flex gap-3 text-xs text-muted-foreground mt-0.5">
                        <span>{v.views?.toLocaleString()} views</span>
                        <span>{v.likes?.toLocaleString()} likes</span>
                        <span>{v.duration}</span>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            ) : <div className="text-center text-muted-foreground text-sm py-20 opacity-40">Enter a channel ID or @handle above</div>}
        </ScrollArea>
      </div>
    </div>
  );
}

function TrendingTab() {
  const [region, setRegion] = usePersist("yt_trending_region", "US");
  const [category, setCategory] = usePersist("yt_trending_cat", "0");
  const [result, setResult] = usePersist<any[]>("yt_trending_result", []);
  const [loading, setLoading] = useState(false);

  const run = async () => {
    setLoading(true);
    try {
      const res = await prosperFetch("/youtube/trending", { method: "POST", body: JSON.stringify({ region_code: region, category_id: category, max_results: 20 }) });
      setResult(res.trending || []);
    } catch {} finally { setLoading(false); }
  };

  return (
    <div className="flex flex-col h-full gap-4">
      <div className="flex gap-3 items-end">
        <div className="space-y-1"><Label className="text-xs text-muted-foreground">Region</Label>
          <Select value={region} onValueChange={setRegion}><SelectTrigger className="w-24 text-xs"><SelectValue /></SelectTrigger><SelectContent><SelectItem value="US">US</SelectItem><SelectItem value="GB">GB</SelectItem><SelectItem value="CA">CA</SelectItem><SelectItem value="AU">AU</SelectItem><SelectItem value="IN">IN</SelectItem><SelectItem value="NG">NG</SelectItem><SelectItem value="GH">GH</SelectItem><SelectItem value="ZA">ZA</SelectItem></SelectContent></Select></div>
        <div className="space-y-1"><Label className="text-xs text-muted-foreground">Category</Label>
          <Select value={category} onValueChange={setCategory}><SelectTrigger className="w-36 text-xs"><SelectValue /></SelectTrigger><SelectContent><SelectItem value="0">All</SelectItem><SelectItem value="10">Music</SelectItem><SelectItem value="17">Sports</SelectItem><SelectItem value="24">Entertainment</SelectItem><SelectItem value="28">Sci-Tech</SelectItem></SelectContent></Select></div>
        <Button onClick={run} disabled={loading} className="gap-2"><TrendingUp className="w-4 h-4" />{loading ? "Loading..." : "Fetch Trending"}</Button>
      </div>
      <div className="flex-1 min-w-0 border rounded-xl bg-card overflow-hidden min-h-0">
        <ScrollArea className="h-full p-4">
          {loading ? <div className="text-center text-muted-foreground text-sm py-12">Fetching trending...</div>
            : result.length > 0 ? (
              <div className="space-y-2">
                {result.map((v: any, i: number) => (
                  <div key={v.video_id} className="flex items-center gap-3 border rounded-lg p-3 bg-muted/20">
                    <span className="text-xs font-mono text-primary w-5 text-right font-bold">#{i + 1}</span>
                    {v.thumbnail && <img src={v.thumbnail} alt={v.title} className="w-20 h-12 object-cover rounded" />}
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium truncate">{v.title}</p>
                      <div className="flex gap-3 text-xs text-muted-foreground mt-0.5">
                        <span>{v.channel}</span>
                        <span>{v.views?.toLocaleString()} views</span>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            ) : <div className="text-center text-muted-foreground text-sm py-20 opacity-40"><TrendingUp className="w-8 h-8 mx-auto mb-2 opacity-50" />Fetch trending videos above</div>}
        </ScrollArea>
      </div>
    </div>
  );
}

function CompetitorsTab() {
  const [urls, setUrls] = usePersist("yt_comp_urls", ["", ""]);
  const [result, setResult] = usePersist<any>("yt_comp_result", null);
  const [loading, setLoading] = useState(false);

  const run = async () => {
    const validUrls = urls.filter((u) => u.trim());
    if (validUrls.length < 2) { toast.error("Add at least 2 video URLs"); return; }
    setLoading(true);
    try {
      const res = await prosperFetch("/youtube/competitors", { method: "POST", body: JSON.stringify({ video_urls: validUrls }) });
      setResult(res);
    } catch {} finally { setLoading(false); }
  };

  return (
    <div className="flex h-full gap-4">
      <div className="w-72 flex flex-col gap-3 shrink-0">
        <Label className="text-xs text-muted-foreground">Video URLs to Compare</Label>
        {urls.map((u, i) => (
          <div key={i} className="flex gap-1.5">
            <Input value={u} onChange={(e) => { const next = [...urls]; next[i] = e.target.value; setUrls(next); }} placeholder={`URL ${i + 1}`} className="text-xs" />
            {urls.length > 2 && <Button variant="ghost" size="icon" className="h-9 w-9 shrink-0" onClick={() => setUrls(urls.filter((_, j) => j !== i))}>×</Button>}
          </div>
        ))}
        {urls.length < 10 && <Button variant="outline" size="sm" className="text-xs" onClick={() => setUrls([...urls, ""])}>+ Add Video</Button>}
        <Button onClick={run} disabled={loading} className="gap-2 mt-auto"><BarChart2 className="w-4 h-4" />{loading ? "Comparing..." : "Compare Videos"}</Button>
      </div>
      <div className="flex-1 flex flex-col gap-3 min-h-0">
        {result?.videos?.filter((v: any) => !v.error).length > 0 && (
          <div className="grid grid-cols-2 gap-2 shrink-0">
            {result.videos.filter((v: any) => !v.error).map((v: any) => (
              <div key={v.video_id} className="flex gap-2 border rounded-lg p-2 bg-card">
                {v.thumbnail && <img src={v.thumbnail} alt={v.title} className="w-16 h-10 object-cover rounded shrink-0" />}
                <div className="min-w-0"><p className="text-xs font-medium truncate">{v.title}</p><p className="text-[10px] text-muted-foreground">{v.views?.toLocaleString()} views</p></div>
              </div>
            ))}
          </div>
        )}
        <ResultPanel loading={loading} result={result?.comparison_analysis ? { comparison_analysis: result.comparison_analysis } : null} placeholder="Compare 2+ videos to get a competitive intelligence report" />
      </div>
    </div>
  );
}

/* ── MAIN PAGE ─────────────────────────────────────── */

export function ContentPage() {
  return (
    <div className="flex flex-col h-full w-full">
      <Tabs defaultValue="script" className="flex-1 flex flex-col min-h-0">
        <TabsList className="self-start mb-4 flex-wrap h-auto gap-1">
          <TabsTrigger value="script"><Sparkles className="w-3 h-3 mr-1" />Script</TabsTrigger>
          <TabsTrigger value="hooks">Hooks</TabsTrigger>
          <TabsTrigger value="titles">Titles</TabsTrigger>
          <TabsTrigger value="thumbnail">Thumbnail</TabsTrigger>
          <TabsTrigger value="repurpose"><Repeat2 className="w-3 h-3 mr-1" />Repurpose</TabsTrigger>
          <TabsTrigger value="analyze"><Youtube className="w-3 h-3 mr-1" />Analyze Video</TabsTrigger>
          <TabsTrigger value="channel">Channel</TabsTrigger>
          <TabsTrigger value="trending"><TrendingUp className="w-3 h-3 mr-1" />Trending</TabsTrigger>
          <TabsTrigger value="competitors"><BarChart2 className="w-3 h-3 mr-1" />Competitors</TabsTrigger>
        </TabsList>
        <TabsContent value="script" className="flex-1 mt-0 min-h-0"><ScriptTab /></TabsContent>
        <TabsContent value="hooks" className="flex-1 mt-0 min-h-0"><HooksTab /></TabsContent>
        <TabsContent value="titles" className="flex-1 mt-0 min-h-0"><TitlesTab /></TabsContent>
        <TabsContent value="thumbnail" className="flex-1 mt-0 min-h-0"><ThumbnailTab /></TabsContent>
        <TabsContent value="repurpose" className="flex-1 mt-0 min-h-0"><RepurposeTab /></TabsContent>
        <TabsContent value="analyze" className="flex-1 mt-0 min-h-0"><AnalyzeTab /></TabsContent>
        <TabsContent value="channel" className="flex-1 mt-0 min-h-0"><ChannelTab /></TabsContent>
        <TabsContent value="trending" className="flex-1 mt-0 min-h-0"><TrendingTab /></TabsContent>
        <TabsContent value="competitors" className="flex-1 mt-0 min-h-0"><CompetitorsTab /></TabsContent>
      </Tabs>
    </div>
  );
}
