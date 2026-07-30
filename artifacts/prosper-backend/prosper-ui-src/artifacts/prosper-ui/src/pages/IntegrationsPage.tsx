import { useState, useEffect } from "react";
import { prosperFetch } from "@/lib/prosper";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Badge } from "@/components/ui/badge";
import { StatusDot } from "@/components/StatusDot";
import { Mail, Calendar, HardDrive, Github, Triangle, Zap, RefreshCw } from "lucide-react";
import { toast } from "sonner";

const INTEGRATIONS = [
  { id: "gmail",    name: "Gmail",           icon: Mail,       desc: "Read inbox, send emails autonomously" },
  { id: "calendar", name: "Google Calendar", icon: Calendar,   desc: "Manage schedule and events" },
  { id: "drive",    name: "Google Drive",    icon: HardDrive,  desc: "Read and write documents" },
  { id: "github",   name: "GitHub",          icon: Github,     desc: "Manage repos, push code, review PRs" },
  { id: "vercel",   name: "Vercel",          icon: Triangle,   desc: "Deploy applications autonomously" },
  { id: "zapier",   name: "Zapier",          icon: Zap,        desc: "Trigger external webhooks" },
];

function StatusTab() {
  const [status, setStatus] = useState<Record<string, any>>({});
  const [loading, setLoading] = useState(true);

  const fetchStatus = async () => {
    setLoading(true);
    try {
      const res = await prosperFetch("/connect/status");
      setStatus(res.integrations || res || {});
    } catch(e) {} finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchStatus(); }, []);

  return (
    <div className="flex flex-col h-full gap-4">
      <Button variant="outline" size="sm" onClick={fetchStatus} disabled={loading} className="self-start gap-1.5">
        <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} /> Refresh Status
      </Button>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {INTEGRATIONS.map(int => {
          const Icon = int.icon;
          const info = status[int.id] || {};
          const isConnected = info.configured ?? false;
          return (
            <Card key={int.id}>
              <CardHeader className="pb-3">
                <div className="flex justify-between items-start">
                  <div className="p-2 bg-primary/10 rounded-lg">
                    <Icon className="w-5 h-5 text-primary" />
                  </div>
                  <div className="flex items-center gap-1.5 text-xs font-medium bg-muted px-2 py-1 rounded-full">
                    <StatusDot status={isConnected ? "online" : "offline"} />
                    {isConnected ? "Configured" : "Not set"}
                  </div>
                </div>
                <CardTitle className="text-base mt-3">{int.name}</CardTitle>
                <CardDescription className="text-xs">{int.desc}</CardDescription>
              </CardHeader>
              <CardContent className="pt-0">
                {info.key_prefix && (
                  <p className="text-xs text-muted-foreground font-mono">Key: {info.key_prefix}</p>
                )}
                {info.services && (
                  <div className="flex gap-1 flex-wrap">
                    {info.services.map((s: string) => (
                      <Badge key={s} variant="secondary" className="text-[10px]">{s}</Badge>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          );
        })}
      </div>
    </div>
  );
}

function GmailTab() {
  const [action, setAction] = useState("read");
  const [query, setQuery] = useState("is:unread");
  const [maxResults, setMaxResults] = useState("10");
  const [to, setTo] = useState(""); const [subject, setSubject] = useState(""); const [body, setBody] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<any>(null);

  const handle = async () => {
    setLoading(true);
    try {
      const r = await prosperFetch("/connect/gmail", {
        method: "POST",
        body: JSON.stringify({ action, query, max_results: parseInt(maxResults) || 10, to: to || undefined, subject: subject || undefined, body: body || undefined }),
      });
      setResult(r); toast.success(`Gmail: ${action} done`);
    } catch {} setLoading(false);
  };

  return (
    <div className="flex gap-6 h-full">
      <div className="w-72 flex-shrink-0 flex flex-col gap-4 overflow-y-auto pr-2 pb-4">
        <div className="space-y-2"><Label>Action</Label>
          <Select value={action} onValueChange={setAction}>
            <SelectTrigger><SelectValue /></SelectTrigger>
            <SelectContent>
              <SelectItem value="read">Read inbox</SelectItem>
              <SelectItem value="search">Search</SelectItem>
              <SelectItem value="send">Send email</SelectItem>
            </SelectContent>
          </Select>
        </div>
        {(action === "read" || action === "search") && (
          <>
            <div className="space-y-2"><Label>Query</Label><Input value={query} onChange={e => setQuery(e.target.value)} placeholder="is:unread from:boss" /></div>
            <div className="space-y-2"><Label>Max Results</Label><Input type="number" value={maxResults} onChange={e => setMaxResults(e.target.value)} /></div>
          </>
        )}
        {action === "send" && (
          <>
            <div className="space-y-2"><Label>To</Label><Input value={to} onChange={e => setTo(e.target.value)} placeholder="recipient@email.com" /></div>
            <div className="space-y-2"><Label>Subject</Label><Input value={subject} onChange={e => setSubject(e.target.value)} /></div>
            <div className="space-y-2"><Label>Body</Label><Textarea value={body} onChange={e => setBody(e.target.value)} className="min-h-[100px] resize-none" /></div>
          </>
        )}
        <Button onClick={handle} disabled={loading}>{loading ? "Running…" : `Run: ${action}`}</Button>
      </div>
      <ResultPanel result={result} title="Gmail Result" />
    </div>
  );
}

function CalendarTab() {
  const [action, setAction] = useState("list");
  const [summary, setSummary] = useState(""); const [start, setStart] = useState(""); const [end, setEnd] = useState("");
  const [eventId, setEventId] = useState(""); const [maxResults, setMaxResults] = useState("10");
  const [loading, setLoading] = useState(false); const [result, setResult] = useState<any>(null);

  const handle = async () => {
    setLoading(true);
    try {
      const r = await prosperFetch("/connect/calendar", {
        method: "POST",
        body: JSON.stringify({ action, summary: summary || undefined, start: start || undefined, end: end || undefined, event_id: eventId || undefined, max_results: parseInt(maxResults) || 10 }),
      });
      setResult(r); toast.success(`Calendar: ${action} done`);
    } catch {} setLoading(false);
  };

  return (
    <div className="flex gap-6 h-full">
      <div className="w-72 flex-shrink-0 flex flex-col gap-4 overflow-y-auto pr-2 pb-4">
        <div className="space-y-2"><Label>Action</Label>
          <Select value={action} onValueChange={setAction}>
            <SelectTrigger><SelectValue /></SelectTrigger>
            <SelectContent>
              <SelectItem value="list">List events</SelectItem>
              <SelectItem value="create">Create event</SelectItem>
              <SelectItem value="delete">Delete event</SelectItem>
            </SelectContent>
          </Select>
        </div>
        {action === "list" && <div className="space-y-2"><Label>Max Results</Label><Input type="number" value={maxResults} onChange={e => setMaxResults(e.target.value)} /></div>}
        {action === "create" && (
          <>
            <div className="space-y-2"><Label>Summary (title)</Label><Input value={summary} onChange={e => setSummary(e.target.value)} /></div>
            <div className="space-y-2"><Label>Start (ISO 8601)</Label><Input value={start} onChange={e => setStart(e.target.value)} placeholder="2025-01-15T09:00:00Z" /></div>
            <div className="space-y-2"><Label>End (ISO 8601)</Label><Input value={end} onChange={e => setEnd(e.target.value)} placeholder="2025-01-15T10:00:00Z" /></div>
          </>
        )}
        {action === "delete" && <div className="space-y-2"><Label>Event ID</Label><Input value={eventId} onChange={e => setEventId(e.target.value)} /></div>}
        <Button onClick={handle} disabled={loading}>{loading ? "Running…" : `Run: ${action}`}</Button>
      </div>
      <ResultPanel result={result} title="Calendar Result" />
    </div>
  );
}

function DriveTab() {
  const [action, setAction] = useState("list");
  const [query, setQuery] = useState(""); const [fileId, setFileId] = useState("");
  const [email, setEmail] = useState(""); const [role, setRole] = useState("reader");
  const [loading, setLoading] = useState(false); const [result, setResult] = useState<any>(null);

  const handle = async () => {
    setLoading(true);
    try {
      const r = await prosperFetch("/connect/drive", {
        method: "POST",
        body: JSON.stringify({ action, query: query || undefined, file_id: fileId || undefined, email: email || undefined, role }),
      });
      setResult(r); toast.success(`Drive: ${action} done`);
    } catch {} setLoading(false);
  };

  return (
    <div className="flex gap-6 h-full">
      <div className="w-72 flex-shrink-0 flex flex-col gap-4 overflow-y-auto pr-2 pb-4">
        <div className="space-y-2"><Label>Action</Label>
          <Select value={action} onValueChange={setAction}>
            <SelectTrigger><SelectValue /></SelectTrigger>
            <SelectContent>
              <SelectItem value="list">List files</SelectItem>
              <SelectItem value="info">File info</SelectItem>
              <SelectItem value="share">Share file</SelectItem>
              <SelectItem value="download">Download file</SelectItem>
            </SelectContent>
          </Select>
        </div>
        {action === "list" && <div className="space-y-2"><Label>Query (optional)</Label><Input value={query} onChange={e => setQuery(e.target.value)} placeholder="name contains 'report'" /></div>}
        {(action === "info" || action === "share" || action === "download") && <div className="space-y-2"><Label>File ID</Label><Input value={fileId} onChange={e => setFileId(e.target.value)} /></div>}
        {action === "share" && (
          <>
            <div className="space-y-2"><Label>Share with (email)</Label><Input value={email} onChange={e => setEmail(e.target.value)} /></div>
            <div className="space-y-2"><Label>Role</Label>
              <Select value={role} onValueChange={setRole}>
                <SelectTrigger><SelectValue /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="reader">Reader</SelectItem>
                  <SelectItem value="commenter">Commenter</SelectItem>
                  <SelectItem value="writer">Writer</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </>
        )}
        <Button onClick={handle} disabled={loading}>{loading ? "Running…" : `Run: ${action}`}</Button>
      </div>
      <ResultPanel result={result} title="Drive Result" />
    </div>
  );
}

function GitHubTab() {
  const [action, setAction] = useState("list_repos");
  const [repo, setRepo] = useState(""); const [filename, setFilename] = useState("");
  const [content, setContent] = useState(""); const [message, setMessage] = useState("Prosper commit");
  const [branch, setBranch] = useState("main"); const [title, setTitle] = useState("");
  const [body, setBody] = useState(""); const [name, setName] = useState("");
  const [loading, setLoading] = useState(false); const [result, setResult] = useState<any>(null);

  const handle = async () => {
    setLoading(true);
    try {
      const r = await prosperFetch("/connect/github", {
        method: "POST",
        body: JSON.stringify({ action, repo: repo || undefined, filename: filename || undefined, content: content || undefined, message, branch, title: title || undefined, body: body || undefined, name: name || undefined }),
      });
      setResult(r); toast.success(`GitHub: ${action} done`);
    } catch {} setLoading(false);
  };

  return (
    <div className="flex gap-6 h-full">
      <div className="w-72 flex-shrink-0 flex flex-col gap-4 overflow-y-auto pr-2 pb-4">
        <div className="space-y-2"><Label>Action</Label>
          <Select value={action} onValueChange={setAction}>
            <SelectTrigger><SelectValue /></SelectTrigger>
            <SelectContent>
              <SelectItem value="list_repos">List repos</SelectItem>
              <SelectItem value="create_repo">Create repo</SelectItem>
              <SelectItem value="push_file">Push file</SelectItem>
              <SelectItem value="list_issues">List issues</SelectItem>
              <SelectItem value="create_issue">Create issue</SelectItem>
            </SelectContent>
          </Select>
        </div>
        {action === "create_repo" && <div className="space-y-2"><Label>Repo Name</Label><Input value={name} onChange={e => setName(e.target.value)} placeholder="my-new-repo" /></div>}
        {(action === "push_file" || action === "list_issues" || action === "create_issue") && <div className="space-y-2"><Label>Repo (owner/repo)</Label><Input value={repo} onChange={e => setRepo(e.target.value)} placeholder="username/repo-name" /></div>}
        {action === "push_file" && (
          <>
            <div className="space-y-2"><Label>File Path</Label><Input value={filename} onChange={e => setFilename(e.target.value)} placeholder="src/main.py" /></div>
            <div className="space-y-2"><Label>Content</Label><Textarea value={content} onChange={e => setContent(e.target.value)} className="min-h-[80px] resize-none font-mono text-xs" /></div>
            <div className="space-y-2"><Label>Commit Message</Label><Input value={message} onChange={e => setMessage(e.target.value)} /></div>
            <div className="space-y-2"><Label>Branch</Label><Input value={branch} onChange={e => setBranch(e.target.value)} /></div>
          </>
        )}
        {action === "create_issue" && (
          <>
            <div className="space-y-2"><Label>Title</Label><Input value={title} onChange={e => setTitle(e.target.value)} /></div>
            <div className="space-y-2"><Label>Body</Label><Textarea value={body} onChange={e => setBody(e.target.value)} className="min-h-[80px] resize-none" /></div>
          </>
        )}
        <Button onClick={handle} disabled={loading}>{loading ? "Running…" : `Run: ${action}`}</Button>
      </div>
      <ResultPanel result={result} title="GitHub Result" />
    </div>
  );
}

function VercelTab() {
  const [action, setAction] = useState("list_projects");
  const [projectId, setProjectId] = useState(""); const [deploymentId, setDeploymentId] = useState("");
  const [githubRepo, setGithubRepo] = useState(""); const [branch, setBranch] = useState("main");
  const [projectName, setProjectName] = useState("");
  const [loading, setLoading] = useState(false); const [result, setResult] = useState<any>(null);

  const handle = async () => {
    setLoading(true);
    try {
      const r = await prosperFetch("/connect/vercel", {
        method: "POST",
        body: JSON.stringify({ action, project_id: projectId || undefined, deployment_id: deploymentId || undefined, github_repo: githubRepo || undefined, branch, project_name: projectName || undefined }),
      });
      setResult(r); toast.success(`Vercel: ${action} done`);
    } catch {} setLoading(false);
  };

  return (
    <div className="flex gap-6 h-full">
      <div className="w-72 flex-shrink-0 flex flex-col gap-4 overflow-y-auto pr-2 pb-4">
        <div className="space-y-2"><Label>Action</Label>
          <Select value={action} onValueChange={setAction}>
            <SelectTrigger><SelectValue /></SelectTrigger>
            <SelectContent>
              <SelectItem value="list_projects">List projects</SelectItem>
              <SelectItem value="list_deployments">List deployments</SelectItem>
              <SelectItem value="get_deployment">Get deployment</SelectItem>
              <SelectItem value="deploy">Deploy from GitHub</SelectItem>
            </SelectContent>
          </Select>
        </div>
        {action === "list_deployments" && <div className="space-y-2"><Label>Project ID (optional)</Label><Input value={projectId} onChange={e => setProjectId(e.target.value)} /></div>}
        {action === "get_deployment" && <div className="space-y-2"><Label>Deployment ID</Label><Input value={deploymentId} onChange={e => setDeploymentId(e.target.value)} /></div>}
        {action === "deploy" && (
          <>
            <div className="space-y-2"><Label>GitHub Repo (owner/repo)</Label><Input value={githubRepo} onChange={e => setGithubRepo(e.target.value)} placeholder="username/my-app" /></div>
            <div className="space-y-2"><Label>Branch</Label><Input value={branch} onChange={e => setBranch(e.target.value)} /></div>
            <div className="space-y-2"><Label>Project Name (optional)</Label><Input value={projectName} onChange={e => setProjectName(e.target.value)} /></div>
          </>
        )}
        <Button onClick={handle} disabled={loading}>{loading ? "Running…" : `Run: ${action}`}</Button>
      </div>
      <ResultPanel result={result} title="Vercel Result" />
    </div>
  );
}

function ZapierTab() {
  const [payload, setPayload] = useState('{\n  "event": "prosper_trigger",\n  "data": {}\n}');
  const [webhookUrl, setWebhookUrl] = useState("");
  const [loading, setLoading] = useState(false); const [result, setResult] = useState<any>(null);

  const handle = async () => {
    let parsedPayload: any;
    try { parsedPayload = JSON.parse(payload); } catch { toast.error("Invalid JSON in payload"); return; }
    setLoading(true);
    try {
      const r = await prosperFetch("/connect/zapier", {
        method: "POST",
        body: JSON.stringify({ action: "trigger", payload: parsedPayload, webhook_url: webhookUrl || undefined }),
      });
      setResult(r); toast.success("Zapier webhook triggered");
    } catch {} setLoading(false);
  };

  return (
    <div className="flex gap-6 h-full">
      <div className="w-72 flex-shrink-0 flex flex-col gap-4 overflow-y-auto pr-2 pb-4">
        <p className="text-xs text-muted-foreground">
          Fires a Zapier webhook. Leave URL blank to use the <code className="bg-muted px-1 rounded">ZAPIER_WEBHOOK_URL</code> env var. Custom URLs must be on <code className="bg-muted px-1 rounded">hooks.zapier.com</code>.
        </p>
        <div className="space-y-2"><Label>Webhook URL (optional)</Label><Input value={webhookUrl} onChange={e => setWebhookUrl(e.target.value)} placeholder="https://hooks.zapier.com/hooks/catch/..." /></div>
        <div className="space-y-2"><Label>Payload (JSON)</Label><Textarea value={payload} onChange={e => setPayload(e.target.value)} className="min-h-[140px] resize-none font-mono text-xs" /></div>
        <Button onClick={handle} disabled={loading}>{loading ? "Triggering…" : "Trigger Webhook"}</Button>
      </div>
      <ResultPanel result={result} title="Zapier Result" />
    </div>
  );
}

function ResultPanel({ result, title }: { result: any; title: string }) {
  return (
    <div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card">
      <div className="border-b p-3 bg-muted/50 font-medium text-sm">{title}</div>
      <ScrollArea className="flex-1 p-4">
        {!result ? (
          <div className="text-muted-foreground text-center py-16 text-sm">Run an action to see results</div>
        ) : (
          <pre className="text-xs whitespace-pre-wrap">{JSON.stringify(result, null, 2)}</pre>
        )}
      </ScrollArea>
    </div>
  );
}

export function IntegrationsPage() {
  return (
    <div className="flex flex-col h-full w-full">
      <Tabs defaultValue="status" className="flex-1 flex flex-col min-h-0">
        <TabsList className="self-start mb-4 flex-wrap gap-1">
          <TabsTrigger value="status">Status</TabsTrigger>
          <TabsTrigger value="gmail">Gmail</TabsTrigger>
          <TabsTrigger value="calendar">Calendar</TabsTrigger>
          <TabsTrigger value="drive">Drive</TabsTrigger>
          <TabsTrigger value="github">GitHub</TabsTrigger>
          <TabsTrigger value="vercel">Vercel</TabsTrigger>
          <TabsTrigger value="zapier">Zapier</TabsTrigger>
        </TabsList>
        <TabsContent value="status"   className="flex-1 mt-0 min-h-0"><StatusTab /></TabsContent>
        <TabsContent value="gmail"    className="flex-1 mt-0 min-h-0"><GmailTab /></TabsContent>
        <TabsContent value="calendar" className="flex-1 mt-0 min-h-0"><CalendarTab /></TabsContent>
        <TabsContent value="drive"    className="flex-1 mt-0 min-h-0"><DriveTab /></TabsContent>
        <TabsContent value="github"   className="flex-1 mt-0 min-h-0"><GitHubTab /></TabsContent>
        <TabsContent value="vercel"   className="flex-1 mt-0 min-h-0"><VercelTab /></TabsContent>
        <TabsContent value="zapier"   className="flex-1 mt-0 min-h-0"><ZapierTab /></TabsContent>
      </Tabs>
    </div>
  );
}
