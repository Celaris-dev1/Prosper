import { useState, useEffect } from "react";
import { prosperFetch } from "@/lib/prosper";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Card, CardContent } from "@/components/ui/card";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Badge } from "@/components/ui/badge";
import { ShieldCheck, ShieldOff, RefreshCw, RotateCcw, Server, AlertTriangle } from "lucide-react";
import { toast } from "sonner";

function FirewallTab() {
  const [ip, setIp] = useState("");
  const [loading, setLoading] = useState("");
  const [banned, setBanned] = useState<string[]>([]);

  const loadBanned = async () => {
    try {
      const res = await prosperFetch("/secure", {
        method: "POST",
        body: JSON.stringify({ action: "fail2ban_list" }),
      });
      setBanned(res.banned_ips || res.banned || []);
    } catch {}
  };

  useEffect(() => { loadBanned(); }, []);

  const blockIp = async () => {
    if (!ip.trim()) { toast.error("IP address required"); return; }
    setLoading("block");
    try {
      await prosperFetch("/secure", {
        method: "POST",
        body: JSON.stringify({ action: "firewall_block", ip }),
      });
      toast.success(`Blocked ${ip}`);
      setIp("");
      loadBanned();
    } catch {}
    setLoading("");
  };

  const unblockIp = async (target: string) => {
    setLoading("unblock_" + target);
    try {
      await prosperFetch("/secure", {
        method: "POST",
        body: JSON.stringify({ action: "firewall_unblock", ip: target }),
      });
      toast.success(`Unblocked ${target}`);
      loadBanned();
    } catch {}
    setLoading("");
  };

  return (
    <div className="flex gap-6 h-full">
      <div className="w-72 flex-shrink-0 flex flex-col gap-5">
        <div className="p-3 rounded-lg bg-destructive/10 border border-destructive/20 text-xs text-destructive flex gap-2">
          <AlertTriangle className="h-3.5 w-3.5 shrink-0 mt-0.5" />
          <span>Firewall actions run <strong>ufw</strong> on the host OS. Blocking your own IP will lock you out.</span>
        </div>

        <div className="space-y-3">
          <Label>IP to Block / Unblock</Label>
          <Input
            value={ip}
            onChange={(e) => setIp(e.target.value)}
            placeholder="192.168.1.100"
          />
          <div className="flex gap-2">
            <Button
              onClick={blockIp}
              disabled={!!loading || !ip.trim()}
              variant="destructive"
              className="flex-1 gap-1.5"
            >
              <ShieldOff className="h-4 w-4" /> Block
            </Button>
            <Button
              onClick={() => unblockIp(ip)}
              disabled={!!loading || !ip.trim()}
              variant="outline"
              className="flex-1 gap-1.5"
            >
              <ShieldCheck className="h-4 w-4" /> Unblock
            </Button>
          </div>
        </div>
      </div>

      <div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card">
        <div className="border-b p-3 bg-muted/50 font-medium text-sm flex items-center justify-between">
          <span>Fail2Ban Banned IPs ({banned.length})</span>
          <Button size="sm" variant="ghost" onClick={loadBanned} className="h-7 gap-1.5">
            <RefreshCw className="h-3 w-3" /> Refresh
          </Button>
        </div>
        <ScrollArea className="flex-1 p-4">
          {banned.length === 0 ? (
            <div className="text-center py-12 text-muted-foreground text-sm border border-dashed rounded-lg">
              No banned IPs.
            </div>
          ) : (
            <div className="flex flex-col gap-2">
              {banned.map((b, i) => (
                <div key={i} className="flex items-center justify-between p-3 bg-muted/30 rounded-lg">
                  <span className="font-mono text-sm">{b}</span>
                  <Button
                    size="sm"
                    variant="ghost"
                    onClick={() => unblockIp(b)}
                    disabled={loading === "unblock_" + b}
                    className="h-7 gap-1.5 text-xs"
                  >
                    <ShieldCheck className="h-3 w-3" /> Unblock
                  </Button>
                </div>
              ))}
            </div>
          )}
        </ScrollArea>
      </div>
    </div>
  );
}

