import { useEffect, useState } from "react";
import { ensureLocalAuth } from "@/lib/prosper";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Toaster } from "@/components/ui/sonner";
import { TooltipProvider } from "@/components/ui/tooltip";
import { ThemeProvider } from "next-themes";
import { Layout } from "@/components/Layout";
import { ConnectionModal } from "@/components/ConnectionModal";
import { SetupWizardPage } from "@/pages/SetupWizardPage";

// ── CORE (7 Main Pages) ──────────────────────────────
import ChatPage from "@/pages/ChatPage";
import { GamePage } from "@/pages/GamePage";
import { BuildPage } from "@/pages/BuildPage";
import { CodePage } from "@/pages/CodePage";
import { ConductorPage } from "@/pages/ConductorPage";
import { ArcadePage } from "@/pages/ArcadePage";
import { SettingsPage } from "@/pages/SettingsPage";

// ── CREATIVE (Combined into one) ─────────────────────
import { ContentPage } from "@/pages/ContentPage";
import { DesignPage } from "@/pages/DesignPage";
import { ScaffoldPage } from "@/pages/ScaffoldPage";
import { CapCutPage } from "@/pages/CapCutPage";
import { RemotionPage } from "@/pages/RemotionPage";
import { BRollPage } from "@/pages/BRollPage";
import { Render3DPage } from "@/pages/Render3DPage";
import { VideoWorkflowPage } from "@/pages/VideoWorkflowPage";

// ── HIDDEN (Collapsed in menu) ──────────────────────
import { ThinkPage } from "@/pages/ThinkPage";
import { ResearchPage } from "@/pages/ResearchPage";
import { AnalyzePage } from "@/pages/AnalyzePage";
import { ActPage } from "@/pages/ActPage";
import { RunPage } from "@/pages/RunPage";
import { AutonomousPage } from "@/pages/AutonomousPage";
import { PlannerPage } from "@/pages/PlannerPage";
import { ForemanPage } from "@/pages/ForemanPage";
import { MemoryPage } from "@/pages/MemoryPage";
import { MemoryLibraryPage } from "@/pages/MemoryLibraryPage";
import { LearnPage } from "@/pages/LearnPage";
import { ArchivePage } from "@/pages/ArchivePage";
import { FilesPage } from "@/pages/FilesPage";
import { YouTubePage } from "@/pages/YouTubePage";
import { ViralPage } from "@/pages/ViralPage";
import { ProjectsPage } from "@/pages/ProjectsPage";
import { SkillsPage } from "@/pages/SkillsPage";
import { PacksPage } from "@/pages/PacksPage";
import { IntegrationsPage } from "@/pages/IntegrationsPage";
import { TeamPage } from "@/pages/TeamPage";
import { SystemPage } from "@/pages/SystemPage";
import { MasterPage } from "@/pages/MasterPage";
import { DatabasePage } from "@/pages/DatabasePage";
import { QAPage } from "@/pages/QAPage";
import { LicensePage } from "@/pages/LicensePage";
import { TelemetryPage } from "@/pages/TelemetryPage";
import { InspectorPage } from "@/pages/InspectorPage";
import { SecurePage } from "@/pages/SecurePage";
import { InstallerPage } from "@/pages/InstallerPage";
import { LLMProvidersPage } from "@/pages/LLMProvidersPage";

const queryClient = new QueryClient();

function AppContent() {
  const [authReady, setAuthReady] = useState(false);
  useEffect(() => { ensureLocalAuth().finally(() => setAuthReady(true)); }, []);
  const [activeTab, setActiveTab] = useState(() =>
    localStorage.getItem("prosper_active_tab") || "chat"
  );
  const [setupDone, setSetupDone] = useState(() =>
    !!localStorage.getItem("prosper_setup_complete")
  );
  const [checking, setChecking] = useState(!localStorage.getItem("prosper_setup_complete"));

  // Check backend for setup_required on first load
  if (typeof window !== "undefined" && !setupDone && checking) {
    const base = (window as any).PROSPER_API_BASE || "/prosper-api";
    fetch(`${base}/health`)
      .then(r => r.json())
      .then((d: any) => {
        if (!d.setup_required) {
          localStorage.setItem("prosper_setup_complete", "1");
          setSetupDone(true);
        }
      })
      .catch(() => setSetupDone(true))
      .finally(() => setChecking(false));
  }

  const navigate = (tab: string) => {
    setActiveTab(tab);
    localStorage.setItem("prosper_active_tab", tab);
  };

  if (checking || !authReady) return (
    <div className="min-h-screen bg-background flex items-center justify-center">
      <div className="text-muted-foreground text-sm animate-pulse">Starting Prosper…</div>
    </div>
  );

  if (!setupDone) return <SetupWizardPage onComplete={() => { localStorage.setItem("prosper_setup_complete","1"); setSetupDone(true); }} />;

  const renderPage = () => {
    switch (activeTab) {
      // ── 7 MAIN PAGES ──────────────────────────────────────────
      case "chat":       return <ChatPage />;
      case "game":       return <GamePage />;
      case "build":      return <BuildPage />;
      case "code":       return <CodePage />;
      case "conductor":  return <ConductorPage />;
      case "arcade":     return <ArcadePage />;
      case "creative":   return <CreativePage />;
      case "settings":   return <SettingsPage onNavigate={navigate} />;

      // ── HIDDEN MENU (Advanced/Knowledge/Interact) ──────────────
      // Interact (Advanced)
      case "think":      return <ThinkPage />;
      case "research":   return <ResearchPage />;
      case "analyze":    return <AnalyzePage />;
      case "act":        return <ActPage />;
      case "run":        return <RunPage />;
      case "autonomous": return <AutonomousPage />;
      case "planner":    return <PlannerPage />;
      case "foreman":    return <ForemanPage />;

      // Knowledge
      case "memory":     return <MemoryPage />;
      case "library":   return <MemoryLibraryPage />;
      case "learn":      return <LearnPage />;
      case "archive":    return <ArchivePage />;
      case "files":      return <FilesPage />;

      // Content (Hidden)
      case "youtube":    return <YouTubePage />;
      case "viral":      return <ViralPage />;

      // Team/Connect
      case "integrations": return <IntegrationsPage />;
      case "team":       return <TeamPage />;
      case "projects":   return <ProjectsPage />;
      case "skills":     return <SkillsPage />;
      case "packs":      return <PacksPage />;

      // System (Hidden)
      case "system":     return <SystemPage />;
      case "master":     return <MasterPage />;
      case "database":   return <DatabasePage />;
      case "qa":         return <QAPage />;
      case "license":    return <LicensePage />;
      case "telemetry":  return <TelemetryPage />;
      case "inspector":  return <InspectorPage />;
      case "secure":     return <SecurePage />;
      case "installer":  return <InstallerPage />;
      case "llm":        return <LLMProvidersPage />;

      default: return <ChatPage />;
    }
  };

  return (
    <>
      <ConnectionModal />
      <Layout activeTab={activeTab} setActiveTab={navigate}>
        {renderPage()}
      </Layout>
    </>
  );
}

