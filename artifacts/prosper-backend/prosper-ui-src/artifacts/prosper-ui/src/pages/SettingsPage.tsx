import { useState, useEffect } from "react";
import { prosperFetch } from "@/lib/prosper";
import { useConnection } from "@/lib/useConnection";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ScrollArea } from "@/components/ui/scroll-area";
import { toast } from "sonner";
import { Save, LogOut } from "lucide-react";
import { MORE_TOOLS } from "@/lib/tools";
import { DataSharingCard } from "@/components/DataSharingCard";

export function SettingsPage({ onNavigate }: { onNavigate?: (tab: string) => void }) {
  const { baseUrl, secret, setConnection, clearConnection } = useConnection();
  
  const [formUrl, setFormUrl] = useState(baseUrl);
  const [formSecret, setFormSecret] = useState(secret);

  const [pexels, setPexels] = useState("");
  const [pixabay, setPixabay] = useState("");
  const [ghUser, setGhUser] = useState("");
  const [ghToken, setGhToken] = useState("");

  const [integrations, setIntegrations] = useState<any[]>([]);
  const [newIntName, setNewIntName] = useState("");
  const [newIntKey, setNewIntKey] = useState("");

  const fetchIntegrations = async () => {
      try {
          const res = await prosperFetch("/api-integrations/list");
          setIntegrations(Array.isArray(res) ? res : (res?.integrations || res?.results || []));
      } catch(e) {}
  };

  useEffect(() => { fetchIntegrations(); }, []);

  const handleSaveConnection = () => {
      setConnection(formUrl, formSecret);
      toast.success("Connection settings saved");
  };

  const handleTestConnection = async () => {
      try {
          await prosperFetch("/status");
          toast.success("Connection successful");
      } catch(e) {
          // fetch already throws toast
      }
  };

  const handleSaveVideo = async () => {
      try {
          await prosperFetch("/user/settings/video-keys", {
              method: "POST",
              body: JSON.stringify({ pexels_key: pexels, pixabay_key: pixabay })
          });
          toast.success("Video keys saved");
      } catch(e) {}
  };

  const handleSaveGithub = async () => {
      try {
          await prosperFetch("/user/settings/github", {
              method: "POST",
              body: JSON.stringify({ username: ghUser, token: ghToken })
          });
          toast.success("GitHub settings saved");
      } catch(e) {}
  };

  const handleAddIntegration = async () => {
      if(!newIntName || !newIntKey) return;
      try {
          await prosperFetch("/api-integrations/add", {
              method: "POST",
              body: JSON.stringify({ name: newIntName, key: newIntKey })
          });
          toast.success("Integration added");
          setNewIntName(""); setNewIntKey("");
          fetchIntegrations();
      } catch(e) {}
  };

  const handleDeleteIntegration = async (id: string) => {
      try {
          await prosperFetch(`/api-integrations/${id}`, { method: "DELETE" });
          toast.success("Integration deleted");
          fetchIntegrations();
      } catch(e) {}
  };

  return (
    <ScrollArea className="h-full w-full">
        <div className="max-w-4xl mx-auto space-y-6 pb-12">
            <DataSharingCard />
            {onNavigate && (
                <Card>
                    <CardHeader>
                        <CardTitle>More tools</CardTitle>
                        <p className="text-sm text-muted-foreground">Everything else Prosper can do. You never need these to build a game.</p>
                    </CardHeader>
                    <CardContent className="space-y-4">
                        {MORE_TOOLS.map((g) => (
                            <div key={g.group}>
                                <div className="mb-2 text-[11px] font-semibold uppercase tracking-widest text-muted-foreground">{g.group}</div>
                                <div className="flex flex-wrap gap-2">
                                    {g.items.map((i) => (
                                        <Button key={i.id} size="sm" variant="outline" onClick={() => onNavigate(i.id)}>{i.label}</Button>
                                    ))}
                                </div>
                            </div>
                        ))}
                    </CardContent>
                </Card>
            )}

            <Card>
                <CardHeader>
                    <CardTitle>Prosper Backend Connection</CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                    <div className="space-y-2">
                        <Label>Backend URL</Label>
                        <Input value={formUrl} onChange={e=>setFormUrl(e.target.value)} />
                    </div>
                    <div className="space-y-2">
                        <Label>Secret Key</Label>
                        <Input type="password" value={formSecret} onChange={e=>setFormSecret(e.target.value)} />
                    </div>
                    <div className="flex gap-2">
                        <Button onClick={handleSaveConnection}><Save className="w-4 h-4 mr-2"/> Save Connection</Button>
                        <Button variant="secondary" onClick={handleTestConnection}>Test Connection</Button>
                        <Button variant="destructive" className="ml-auto" onClick={clearConnection}><LogOut className="w-4 h-4 mr-2"/> Disconnect</Button>
                    </div>
                </CardContent>
            </Card>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <Card>
                    <CardHeader><CardTitle>Video Assets APIs</CardTitle></CardHeader>
                    <CardContent className="space-y-4">
                        <div className="space-y-2">
                            <Label>Pexels API Key</Label>
                            <Input type="password" value={pexels} onChange={e=>setPexels(e.target.value)} />
                        </div>
                        <div className="space-y-2">
                            <Label>Pixabay API Key</Label>
                            <Input type="password" value={pixabay} onChange={e=>setPixabay(e.target.value)} />
                        </div>
                        <Button onClick={handleSaveVideo}>Save Keys</Button>
                    </CardContent>
                </Card>

                <Card>
                    <CardHeader><CardTitle>GitHub Settings</CardTitle></CardHeader>
                    <CardContent className="space-y-4">
                        <div className="space-y-2">
                            <Label>Username</Label>
                            <Input value={ghUser} onChange={e=>setGhUser(e.target.value)} />
                        </div>
                        <div className="space-y-2">
                            <Label>Personal Access Token</Label>
                            <Input type="password" value={ghToken} onChange={e=>setGhToken(e.target.value)} />
                        </div>
                        <Button onClick={handleSaveGithub}>Save GitHub</Button>
                    </CardContent>
                </Card>
            </div>

            <Card>
                <CardHeader><CardTitle>Custom API Integrations</CardTitle></CardHeader>
                <CardContent className="space-y-6">
                    <div className="flex gap-4 items-end">
                        <div className="flex-1 space-y-2">
                            <Label>Service Name</Label>
                            <Input placeholder="e.g. OpenAI" value={newIntName} onChange={e=>setNewIntName(e.target.value)}/>
                        </div>
                        <div className="flex-1 space-y-2">
                            <Label>API Key</Label>
                            <Input type="password" value={newIntKey} onChange={e=>setNewIntKey(e.target.value)}/>
                        </div>
                        <Button onClick={handleAddIntegration} disabled={!newIntName || !newIntKey}>Add</Button>
                    </div>

                    <div className="border rounded-lg overflow-hidden">
                        <table className="w-full text-sm text-left">
                            <thead className="bg-muted">
                                <tr>
                                    <th className="px-4 py-2 font-medium">Service</th>
                                    <th className="px-4 py-2 font-medium">Key Status</th>
                                    <th className="px-4 py-2 font-medium w-24">Action</th>
                                </tr>
                            </thead>
                            <tbody className="divide-y">
                                {integrations.map(int => (
                                    <tr key={int.id}>
                                        <td className="px-4 py-3 font-medium">{int.name}</td>
                                        <td className="px-4 py-3 text-muted-foreground">Configured (Hidden)</td>
                                        <td className="px-4 py-3"><Button variant="destructive" size="sm" onClick={()=>handleDeleteIntegration(int.id)}>Delete</Button></td>
                                    </tr>
                                ))}
                                {integrations.length === 0 && (
                                    <tr><td colSpan={3} className="px-4 py-8 text-center text-muted-foreground">No custom integrations</td></tr>
                                )}
                            </tbody>
                        </table>
                    </div>
                </CardContent>
            </Card>

        </div>
    </ScrollArea>
  );
}
