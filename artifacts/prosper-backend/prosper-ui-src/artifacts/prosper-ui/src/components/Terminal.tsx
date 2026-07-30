import { useEffect, useRef, useState } from "react";
import { Terminal as XTerm } from "@xterm/xterm";
import { FitAddon } from "@xterm/addon-fit";
import { WebLinksAddon } from "@xterm/addon-web-links";
import "@xterm/xterm/css/xterm.css";
import { useConnection } from "@/lib/useConnection";
import { StatusDot } from "./StatusDot";

interface TerminalProps {
  className?: string;
}

export function Terminal({ className = "" }: TerminalProps) {
  const terminalRef = useRef<HTMLDivElement>(null);
  const { baseUrl, secret, isConnected } = useConnection();
  const [wsStatus, setWsStatus] = useState<"online" | "offline" | "active">("offline");

  useEffect(() => {
    if (!terminalRef.current || !isConnected || !baseUrl || !secret) return;

    const term = new XTerm({
      theme: {
        background: "#0b101e", // matches --background roughly
        foreground: "#d1d5db",
        cursor: "#3b82f6",
      },
      fontFamily: "JetBrains Mono, monospace",
      fontSize: 14,
    });

    const fitAddon = new FitAddon();
    const webLinksAddon = new WebLinksAddon();

    term.loadAddon(fitAddon);
    term.loadAddon(webLinksAddon);
    term.open(terminalRef.current);
    fitAddon.fit();

    // Setup WebSocket
    const wsUrl = new URL(baseUrl);
    wsUrl.protocol = wsUrl.protocol === "https:" ? "wss:" : "ws:";
    wsUrl.pathname = "/terminal/ws";
    wsUrl.searchParams.set("secret", secret);

    const ws = new WebSocket(wsUrl.toString());

    ws.onopen = () => {
      setWsStatus("online");
      term.writeln("Connected to Prosper Terminal.");
    };

    ws.onmessage = (event) => {
      term.write(event.data);
    };

    ws.onclose = () => {
      setWsStatus("offline");
      term.writeln("\nConnection closed.");
    };

    ws.onerror = (error) => {
      setWsStatus("offline");
      term.writeln("\nWebSocket error occurred.");
    };

    term.onData((data) => {
      if (ws.readyState === WebSocket.OPEN) {
        ws.send(data);
      }
    });

    const handleResize = () => {
      fitAddon.fit();
      if (ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify({ type: "resize", cols: term.cols, rows: term.rows }));
      }
    };

    window.addEventListener("resize", handleResize);

    return () => {
      window.removeEventListener("resize", handleResize);
      ws.close();
      term.dispose();
    };
  }, [baseUrl, secret, isConnected]);

  return (
    <div className={`relative flex flex-col w-full h-full bg-background border rounded-md overflow-hidden ${className}`}>
        <div className="flex items-center justify-between px-4 py-2 border-b bg-muted/50">
            <div className="flex items-center gap-2">
                <span className="text-sm font-medium font-mono">Terminal</span>
                <StatusDot status={wsStatus} />
            </div>
        </div>
      <div ref={terminalRef} className="flex-1 p-2 w-full h-full overflow-hidden" />
    </div>
  );
}
