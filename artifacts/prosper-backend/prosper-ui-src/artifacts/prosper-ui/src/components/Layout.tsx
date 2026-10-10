import { MessageSquare, Workflow, Settings as SettingsIcon } from "lucide-react";
import { Logo } from "@/components/Logo";

/** The three places a person works in. Everything else (the old advanced pages) lives under Settings → More tools. */
export const MAIN_TABS = [
  { id: "chat", label: "Chat", Icon: MessageSquare },
  { id: "conductor", label: "Conductor", Icon: Workflow },
  { id: "settings", label: "Settings", Icon: SettingsIcon },
] as const;

export function Layout({
  activeTab,
  setActiveTab,
  children,
}: {
  activeTab: string;
  setActiveTab: (tab: string) => void;
  children: React.ReactNode;
}) {
  // A page opened from "More tools" belongs to Settings, so Settings stays lit while it is open.
  const current = MAIN_TABS.some((t) => t.id === activeTab) ? activeTab : "settings";

  return (
    <div className="min-h-screen bg-background text-foreground flex flex-col">
      <header className="sticky top-0 z-40 border-b border-border bg-background/85 backdrop-blur supports-[backdrop-filter]:bg-background/70">
        <div className="mx-auto flex h-14 max-w-[1400px] items-center gap-6 px-4 sm:px-6">
          <button onClick={() => setActiveTab("chat")} className="shrink-0 rounded-md focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring" aria-label="Prosper home">
            <Logo />
          </button>

          <nav className="flex items-center gap-1" aria-label="Main">
            {MAIN_TABS.map(({ id, label, Icon }) => {
              const on = current === id;
              return (
                <button
                  key={id}
                  onClick={() => setActiveTab(id)}
                  aria-current={on ? "page" : undefined}
                  aria-label={label}
                  className={`group relative flex h-9 items-center gap-2 rounded-lg px-3 text-sm font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring ${
                    on ? "bg-primary/12 text-primary" : "text-muted-foreground hover:bg-muted hover:text-foreground"
                  }`}
                >
                  <Icon className="h-4 w-4" strokeWidth={2} aria-hidden />
                  <span className="hidden sm:inline">{label}</span>
                  {on && <span className="absolute inset-x-3 -bottom-[13px] h-0.5 rounded-full bg-primary" aria-hidden />}
                </button>
              );
            })}
          </nav>
        </div>
      </header>

      <main className="mx-auto w-full max-w-[1400px] flex-1 px-4 py-6 sm:px-6">{children}</main>
    </div>
  );
}
