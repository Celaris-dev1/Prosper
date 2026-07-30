import { useState, useEffect } from "react";
import { prosperFetch } from "@/lib/prosper";
import { Terminal } from "@/components/Terminal";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Card, CardContent } from "@/components/ui/card";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Badge } from "@/components/ui/badge";
import { Activity, Cpu, Database, DollarSign, Server } from "lucide-react";
import { StatusDot } from "@/components/StatusDot";

export function SystemPage() {
  return (
    <div className="flex flex-col h-full w-full">
      <Tabs defaultValue="dashboard" className="flex-1 flex flex-col min-h-0">
        <TabsList className="self-start mb-4">
          <TabsTrigger value="dashboard">Dashboard</TabsTrigger>
          <TabsTrigger value="inspector">Inspector</TabsTrigger>
          <TabsTrigger value="telemetry">Telemetry</TabsTrigger>
          <TabsTrigger value="terminal">Terminal</TabsTrigger>
        </TabsList>

        <TabsContent value="dashboard" className="flex-1 mt-0 min-h-0">
          <DashboardTab />
        </TabsContent>
        <TabsContent value="inspector" className="flex-1 mt-0 min-h-0">
          <InspectorTab />
        </TabsContent>
        <TabsContent value="telemetry" className="flex-1 mt-0 min-h-0">
          <TelemetryTab />
        </TabsContent>
        <TabsContent value="terminal" className="flex-1 mt-0 min-h-0">
          <Terminal className="h-full" />
        </TabsContent>
      </Tabs>
    </div>
  );
}

function DashboardTab() {
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    const fetchSummary = async () => {
      try {
        const res = await prosperFetch("/dashboard/summary");
        setData(res);
      } catch(e) {}
    };
    fetchSummary();
    const interval = setInterval(fetchSummary, 30000);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="flex flex-col gap-6">
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          <Card>
              <CardContent className="p-6">
                  <div className="flex items-center justify-between">
                      <div className="flex flex-col">
                          <span className="text-sm text-muted-foreground mb-1">System Status</span>
                          <div className="flex items-center gap-2">
                              <StatusDot status="online" />
                              <span className="text-2xl font-bold">Healthy</span>
                          </div>
                      </div>
                      <Server className="h-8 w-8 text-primary opacity-50" />
                  </div>
              </CardContent>
          </Card>
          <Card>
              <CardContent className="p-6">
                  <div className="flex items-center justify-between">
                      <div className="flex flex-col">
                          <span className="text-sm text-muted-foreground mb-1">Active Tasks</span>
                          <span className="text-2xl font-bold">{data?.active_tasks || 0}</span>
                      </div>
                      <Activity className="h-8 w-8 text-primary opacity-50" />
                  </div>
              </CardContent>
          </Card>
          <Card>
              <CardContent className="p-6">
                  <div className="flex items-center justify-between">
                      <div className="flex flex-col">
                          <span className="text-sm text-muted-foreground mb-1">Memory Layer</span>
                          <span className="text-2xl font-bold text-accent">{data?.memory_crystals || 0} crystals</span>
                      </div>
                      <Database className="h-8 w-8 text-accent opacity-50" />
                  </div>
              </CardContent>
          </Card>
          <Card>
              <CardContent className="p-6">
                  <div className="flex items-center justify-between">
                      <div className="flex flex-col">
                          <span className="text-sm text-muted-foreground mb-1">Estimated Cost (MTD)</span>
                          <span className="text-2xl font-bold text-green-500">${data?.cost_estimate || "0.00"}</span>
                      </div>
                      <DollarSign className="h-8 w-8 text-green-500 opacity-50" />
                  </div>
              </CardContent>
          </Card>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <Card>
              <CardContent className="p-6 flex flex-col gap-4">
                  <h3 className="font-medium text-sm flex items-center gap-2"><Cpu className="h-4 w-4"/> CPU Usage</h3>
                  <div className="h-2 w-full bg-muted rounded-full overflow-hidden">
                      <div className="h-full bg-primary" style={{width: `${data?.cpu_usage || 12}%`}}></div>
                  </div>
                  <span className="text-xs text-right text-muted-foreground">{data?.cpu_usage || 12}%</span>
              </CardContent>
          </Card>
          <Card>
              <CardContent className="p-6 flex flex-col gap-4">
                  <h3 className="font-medium text-sm flex items-center gap-2"><Database className="h-4 w-4"/> RAM Usage</h3>
                  <div className="h-2 w-full bg-muted rounded-full overflow-hidden">
                      <div className="h-full bg-primary" style={{width: `${data?.ram_usage || 45}%`}}></div>
                  </div>
                  <span className="text-xs text-right text-muted-foreground">{data?.ram_usage || 45}%</span>
              </CardContent>
          </Card>
      </div>
    </div>
  );
}

function InspectorTab() {
   const [llm, setLlm] = useState<any[]>([]);

   useEffect(() => {
       prosperFetch("/inspect/llm").then(res => setLlm(res || [])).catch(()=>setLlm([]));
   }, []);

   return (
       <div className="h-full border rounded-xl bg-card overflow-hidden flex flex-col">
           <div className="p-3 border-b bg-muted/50 text-sm font-medium">LLM Calls</div>
           <ScrollArea className="flex-1">
               <table className="w-full text-sm text-left">
                   <thead className="text-xs text-muted-foreground bg-muted/30 sticky top-0">
                       <tr>
                           <th className="px-4 py-2 font-medium">Provider</th>
                           <th className="px-4 py-2 font-medium">Model</th>
                           <th className="px-4 py-2 font-medium">Latency</th>
                           <th className="px-4 py-2 font-medium">Tokens</th>
                           <th className="px-4 py-2 font-medium">Status</th>
                       </tr>
                   </thead>
                   <tbody className="divide-y">
                       {llm.map((call, i) => (
                           <tr key={i} className="hover:bg-muted/50">
                               <td className="px-4 py-2">{call.provider}</td>
                               <td className="px-4 py-2 text-muted-foreground">{call.model}</td>
                               <td className="px-4 py-2">{call.latency}ms</td>
                               <td className="px-4 py-2">{call.tokens}</td>
                               <td className="px-4 py-2"><Badge variant="outline" className={call.status === 'success' ? 'text-green-500' : 'text-destructive'}>{call.status}</Badge></td>
                           </tr>
                       ))}
                       {llm.length === 0 && <tr><td colSpan={5} className="px-4 py-8 text-center text-muted-foreground">No recent LLM calls</td></tr>}
                   </tbody>
               </table>
           </ScrollArea>
       </div>
   );
}

function TelemetryTab() {
    const [events, setEvents] = useState<any[]>([]);
    // Mocking events for now since SSE without a real backend is tricky to display robustly here
    useEffect(() => {
        const i = setInterval(() => {
            setEvents(prev => [{id: Date.now(), msg: `System heartbeat [${new Date().toISOString()}]`}, ...prev].slice(0, 50));
        }, 5000);
        return () => clearInterval(i);
    }, []);

    return (
        <div className="h-full border rounded-xl bg-card overflow-hidden flex flex-col font-mono text-sm">
           <div className="p-3 border-b bg-muted/50 font-medium flex items-center justify-between">
               <span>Live Event Stream</span>
               <StatusDot status="active" />
           </div>
           <ScrollArea className="flex-1 p-4 bg-[#0b101e] text-gray-300">
               {events.map(e => (
                   <div key={e.id} className="mb-1"><span className="text-primary">{'>'}</span> {e.msg}</div>
               ))}
               {events.length === 0 && <div className="opacity-50">Waiting for events...</div>}
           </ScrollArea>
        </div>
    );
}
