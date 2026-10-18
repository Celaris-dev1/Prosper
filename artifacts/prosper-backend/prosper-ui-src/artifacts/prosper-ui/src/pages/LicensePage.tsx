import { useState, useEffect } from "react";
import { prosperFetch } from "@/lib/prosper";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Key, RefreshCw, CheckCircle2, XCircle } from "lucide-react";
import { toast } from "sonner";
import { StatusDot } from "@/components/StatusDot";

export function LicensePage() {
  const [status, setStatus] = useState<any>(null);
  const [licenseKey, setLicenseKey] = useState("");
  const [activating, setActivating] = useState(false);
  const [launchCode, setLaunchCode] = useState("");
  const [launchEmail, setLaunchEmail] = useState("");
  const [claiming, setClaiming] = useState(false);
  const [deactivating, setDeactivating] = useState(false);

  const loadStatus = async () => {
    try { const d = await prosperFetch("/activation/status", { method: "GET" }); setStatus(d); } catch {}
  };
  useEffect(() => { loadStatus(); }, []);

  const activate = async () => {
    if (!licenseKey.trim()) { toast.error("Enter a license key"); return; }
    setActivating(true);
    try {
      await prosperFetch("/activation/activate", { method: "POST", body: JSON.stringify({ pin: licenseKey.trim().toUpperCase() }) });
      toast.success("License activated");
      setLicenseKey("");
      loadStatus();
    } catch {}
    setActivating(false);
  };

  const claimLaunch = async () => {
    if (!launchCode.trim() || !launchEmail.trim()) { toast.error("Enter the launch code and your email"); return; }
    setClaiming(true);
    try {
      const r = await prosperFetch("/activation/claim-launch", { method: "POST", body: JSON.stringify({ code: launchCode.trim(), email: launchEmail.trim() }) });
      toast.success(`Activated. Your PIN ${r?.pin ?? ""} was also emailed to you.`);
      setLaunchCode(""); setLaunchEmail("");
      loadStatus();
    } catch {}
    setClaiming(false);
  };

  const deactivate = async () => {
    if (!confirm("Deactivate this license?")) return;
    setDeactivating(true);
    try {
      await prosperFetch("/activation/deactivate", { method: "DELETE" });
      toast.success("License deactivated");
      loadStatus();
    } catch {}
    setDeactivating(false);
  };

  const isActive = status?.active || status?.status === "active";

  return (
    <div className="flex flex-col h-full gap-6 max-w-2xl">
      <div className="flex items-center gap-2">
        <Key className="h-5 w-5 text-primary" />
        <h2 className="font-semibold">License</h2>
        <span className="text-sm text-muted-foreground ml-1">— Activation and license management</span>
      </div>

      {status && (
        <Card>
          <CardContent className="p-6">
            <div className="flex items-center gap-3 mb-4">
              {isActive ? <CheckCircle2 className="h-6 w-6 text-green-500" /> : <XCircle className="h-6 w-6 text-destructive" />}
              <div>
                <div className="font-semibold">{isActive ? "License Active" : "No Active License"}</div>
                <div className="text-sm text-muted-foreground">{status.tier || status.plan || (isActive ? "Licensed" : "Unlicensed")}</div>
              </div>
              <Badge variant={isActive ? "default" : "destructive"} className="ml-auto">{status.status || (isActive ? "active" : "inactive")}</Badge>
            </div>
            <div className="grid grid-cols-2 gap-4 text-sm">
              {status.license_key && <div><span className="text-muted-foreground">Key: </span><code className="font-mono">{status.license_key.slice(0, 8)}…</code></div>}
              {status.seats && <div><span className="text-muted-foreground">Seats: </span>{status.seats}</div>}
              {status.expires_at && <div><span className="text-muted-foreground">Expires: </span>{new Date(status.expires_at).toLocaleDateString()}</div>}
              {status.instance_id && <div><span className="text-muted-foreground">Instance: </span><code className="font-mono text-xs">{status.instance_id.slice(0, 12)}…</code></div>}
              {status.email && <div><span className="text-muted-foreground">Email: </span>{status.email}</div>}
              {status.machine_fingerprint && <div><span className="text-muted-foreground">Machine: </span><code className="font-mono text-xs">{status.machine_fingerprint.slice(0, 12)}…</code></div>}
            </div>
            {isActive && (
              <div className="mt-4 pt-4 border-t">
                <Button variant="destructive" size="sm" onClick={deactivate} disabled={deactivating}>
                  {deactivating ? "Deactivating…" : "Deactivate License"}
                </Button>
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {!isActive && (
        <Card>
          <CardContent className="p-6 flex flex-col gap-4">
            <div className="font-medium">Activate License</div>
            <p className="text-sm text-muted-foreground">Enter your license key from the Prosper dashboard or your purchase receipt.</p>
            <div className="space-y-2">
              <Label>License Key</Label>
              <Input value={licenseKey} onChange={e => setLicenseKey(e.target.value)} placeholder="PROS-XXXX-XXXX-XXXX" className="font-mono" />
            </div>
            <Button onClick={activate} disabled={activating} className="gap-2">
              <Key className="h-4 w-4" />{activating ? "Activating…" : "Activate"}
            </Button>
          </CardContent>
        </Card>
      )}

      {!isActive && (
        <Card>
          <CardContent className="p-6 flex flex-col gap-4">
            <div className="font-medium">Launch offer: 2 months free</div>
            <p className="text-sm text-muted-foreground">The first 100 people get a free PIN. Enter the launch code from the Prosper website and your email. The PIN is emailed to you and used to activate this computer.</p>
            <div className="space-y-2">
              <Label>Launch code</Label>
              <Input value={launchCode} onChange={e => setLaunchCode(e.target.value.toUpperCase())} placeholder="XXXX-XXXX-XXXX" className="font-mono" />
            </div>
            <div className="space-y-2">
              <Label>Email</Label>
              <Input type="email" value={launchEmail} onChange={e => setLaunchEmail(e.target.value)} placeholder="you@example.com" />
            </div>
            <Button onClick={claimLaunch} disabled={claiming} className="gap-2">
              <Key className="h-4 w-4" />{claiming ? "Claiming…" : "Claim and activate"}
            </Button>
          </CardContent>
        </Card>
      )}

      <Button variant="ghost" size="sm" onClick={loadStatus} className="self-start gap-2 text-muted-foreground">
        <RefreshCw className="h-3.5 w-3.5" />Refresh Status
      </Button>
    </div>
  );
}
