import { useRef, useState } from "react";
import { Maximize2, RotateCcw, X, ExternalLink } from "lucide-react";

/** Absolute URL for a backend-served path (built games live under /builds). */
export function backendUrl(path: string): string {
  const base = (localStorage.getItem("prosper_baseUrl") || "").replace(/\/$/, "");
  return `${base}${path.startsWith("/") ? path : `/${path}`}`;
}

/** Plays a built browser game inside Prosper. */
export function GamePlayer({
  src,
  title,
  onClose,
  height = 600,
}: {
  src: string;
  title: string;
  onClose?: () => void;
  height?: number;
}) {
  const frame = useRef<HTMLIFrameElement>(null);
  const [nonce, setNonce] = useState(0);
  const url = backendUrl(src);
  const focusGame = () => frame.current?.contentWindow?.focus();

  return (
    <div className="border rounded-xl overflow-hidden bg-card flex flex-col">
      <div className="flex items-center gap-2 px-3 py-2 border-b bg-muted/30">
        <span className="text-xs font-medium truncate">▶ {title}</span>
        <span className="text-[10px] text-muted-foreground hidden sm:inline">click the game to give it the keyboard</span>
        <div className="ml-auto flex items-center gap-1">
          <button className="p-1.5 rounded hover:bg-muted" title="Restart" onClick={() => setNonce((n) => n + 1)}>
            <RotateCcw className="w-3.5 h-3.5" />
          </button>
          <button className="p-1.5 rounded hover:bg-muted" title="Full screen" onClick={() => frame.current?.requestFullscreen?.()}>
            <Maximize2 className="w-3.5 h-3.5" />
          </button>
          <a className="p-1.5 rounded hover:bg-muted" title="Open in a new tab" href={url} target="_blank" rel="noreferrer">
            <ExternalLink className="w-3.5 h-3.5" />
          </a>
          {onClose && (
            <button className="p-1.5 rounded hover:bg-muted" title="Close" onClick={onClose}>
              <X className="w-3.5 h-3.5" />
            </button>
          )}
        </div>
      </div>
      <iframe
        key={nonce}
        ref={frame}
        src={url}
        title={title}
        onLoad={focusGame}
        onMouseEnter={focusGame}
        allow="autoplay; fullscreen; gamepad"
        allowFullScreen
        sandbox="allow-scripts allow-same-origin allow-pointer-lock"
        style={{ border: "none", width: "100%", height, background: "#000" }}
      />
    </div>
  );
}
