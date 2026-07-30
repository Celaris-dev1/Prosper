import { useState, useEffect } from "react";
import { prosperFetch } from "@/lib/prosper";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Pin, Network, GitMerge, Trash2, HardDrive, Search, AlertTriangle } from "lucide-react";
import { toast } from "sonner";
import { MarkdownRenderer } from "@/lib/markdown";

export function MemoryPage() {
  return (
    <div className="flex flex-col h-full w-full">
      <Tabs defaultValue="crystals" className="flex-1 flex flex-col min-h-0">
        <TabsList className="self-start mb-4">
          <TabsTrigger value="crystals">Crystals</TabsTrigger>
          <TabsTrigger value="contradictions">Contradictions</TabsTrigger>
          <TabsTrigger value="graph">Knowledge Graph</TabsTrigger>
          <TabsTrigger value="manage">Management</TabsTrigger>
        </TabsList>

        <TabsContent value="crystals" className="flex-1 mt-0 min-h-0">
          <CrystalsTab />
        </TabsContent>
        <TabsContent value="contradictions" className="flex-1 mt-0 min-h-0">
          <ContradictionsTab />
        </TabsContent>
        <TabsContent value="graph" className="flex-1 mt-0 min-h-0">
          <GraphTab />
        </TabsContent>
        <TabsContent value="manage" className="flex-1 mt-0 min-h-0">
          <ManagementTab />
        </TabsContent>
      </Tabs>
    </div>
  );
}

function CrystalsTab() {
  const [crystals, setCrystals] = useState<any[]>([]);
  const [tag, setTag] = useState("");
  
  const fetchCrystals = async () => {
    try {
      const res = await prosperFetch(`/memory/crystals?page=1&page_size=50${tag ? `&tag=${tag}` : ''}`);
      setCrystals(res.crystals || res.items || (Array.isArray(res) ? res : []));
    } catch (e) {}
  };

  useEffect(() => { fetchCrystals(); }, [tag]);

  const handlePin = async (id: string) => {
    try {
        await prosperFetch(`/memory/crystals/${id}/pin`, { method: "POST" });
        toast.success("Crystal pinned");
        fetchCrystals();
    } catch(e) {}
  };

  return (
    <div className="flex flex-col h-full gap-4">
      <div className="flex items-center gap-4">
        <Input placeholder="Filter by tag..." value={tag} onChange={(e) => setTag(e.target.value)} className="w-64" />
        <Button variant="outline" onClick={fetchCrystals}>Refresh</Button>
      </div>
      <ScrollArea className="flex-1 border rounded-xl bg-card">
        <div className="p-4 grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {crystals.map(c => (
            <Card key={c.id} className="relative group">
              <Button 
                variant="ghost" size="icon" 
                className="absolute top-2 right-2 opacity-0 group-hover:opacity-100 h-6 w-6"
                onClick={() => handlePin(c.id)}
              >
                <Pin className="h-3 w-3" />
              </Button>
              <CardContent className="p-4 flex flex-col gap-3">
                <h4 className="font-semibold line-clamp-2 pr-6">{c.title || "Untitled Memory"}</h4>
                <div className="flex flex-wrap gap-1">
                  {(c.tags || []).slice(0,3).map((t: string) => (
                    <Badge variant="secondary" key={t} className="text-[10px]">{t}</Badge>
                  ))}
                </div>
                <div className="mt-auto pt-2 flex items-center justify-between">
                    <div className="flex-1 h-1.5 bg-muted rounded-full overflow-hidden mr-4">
                        <div className="h-full bg-primary" style={{width: `${(c.quality_score || 0) * 100}%`}}></div>
                    </div>
                    <Button variant="link" size="sm" className="h-6 text-xs px-2">View</Button>
                </div>
              </CardContent>
            </Card>
          ))}
          {crystals.length === 0 && (
              <div className="col-span-full py-12 text-center text-muted-foreground border border-dashed rounded-lg">No memory crystals found.</div>
          )}
        </div>
      </ScrollArea>
    </div>
  );
}

