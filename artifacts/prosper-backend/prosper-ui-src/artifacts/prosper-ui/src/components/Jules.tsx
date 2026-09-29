import { motion, AnimatePresence } from "framer-motion";
import { CheckCircle, XCircle, Wrench, FileCode } from "lucide-react";

export type JulesMood = "idle" | "working" | "fixed" | "failed";

/** Jules, Prosper's repair agent: a small mechanic bot. */
export function JulesAvatar({ mood = "idle", size = 72 }: { mood?: JulesMood; size?: number }) {
  const working = mood === "working";
  const eye = mood === "failed" ? "#f87171" : mood === "fixed" ? "#4ade80" : "#67e8f9";
  return (
    <motion.svg
      width={size}
      height={size}
      viewBox="0 0 80 80"
      aria-label={`Jules is ${mood}`}
      animate={
        working ? { y: [0, -2, 0] } : mood === "fixed" ? { y: [0, -8, 0] } : mood === "failed" ? { rotate: -6, y: 2 } : { y: 0 }
      }
      transition={working ? { duration: 0.9, repeat: Infinity, ease: "easeInOut" } : mood === "fixed" ? { duration: 0.5, repeat: 2 } : { duration: 0.4 }}
    >
      {/* antenna */}
      <line x1="40" y1="8" x2="40" y2="18" stroke="#94a3b8" strokeWidth="2" />
      <motion.circle
        cx="40" cy="7" r="3.5" fill={working ? "#fbbf24" : eye}
        animate={working ? { opacity: [1, 0.3, 1] } : { opacity: 1 }}
        transition={{ duration: 0.8, repeat: working ? Infinity : 0 }}
      />
      {/* head */}
      <rect x="18" y="18" width="44" height="32" rx="10" fill="#334155" stroke="#64748b" strokeWidth="2" />
      {/* visor */}
      <rect x="23" y="25" width="34" height="14" rx="6" fill="#0f172a" />
      {/* eyes: scan left/right while working, blink while idle */}
      <motion.g
        animate={working ? { x: [-4, 4, -4] } : { x: 0 }}
        transition={{ duration: 1.6, repeat: working ? Infinity : 0, ease: "easeInOut" }}
      >
        <motion.rect
          x="29" y="29" width="7" height="6" rx="2" fill={eye}
          animate={mood === "idle" ? { scaleY: [1, 1, 0.1, 1] } : { scaleY: 1 }}
          transition={{ duration: 3, repeat: mood === "idle" ? Infinity : 0, times: [0, 0.9, 0.95, 1] }}
          style={{ transformOrigin: "32px 32px" }}
        />
        <motion.rect
          x="44" y="29" width="7" height="6" rx="2" fill={eye}
          animate={mood === "idle" ? { scaleY: [1, 1, 0.1, 1] } : { scaleY: 1 }}
          transition={{ duration: 3, repeat: mood === "idle" ? Infinity : 0, times: [0, 0.9, 0.95, 1] }}
          style={{ transformOrigin: "47px 32px" }}
        />
      </motion.g>
      {/* mouth */}
      {mood === "fixed" ? (
        <path d="M33 44 Q40 49 47 44" stroke="#4ade80" strokeWidth="2" fill="none" strokeLinecap="round" />
      ) : mood === "failed" ? (
        <path d="M33 47 Q40 42 47 47" stroke="#f87171" strokeWidth="2" fill="none" strokeLinecap="round" />
      ) : (
        <line x1="35" y1="45" x2="45" y2="45" stroke="#94a3b8" strokeWidth="2" strokeLinecap="round" />
      )}
      {/* body */}
      <rect x="26" y="52" width="28" height="18" rx="6" fill="#475569" stroke="#64748b" strokeWidth="2" />
      <circle cx="40" cy="61" r="3" fill={eye} />
      {/* arm + wrench: swings while working */}
      <motion.g
        style={{ transformOrigin: "56px 56px" }}
        animate={working ? { rotate: [-25, 20, -25] } : { rotate: 0 }}
        transition={{ duration: 0.7, repeat: working ? Infinity : 0, ease: "easeInOut" }}
      >
        <line x1="54" y1="57" x2="64" y2="50" stroke="#94a3b8" strokeWidth="3" strokeLinecap="round" />
        <path d="M63 46 l6 -2 l2 3 l-4 4 l3 3 l-3 2 l-4 -4 z" fill="#cbd5e1" />
      </motion.g>
      <line x1="26" y1="57" x2="17" y2="63" stroke="#94a3b8" strokeWidth="3" strokeLinecap="round" />
      {/* sparks */}
      <AnimatePresence>
        {working &&
          [0, 1, 2].map((i) => (
            <motion.circle
              key={i}
              cx={70} cy={46} r={1.6} fill="#fbbf24"
              initial={{ opacity: 0 }}
              animate={{ opacity: [0, 1, 0], x: [0, 6 + i * 3, 10 + i * 4], y: [0, -6 - i * 3, -2 + i * 4] }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.7, repeat: Infinity, delay: i * 0.22 }}
            />
          ))}
      </AnimatePresence>
    </motion.svg>
  );
}

