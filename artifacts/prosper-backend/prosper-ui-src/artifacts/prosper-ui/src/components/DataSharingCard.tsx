import { useEffect, useState } from "react";
import { prosperFetch } from "@/lib/prosper";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { toast } from "sonner";
import { Download, HeartHandshake, Undo2 } from "lucide-react";

type Status = {
  agree: boolean; consent_text: string; decided_at?: number;
  builds?: { records: number; approx_tokens: number; error?: string };
  last_donation?: { at: number; records: number } | null;
};

export function DataSharingCard() {
  const [st, setSt] = useState<Status | null>(null);
  const [busy, setBusy] = useState("");

  const load = async () => { try { setSt(await prosperFetch("/api/data-sharing/status")); } catch {} };
  useEffect(() => { load(); }, []);

  const setConsent = async (agree: boolean) => {
    setBusy("consent");
    try { setSt(await prosperFetch("/api/data-sharing/consent", { method: "POST", body: JSON.stringify({ agree }) })); } catch {}
    setBusy("");
  };

  const download = async () => {
    setBusy("download");
    try {
      const res = await fetch(`${(localStorage.getItem("prosper_baseUrl") || "").replace(/\/$/, "")}/api/data-sharing/download`,
        { headers: { "X-Prosper-Secret": localStorage.getItem("prosper_secret") || "" } });
      if (!res.ok) { const e = await res.json().catch(() => ({})); throw new Error(e.detail || res.statusText); }
      const url = URL.createObjectURL(await res.blob());
      const a = document.createElement("a"); a.href = url; a.download = "prosper-my-builds.json"; a.click();
      URL.revokeObjectURL(url);
    } catch (e: any) { toast.error(String(e?.message || "Could not create the file.")); }
    setBusy("");
  };

  const donate = async () => {
    setBusy("donate");
    try { const r = await prosperFetch("/api/data-sharing/donate", { method: "POST" }); toast.success(`Thank you! ${r.donated} records shared.`); load(); } catch {}
    setBusy("");
  };

  const withdraw = async () => {
    if (!confirm("Turn sharing off and delete what you donated from our server?")) return;
    setBusy("withdraw");
    try { const r = await prosperFetch("/api/data-sharing/withdraw", { method: "POST" }); toast.success(r.deleted ? `Deleted ${r.deleted} donated records.` : "Sharing is off."); load(); } catch {}
    setBusy("");
  };

  const b = st?.builds;
  return (
    <Card>
      <CardHeader><CardTitle className="flex items-center gap-2 text-base"><HeartHandshake className="h-4 w-4 text-primary" />Share my builds (optional)</CardTitle></CardHeader>
      <CardContent className="flex flex-col gap-4">
        <p className="text-sm text-muted-foreground">{st?.consent_text}</p>
        <label className="flex items-start gap-2 text-sm cursor-pointer">
          <input type="checkbox" className="mt-1" checked={!!st?.agree} disabled={busy === "consent" || !st}
            onChange={e => setConsent(e.target.checked)} />
          <span>I agree to the above. I understand I can withdraw at any time.</span>
        </label>
        {b && !b.error && (
          <div className="text-xs text-muted-foreground">
            {b.records} records from your finished builds (about {Math.round(b.approx_tokens / 1000)}k tokens) are ready.
            {st?.last_donation ? ` Last donated ${new Date(st.last_donation.at * 1000).toLocaleDateString()} (${st.last_donation.records} records).` : ""}
          </div>
        )}
        <div className="flex flex-wrap gap-2">
          <Button variant="outline" size="sm" className="gap-2" disabled={!st?.agree || !!busy} onClick={download}>
            <Download className="h-4 w-4" />Download my data (.json)
          </Button>
          <Button size="sm" className="gap-2" disabled={!st?.agree || !!busy || !b?.records} onClick={donate}>
            <HeartHandshake className="h-4 w-4" />Donate my data
          </Button>
          <Button variant="ghost" size="sm" className="gap-2" disabled={!!busy || (!st?.agree && !st?.last_donation)} onClick={withdraw}>
            <Undo2 className="h-4 w-4" />Withdraw
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}