function ContradictionsTab() {
  const [pairs, setPairs] = useState<any[]>([]);

  const fetchPairs = async () => {
    try {
      const res = await prosperFetch("/memory/contradictions");
      setPairs(res.contradictions || res.pairs || (Array.isArray(res) ? res : []));
    } catch(e) {}
  };

  useEffect(() => { fetchPairs(); }, []);

  const handleResolve = async (id: string) => {
    try {
        await prosperFetch(`/memory/contradictions/${id}/resolve`, { method: "POST" });
        toast.success("Resolved");
        fetchPairs();
    } catch(e) {}
  };

  return (
    <div className="h-full border rounded-xl overflow-hidden bg-card flex flex-col">
       <div className="p-3 border-b bg-muted/50 flex justify-between items-center">
           <span className="font-medium text-sm">Unresolved Contradictions</span>
           <Button size="sm" variant="outline" onClick={fetchPairs}>Refresh</Button>
       </div>
       <ScrollArea className="flex-1 p-4">
          <div className="flex flex-col gap-4">
              {pairs.length === 0 && (
                  <div className="py-12 flex flex-col items-center justify-center text-muted-foreground opacity-50 border border-dashed rounded-lg">
                      <GitMerge className="h-8 w-8 mb-2" />
                      No contradictions found. Mind is coherent.
                  </div>
              )}
              {pairs.map((p, i) => (
                  <Card key={i}>
                      <CardContent className="p-4 flex gap-4 items-center">
                          <div className="flex-1 border p-3 rounded bg-muted/30">
                              <p className="text-sm">{p.statement_a}</p>
                          </div>
                          <div className="shrink-0 text-destructive font-bold">VS</div>
                          <div className="flex-1 border p-3 rounded bg-muted/30">
                              <p className="text-sm">{p.statement_b}</p>
                          </div>
                          <Button onClick={() => handleResolve(p.id)}>Resolve</Button>
                      </CardContent>
                  </Card>
              ))}
          </div>
       </ScrollArea>
    </div>
  );
}

function GraphTab() {
  const [entity, setEntity] = useState("");
  const [nodes, setNodes] = useState<any>(null);

  const fetchGraph = async () => {
      if(!entity) return;
      try {
          const res = await prosperFetch(`/memory/graph/subgraph?entity=${entity}`);
          setNodes(res);
      } catch(e) {}
  };

  return (
    <div className="flex flex-col h-full gap-4">
       <div className="flex gap-2 items-center">
           <Input placeholder="Enter entity name..." value={entity} onChange={(e) => setEntity(e.target.value)} className="max-w-sm"/>
           <Button onClick={fetchGraph}>Explore</Button>
       </div>
       <div className="flex-1 border rounded-xl bg-card flex items-center justify-center overflow-hidden relative">
           {nodes ? (
               <div className="absolute inset-0 p-4 overflow-auto">
                   <pre className="text-xs">{JSON.stringify(nodes, null, 2)}</pre>
               </div>
           ) : (
               <div className="flex flex-col items-center opacity-30">
                   <Network className="h-16 w-16 mb-4" />
                   <span>Enter an entity to visualize its knowledge graph</span>
               </div>
           )}
       </div>
    </div>
  );
}