export interface RepairState {
  mood: JulesMood;
  round: number;
  maxRounds: number;
  failure: string;
  files: string[];
  model: string;
  startedAt: string | null;
  finishedAt: string | null;
}

interface EventLike {
  id: number;
  kind: string;
  created_at?: string | null;
  payload?: Record<string, any>;
}

/** Derive Jules' current state from a project's events (newest first or any order). */
export function repairStateFrom(events: EventLike[]): RepairState | null {
  const evs = [...events].sort((a, b) => a.id - b.id);
  const lastStart = [...evs].reverse().find((e) => e.kind === "repair.start");
  if (!lastStart) return null;
  const after = evs.filter((e) => e.id >= lastStart.id);
  const begin = after.find((e) => e.kind === "repair.begin");
  const rounds = after.filter((e) => e.kind === "repair.round");
  const done = after.find((e) => e.kind === "repair.done");
  const lastRound = rounds[rounds.length - 1]?.payload || {};
  const repaired = !!done?.payload?.repaired;
  return {
    mood: done ? (repaired ? "fixed" : "failed") : "working",
    round: rounds.length || Number(done?.payload?.rounds || 0),
    maxRounds: begin?.payload?.max_rounds || lastRound.max_rounds || 20,
    failure: String(lastRound.failure || begin?.payload?.failure || lastStart.payload?.verdict || ""),
    files: done?.payload?.files || lastRound.files_changed || [],
    model: String(lastRound.model || begin?.payload?.model || ""),
    startedAt: lastStart.created_at || null,
    finishedAt: done?.created_at || null,
  };
}

function since(iso: string | null): string {
  if (!iso) return "";
  const t = new Date(iso.endsWith("Z") || iso.includes("+") ? iso : iso + "Z").getTime();
  const m = Math.max(0, Math.round((Date.now() - t) / 60000));
  return m < 60 ? `${m} min` : `${Math.floor(m / 60)} h ${m % 60} min`;
}

/** The Jules card: appears when a build needs fixing, animates while he works. */
export function JulesPanel({ state, onPlay }: { state: RepairState | null; onPlay?: () => void }) {
  if (!state) return null;
  const { mood } = state;
  const title =
    mood === "working" ? "Jules is fixing the game" : mood === "fixed" ? "Jules fixed it" : "Jules couldn't fix it this time";
  return (
    <motion.div
      initial={{ opacity: 0, y: -6 }}
      animate={{ opacity: 1, y: 0 }}
      className={`border rounded-xl p-3 mb-3 flex items-center gap-4 ${
        mood === "working"
          ? "bg-amber-500/5 border-amber-500/30"
          : mood === "fixed"
          ? "bg-green-500/5 border-green-500/30"
          : "bg-red-500/5 border-red-500/30"
      }`}
    >
      <JulesAvatar mood={mood} />
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2">
          {mood === "working" ? (
            <Wrench className="w-3.5 h-3.5 text-amber-400" />
          ) : mood === "fixed" ? (
            <CheckCircle className="w-3.5 h-3.5 text-green-400" />
          ) : (
            <XCircle className="w-3.5 h-3.5 text-red-400" />
          )}
          <span className="text-sm font-medium">{title}</span>
          <span className="text-[10px] text-muted-foreground ml-auto">
            {mood === "working" ? `working ${since(state.startedAt)}` : state.finishedAt ? `${since(state.finishedAt)} ago` : ""}
          </span>
        </div>
        {state.failure && (
          <p className="text-xs text-muted-foreground font-mono mt-1 line-clamp-2" title={state.failure}>
            {mood === "fixed" ? "was: " : ""}
            {state.failure}
          </p>
        )}
        <div className="flex items-center gap-3 mt-1.5 text-[10px] text-muted-foreground">
          <span>
            round {Math.max(state.round, mood === "working" ? state.round + 1 : state.round)} of {state.maxRounds}
          </span>
          {state.model && <span className="font-mono">{state.model}</span>}
          {state.files.length > 0 && (
            <span className="flex items-center gap-1 truncate" title={state.files.join("\n")}>
              <FileCode className="w-3 h-3" /> {state.files.length} file{state.files.length > 1 ? "s" : ""} changed
            </span>
          )}
        </div>
        {mood === "working" && (
          <div className="mt-2 h-1 rounded-full bg-muted overflow-hidden">
            <motion.div
              className="h-full bg-amber-400/70"
              animate={{ x: ["-100%", "250%"] }}
              transition={{ duration: 1.6, repeat: Infinity, ease: "easeInOut" }}
              style={{ width: "40%" }}
            />
          </div>
        )}
      </div>
      {mood === "fixed" && onPlay && (
        <button
          onClick={onPlay}
          className="text-xs px-3 py-1.5 rounded-lg bg-green-500/20 text-green-300 hover:bg-green-500/30 shrink-0"
        >
          ▶ Play
        </button>
      )}
    </motion.div>
  );
}
