import { useState, useEffect, useRef } from "react";
import { prosperFetch } from "@/lib/prosper";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Badge } from "@/components/ui/badge";
import { FolderOpen, Upload, Trash2, RefreshCw, File, Gamepad2, ExternalLink, Play } from "lucide-react";
import { toast } from "sonner";

interface UploadedFile { filename: string; size: number; type: string; uploaded_at?: string; path?: string; }
interface GameBuild { game_id: string; title: string; platform: string; play_url: string; embed_url: string; }

export function FilesPage() {
  const [files, setFiles] = useState<UploadedFile[]>([]);
  const [games, setGames] = useState<GameBuild[]>([]);
  const [uploading, setUploading] = useState(false);
  const singleRef = useRef<HTMLInputElement>(null);
  const multiRef = useRef<HTMLInputElement>(null);
  const folderRef = useRef<HTMLInputElement>(null);

  const loadFiles = async () => {
    try { const d = await prosperFetch("/files/uploads", { method: "GET" }); setFiles(Array.isArray(d) ? d : (d?.files || [])); } catch {}
  };

  const loadGames = async () => {
    try { const d = await prosperFetch("/files/games", { method: "GET" }); setGames(d?.games || []); } catch {}
  };

  useEffect(() => {
    loadFiles();
    loadGames();
  }, []);

  const upload = async (fd: FormData, endpoint: string) => {
    setUploading(true);
    try {
      await prosperFetch(endpoint, { method: "POST", body: fd });
      toast.success("Uploaded successfully");
      loadFiles();
    } catch {}
    setUploading(false);
  };

  const handleSingle = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]; if (!file) return;
    const fd = new FormData(); fd.append("file", file);
    await upload(fd, "/files/upload");
    if (singleRef.current) singleRef.current.value = "";
  };

  const handleMulti = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = e.target.files; if (!files?.length) return;
    const fd = new FormData();
    Array.from(files).forEach(f => fd.append("files", f));
    await upload(fd, "/files/upload-multiple");
    if (multiRef.current) multiRef.current.value = "";
  };

  const handleFolder = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = e.target.files; if (!files?.length) return;
    const fd = new FormData();
    Array.from(files).forEach(f => fd.append("files", f));
    await upload(fd, "/files/upload-folder");
    if (folderRef.current) folderRef.current.value = "";
  };

  const deleteFile = async (filename: string) => {
    try {
      await prosperFetch(`/files/uploads/${encodeURIComponent(filename)}`, { method: "DELETE" });
      toast.success("Deleted");
      loadFiles();
    } catch {}
  };

  const fmt = (bytes: number) => bytes < 1024 ? `${bytes} B` : bytes < 1024 * 1024 ? `${(bytes / 1024).toFixed(1)} KB` : `${(bytes / 1024 / 1024).toFixed(1)} MB`;

  return (
    <div className="flex flex-col h-full gap-4">
      <div className="flex items-center gap-2">
        <FolderOpen className="h-5 w-5 text-primary" />
        <h2 className="font-semibold">Files</h2>
        <span className="text-sm text-muted-foreground ml-1">— Upload and manage files for analysis and processing</span>
      </div>

      <div className="grid grid-cols-3 gap-3 flex-shrink-0">
        <input ref={singleRef} type="file" className="hidden" onChange={handleSingle} />
        <input ref={multiRef} type="file" className="hidden" multiple onChange={handleMulti} />
        <input ref={folderRef} type="file" className="hidden" {...({ webkitdirectory: "", mozdirectory: "" } as any)} onChange={handleFolder} />

        {[
          { label: "Upload File", desc: "Single file — CSV, JSON, image, PDF…", ref: singleRef },
          { label: "Upload Multiple", desc: "Select multiple files at once", ref: multiRef },
          { label: "Upload Folder", desc: "Entire folder preserving structure", ref: folderRef },
        ].map(({ label, desc, ref }) => (
          <Card key={label} className="cursor-pointer hover:border-primary transition-colors" onClick={() => ref.current?.click()}>
            <CardContent className="p-4 flex flex-col items-center gap-2 text-center">
              <Upload className="h-6 w-6 text-primary" />
              <div className="font-medium text-sm">{label}</div>
              <div className="text-xs text-muted-foreground">{desc}</div>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Playable Game Builds */}
      {games.length > 0 && (
        <div className="border rounded-xl bg-card p-4 space-y-3">
          <div className="flex items-center gap-2">
            <Gamepad2 className="h-5 w-5 text-primary" />
            <h3 className="font-semibold">Playable Game Builds ({games.length})</h3>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
            {games.map((game) => (
              <div key={game.game_id} className="border rounded-lg p-3 bg-background">
                <div className="flex items-center gap-2 mb-2">
                  <span className="font-medium text-sm truncate flex-1">{game.title}</span>
                  <Badge variant="outline" className="text-[9px] shrink-0">{game.platform}</Badge>
                </div>
                <div className="flex items-center gap-2">
                  <Button size="sm" variant="default" onClick={() => window.open(game.play_url, "_blank")} className="gap-1 flex-1">
                    <Play className="w-3 h-3" /> Play
                  </Button>
                  <Button size="sm" variant="outline" onClick={() => window.open(game.embed_url, "_blank")} className="gap-1 shrink-0">
                    <ExternalLink className="w-3 h-3" /> Embed
                  </Button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card min-w-0">
        <div className="flex items-center justify-between px-4 py-3 border-b bg-muted/50">
          <span className="font-medium text-sm">{files.length} file{files.length !== 1 ? "s" : ""}</span>
          <Button variant="ghost" size="icon" className="h-7 w-7" onClick={loadFiles} disabled={uploading}><RefreshCw className={`h-3.5 w-3.5 ${uploading ? "animate-spin" : ""}`} /></Button>
        </div>
        <ScrollArea className="flex-1 p-4">
          {files.length === 0 && games.length === 0 && <div className="text-center text-muted-foreground py-16 text-sm">No files uploaded yet</div>}
          <div className="grid grid-cols-2 gap-3">
            {files.map(f => (
              <div key={f.filename} className="flex items-center gap-3 border border-border rounded-lg p-3 bg-background group">
                <File className="h-8 w-8 text-muted-foreground flex-shrink-0" />
                <div className="flex-1 min-w-0">
                  <div className="font-medium text-sm truncate">{f.filename}</div>
                  <div className="flex items-center gap-2 mt-0.5">
                    <Badge variant="outline" className="text-[9px] px-1.5">{f.type || "file"}</Badge>
                    <span className="text-[11px] text-muted-foreground">{fmt(f.size || 0)}</span>
                  </div>
                  {f.path && <div className="text-[10px] text-muted-foreground/60 truncate mt-0.5">{f.path}</div>}
                </div>
                <Button variant="ghost" size="icon" className="h-7 w-7 opacity-0 group-hover:opacity-100 text-destructive hover:text-destructive" onClick={() => deleteFile(f.filename)}>
                  <Trash2 className="h-3.5 w-3.5" />
                </Button>
              </div>
            ))}
          </div>
        </ScrollArea>
      </div>
    </div>
  );
}