function ManagementTab() {
  const [forgetId, setForgetId] = useState("");
  const [inspectQuery, setInspectQuery] = useState("");
  const [inspectResult, setInspectResult] = useState<any>(null);
  const [loadingForget, setLoadingForget] = useState(false);
  const [loadingFlush, setLoadingFlush] = useState(false);
  const [loadingInspect, setLoadingInspect] = useState(false);

  const handleForget = async () => {
    if (!forgetId.trim()) { toast.error("Crystal ID required"); return; }
    setLoadingForget(true);
    try {
      await prosperFetch("/memory/forget", {
        method: "POST",
        body: JSON.stringify({ crystal_id: forgetId }),
      });
      toast.success(`Crystal ${forgetId} removed from all stores`);
      setForgetId("");
    } catch {}
    setLoadingForget(false);
  };

  const handleFlush = async () => {
    setLoadingFlush(true);
    try {
      await prosperFetch("/memory/flush", { method: "POST" });
      toast.success("All memory stores flushed to disk");
    } catch {}
    setLoadingFlush(false);
  };

  const handleInspect = async () => {
    if (!inspectQuery.trim()) { toast.error("Query required"); return; }
    setLoadingInspect(true);
    try {
      const res = await prosperFetch("/memory/inspect", {
        method: "POST",
        body: JSON.stringify({ query: inspectQuery }),
      });
      setInspectResult(res);
    } catch {}
    setLoadingInspect(false);
  };

  return (
    <div className="flex flex-col h-full gap-6 overflow-y-auto">
      {/* Forget a Crystal */}
      <Card>
        <CardContent className="p-5 flex flex-col gap-4">
          <div className="flex items-center gap-2">
            <Trash2 className="h-4 w-4 text-destructive" />
            <h4 className="font-semibold text-sm">Forget Crystal</h4>
          </div>
          <p className="text-xs text-muted-foreground">
            Permanently removes a crystal from semantic store, graph store, and Redis index simultaneously.
          </p>
          <div className="flex gap-2">
            <Input
              value={forgetId}
              onChange={(e) => setForgetId(e.target.value)}
              placeholder="crystal-id or UUID"
              className="flex-1"
            />
            <Button
              variant="destructive"
              onClick={handleForget}
              disabled={loadingForget || !forgetId.trim()}
              className="gap-2 shrink-0"
            >
              <Trash2 className="h-4 w-4" />
              {loadingForget ? "Deleting…" : "Forget"}
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* Flush Stores */}
      <Card>
        <CardContent className="p-5 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <HardDrive className="h-4 w-4 text-primary" />
            <div>
              <h4 className="font-semibold text-sm">Flush Memory to Disk</h4>
              <p className="text-xs text-muted-foreground mt-0.5">
                Force-commits semantic (ChromaDB/FAISS) and graph (NetworkX) stores to disk immediately.
              </p>
            </div>
          </div>
          <Button
            variant="outline"
            onClick={handleFlush}
            disabled={loadingFlush}
            className="gap-2 shrink-0"
          >
            <HardDrive className="h-4 w-4" />
            {loadingFlush ? "Flushing…" : "Flush Now"}
          </Button>
        </CardContent>
      </Card>

      {/* Inspect Retrieval Pipeline */}
      <Card className="flex-1 flex flex-col">
        <CardContent className="p-5 flex flex-col gap-4 flex-1">
          <div className="flex items-center gap-2">
            <Search className="h-4 w-4 text-primary" />
            <h4 className="font-semibold text-sm">Inspect Retrieval Pipeline</h4>
          </div>
          <p className="text-xs text-muted-foreground">
            Runs the full 5-layer retrieval pipeline (Redis → semantic → graph → episodic → project) and shows exactly what would be retrieved and which layers matched — without calling the LLM.
          </p>
          <div className="flex gap-2">
            <Input
              value={inspectQuery}
              onChange={(e) => setInspectQuery(e.target.value)}
              placeholder="Enter a query to inspect..."
              className="flex-1"
            />
            <Button onClick={handleInspect} disabled={loadingInspect || !inspectQuery.trim()} className="gap-2 shrink-0">
              <Search className="h-4 w-4" />
              {loadingInspect ? "Inspecting…" : "Inspect"}
            </Button>
          </div>

          {inspectResult && (
            <div className="flex-1 border rounded-lg overflow-hidden">
              <div className="border-b p-2 bg-muted/50 text-xs font-medium">Retrieval Trace</div>
              <ScrollArea className="h-64 p-3">
                {inspectResult.layers && (
                  <div className="space-y-3 mb-4">
                    {Object.entries(inspectResult.layers).map(([layer, data]: [string, any]) => (
                      <div key={layer} className="flex items-start gap-3">
                        <Badge variant={data.matched ? "default" : "secondary"} className="text-[10px] shrink-0 mt-0.5">
                          {layer}
                        </Badge>
                        <div className="flex-1">
                          <p className="text-xs text-muted-foreground">
                            {data.matched ? `${data.count || 1} result(s)` : "No match"}
                          </p>
                          {data.summary && <p className="text-xs mt-0.5">{data.summary}</p>}
                        </div>
                      </div>
                    ))}
                  </div>
                )}
                <pre className="text-xs whitespace-pre-wrap">{JSON.stringify(inspectResult, null, 2)}</pre>
              </ScrollArea>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
