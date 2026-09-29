import { useEffect, useState } from "react";
import { prosperFetch } from "@/lib/prosper";
import { Badge } from "@/components/ui/badge";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Gamepad2, Wrench, RefreshCw } from "lucide-react";
import { motion } from "framer-motion";
import { GamePlayer } from "@/components/GamePlayer";
import { JulesAvatar } from "@/components/Jules";

interface ProjectSummary {
  id: string;
  title: string;
  genre: string | null;
  platform: string | null;
  scale: string | null;
  created_at: string | null;
  verdict: string | null;
  playable: boolean;
  play_url: string | null;
  repairing: boolean;
  repaired: boolean;
  failed: boolean;
}

const GENRE_EMOJI: Record<string, string> = {
  platformer: "🐸", puzzle: "💎", shooter: "🚀", card_game: "🃏", tower_defense: "🏰",
  physics: "🪨", adventure: "🗝️", racing: "🏎️", rpg: "⚔️",
};

/** Every game Prosper has finished, playable right here. */
export function ArcadePage() {
  const [projects, setProjects] = useState<ProjectSummary[]>([]);
  const [loading, setLoading] = useState(false);
  const [playing, setPlaying] = useState<ProjectSummary | null>(null);

  const load = async () => {
    setLoading(true);
    try {
      const res = await prosperFetch("/api/conductor/projects");
      setProjects(res.projects || []);
    } catch {
      /* prosperFetch already toasts */
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    const t = setInterval(load, 15000);
    return () => clearInterval(t);
  }, []);

  const games = projects.filter((p) => p.playable && p.play_url);
  const workshop = projects.filter((p) => p.repairing);

  return (
    <div className="flex flex-col h-full gap-4">
      <div className="flex items-center gap-3">
        <Gamepad2 className="w-5 h-5 text-primary" />
        <h1 className="text-lg font-semibold">Arcade</h1>
        <span className="text-xs text-muted-foreground">Games Prosper built and verified playable. Click one to play.</span>
        <button onClick={load} className="ml-auto p-1.5 rounded hover:bg-muted" title="Refresh">
          <RefreshCw className={`w-4 h-4 ${loading ? "animate-spin" : ""}`} />
        </button>
      </div>

      {playing && playing.play_url && (
        <GamePlayer src={playing.play_url} title={playing.title} onClose={() => setPlaying(null)} height={620} />
      )}

      <ScrollArea className="flex-1 min-h-0">
        {workshop.length > 0 && (
          <div className="mb-5">
            <div className="flex items-center gap-2 mb-2 text-xs text-muted-foreground">
              <Wrench className="w-3.5 h-3.5 text-amber-400" /> In Jules' workshop
            </div>
            <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
              {workshop.map((p) => (
                <div key={p.id} className="border rounded-xl p-3 bg-amber-500/5 border-amber-500/30 flex items-center gap-3">
                  <JulesAvatar mood="working" size={48} />
                  <div className="min-w-0">
                    <div className="text-sm font-medium truncate">{p.title}</div>
                    <div className="text-[11px] text-muted-foreground">Jules is fixing it ({p.verdict || "checking"})</div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {games.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-48 text-muted-foreground opacity-50 gap-2">
            <Gamepad2 className="w-10 h-10" />
            <p className="text-sm">No playable games yet. Build one in Conductor.</p>
          </div>
        ) : (
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 pr-2">
            {games.map((p, i) => (
              <motion.button
                key={p.id}
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: i * 0.03 }}
                onClick={() => setPlaying(p)}
                className={`text-left border rounded-xl p-4 bg-card hover:bg-muted/50 transition-colors ${
                  playing?.id === p.id ? "ring-1 ring-primary/60" : ""
                }`}
              >
                <div className="text-3xl mb-2">{GENRE_EMOJI[p.genre || ""] || "🎮"}</div>
                <div className="font-medium text-sm truncate">{p.title}</div>
                <div className="flex flex-wrap gap-1 mt-2">
                  {p.genre && <Badge variant="outline" className="text-[10px]">{p.genre.replace("_", " ")}</Badge>}
                  {p.scale && <Badge variant="outline" className="text-[10px]">{p.scale}</Badge>}
                  {p.repaired && (
                    <Badge variant="outline" className="text-[10px] text-green-400 border-green-500/40">fixed by Jules</Badge>
                  )}
                </div>
                <div className="text-xs text-primary mt-3">▶ Play</div>
              </motion.button>
            ))}
          </div>
        )}
      </ScrollArea>
    </div>
  );
}