// ── CREATIVE PAGE (Combined: Design + Scaffold + CapCut + Remotion + BRoll + 3D + Video) ──
function CreativePage() {
  const [subTab, setSubTab] = useState(() =>
    localStorage.getItem("prosper_creative_tab") || "content"
  );

  const switchTab = (tab: string) => {
    setSubTab(tab);
    localStorage.setItem("prosper_creative_tab", tab);
  };

  const renderSubPage = () => {
    switch (subTab) {
      case "content":   return <ContentPage />;
      case "design":    return <DesignPage />;
      case "scaffold":  return <ScaffoldPage />;
      case "capcut":    return <CapCutPage />;
      case "remotion":  return <RemotionPage />;
      case "broll":     return <BRollPage />;
      case "render3d":  return <Render3DPage />;
      case "workflow":  return <VideoWorkflowPage />;
      default: return <ContentPage />;
    }
  };

  return (
    <div className="space-y-4">
      {/* Creative Sub-Navigation */}
      <div className="flex gap-2 border-b">
        <button
          onClick={() => switchTab("content")}
          className={`px-4 py-2 text-sm font-medium border-b-2 transition ${
            subTab === "content" ? "border-cyan-500 text-cyan-400" : "border-transparent text-muted-foreground"
          }`}
        >
          Content
        </button>
        <button
          onClick={() => switchTab("design")}
          className={`px-4 py-2 text-sm font-medium border-b-2 transition ${
            subTab === "design" ? "border-cyan-500 text-cyan-400" : "border-transparent text-muted-foreground"
          }`}
        >
          Design
        </button>
        <button
          onClick={() => switchTab("scaffold")}
          className={`px-4 py-2 text-sm font-medium border-b-2 transition ${
            subTab === "scaffold" ? "border-cyan-500 text-cyan-400" : "border-transparent text-muted-foreground"
          }`}
        >
          Scaffold
        </button>
        <button
          onClick={() => switchTab("capcut")}
          className={`px-4 py-2 text-sm font-medium border-b-2 transition ${
            subTab === "capcut" ? "border-cyan-500 text-cyan-400" : "border-transparent text-muted-foreground"
          }`}
        >
          CapCut
        </button>
        <button
          onClick={() => switchTab("remotion")}
          className={`px-4 py-2 text-sm font-medium border-b-2 transition ${
            subTab === "remotion" ? "border-cyan-500 text-cyan-400" : "border-transparent text-muted-foreground"
          }`}
        >
          Remotion
        </button>
        <button
          onClick={() => switchTab("broll")}
          className={`px-4 py-2 text-sm font-medium border-b-2 transition ${
            subTab === "broll" ? "border-cyan-500 text-cyan-400" : "border-transparent text-muted-foreground"
          }`}
        >
          B-Roll
        </button>
        <button
          onClick={() => switchTab("render3d")}
          className={`px-4 py-2 text-sm font-medium border-b-2 transition ${
            subTab === "render3d" ? "border-cyan-500 text-cyan-400" : "border-transparent text-muted-foreground"
          }`}
        >
          3D
        </button>
        <button
          onClick={() => switchTab("workflow")}
          className={`px-4 py-2 text-sm font-medium border-b-2 transition ${
            subTab === "workflow" ? "border-cyan-500 text-cyan-400" : "border-transparent text-muted-foreground"
          }`}
        >
          Workflow
        </button>
      </div>

      {/* Render sub-page */}
      <div className="mt-4">
        {renderSubPage()}
      </div>
    </div>
  );
}

function App() {
  return (
    <ThemeProvider attribute="class" defaultTheme="dark" enableSystem={false}>
      <QueryClientProvider client={queryClient}>
        <TooltipProvider>
          <AppContent />
          <Toaster />
        </TooltipProvider>
      </QueryClientProvider>
    </ThemeProvider>
  );
}

export default App;