function SecretsTab() {
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<any>(null);

  const rotateSecret = async () => {
    setLoading(true);
    try {
      const r = await prosperFetch("/secure", {
        method: "POST",
        body: JSON.stringify({ action: "rotate_secret" }),
      });
      setResult(r);
      toast.success("Secret rotated — update your client configuration");
    } catch {}
    setLoading(false);
  };

  return (
    <div className="flex flex-col gap-6 max-w-lg">
      <div className="p-4 rounded-lg bg-amber-500/10 border border-amber-500/20 text-sm space-y-2">
        <p className="font-semibold text-amber-400 flex items-center gap-2">
          <AlertTriangle className="h-4 w-4" /> Warning
        </p>
        <p className="text-muted-foreground text-xs">
          Rotating the secret generates a new <code className="bg-muted px-1 rounded">PROSPER_SECRET_KEY</code> and hot-reloads it into the running process. Any existing client sessions using the old key will be immediately invalidated.
        </p>
      </div>

      <Card>
        <CardContent className="p-4 flex items-center justify-between gap-4">
          <div>
            <p className="font-medium text-sm">PROSPER_SECRET_KEY</p>
            <p className="text-xs text-muted-foreground">Master API authentication key</p>
          </div>
          <Button
            variant="destructive"
            onClick={rotateSecret}
            disabled={loading}
            className="gap-2 shrink-0"
          >
            <RotateCcw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
            {loading ? "Rotating…" : "Rotate Secret"}
          </Button>
        </CardContent>
      </Card>

      {result && (
        <div className="border rounded-xl p-4 bg-card">
          <p className="text-sm font-medium mb-2">Rotation Result</p>
          <pre className="text-xs text-muted-foreground whitespace-pre-wrap">{JSON.stringify(result, null, 2)}</pre>
        </div>
      )}
    </div>
  );
}

function SystemInfoTab() {
  const [info, setInfo] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const r = await prosperFetch("/secure", {
        method: "POST",
        body: JSON.stringify({ action: "system_info" }),
      });
      setInfo(r);
    } catch {}
    setLoading(false);
  };

  useEffect(() => { load(); }, []);

  const fmt = (v: any) => (typeof v === "number" ? v.toFixed(1) : String(v ?? "—"));

  return (
    <div className="flex flex-col gap-4">
      <Button variant="outline" size="sm" onClick={load} disabled={loading} className="self-start gap-1.5">
        <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} /> Refresh
      </Button>

      {!info ? (
        <div className="text-center py-12 text-muted-foreground text-sm border border-dashed rounded-lg">
          Loading system info…
        </div>
      ) : (
        <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
          {[
            { label: "CPU Usage", value: `${fmt(info.cpu_percent)}%`, icon: Server },
            { label: "RAM Used", value: `${fmt(info.ram_used_gb)} GB`, icon: Server },
            { label: "RAM Total", value: `${fmt(info.ram_total_gb)} GB`, icon: Server },
            { label: "Disk Used", value: `${fmt(info.disk_used_gb)} GB`, icon: Server },
            { label: "Disk Total", value: `${fmt(info.disk_total_gb)} GB`, icon: Server },
            { label: "Load Avg", value: fmt(info.load_avg_1m), icon: Server },
            { label: "Uptime", value: info.uptime || "—", icon: Server },
            { label: "Python", value: info.python_version || "—", icon: Server },
            { label: "Hostname", value: info.hostname || "—", icon: Server },
          ].map((item) => (
            <Card key={item.label}>
              <CardContent className="p-4">
                <p className="text-xs text-muted-foreground mb-1">{item.label}</p>
                <p className="text-lg font-bold">{item.value}</p>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      {info && (
        <div className="border rounded-xl overflow-hidden">
          <div className="border-b p-3 bg-muted/50 font-medium text-sm">Raw</div>
          <ScrollArea className="h-48 p-4">
            <pre className="text-xs">{JSON.stringify(info, null, 2)}</pre>
          </ScrollArea>
        </div>
      )}
    </div>
  );
}

export function SecurePage() {
  return (
    <div className="flex flex-col h-full gap-4">
      <div className="flex items-center gap-2">
        <ShieldCheck className="h-5 w-5 text-primary" />
        <h2 className="font-semibold">Security</h2>
        <span className="text-sm text-muted-foreground ml-1">— Firewall, fail2ban, secret rotation, system info</span>
        <Badge variant="outline" className="text-[10px] ml-2">Admin</Badge>
      </div>
      <Tabs defaultValue="firewall" className="flex-1 flex flex-col min-h-0">
        <TabsList className="self-start">
          <TabsTrigger value="firewall">Firewall</TabsTrigger>
          <TabsTrigger value="secrets">Secret Rotation</TabsTrigger>
          <TabsTrigger value="sysinfo">System Info</TabsTrigger>
        </TabsList>
        <TabsContent value="firewall" className="flex-1 mt-0 min-h-0"><FirewallTab /></TabsContent>
        <TabsContent value="secrets" className="flex-1 mt-0 min-h-0"><SecretsTab /></TabsContent>
        <TabsContent value="sysinfo" className="flex-1 mt-0 min-h-0"><SystemInfoTab /></TabsContent>
      </Tabs>
    </div>
  );
}
