import { useState } from "react";
import { Menu, ChevronDown } from "lucide-react";

export function Layout({
  activeTab,
  setActiveTab,
  children,
}: {
  activeTab: string;
  setActiveTab: (tab: string) => void;
  children: React.ReactNode;
}) {
  const [showHidden, setShowHidden] = useState(false);

  const mainPages = [
    { id: "chat", label: "💬 Chat", icon: "💬" },
    { id: "game", label: "🎮 Game", icon: "🎮" },
    { id: "build", label: "🏗️ Build", icon: "🏗️" },
    { id: "code", label: "💻 Code", icon: "💻" },
    { id: "conductor", label: "🎼 Conductor", icon: "🎼" },
    { id: "arcade", label: "🕹️ Arcade", icon: "🕹️" },
    { id: "creative", label: "🎨 Creative", icon: "🎨" },
    { id: "settings", label: "⚙️ Settings", icon: "⚙️" },
  ];

  const hiddenPages = [
    {
      group: "Advanced Interact",
      items: [
        { id: "think", label: "Think" },
        { id: "research", label: "Research" },
        { id: "analyze", label: "Analyze" },
        { id: "act", label: "Act" },
        { id: "run", label: "Run" },
        { id: "autonomous", label: "Autonomous" },
        { id: "planner", label: "Planner" },
        { id: "foreman", label: "Foreman" },
      ],
    },
    {
      group: "Knowledge",
      items: [
        { id: "memory", label: "Memory" },
        { id: "library", label: "GDD Library" },
        { id: "learn", label: "Learn" },
        { id: "archive", label: "Archive" },
        { id: "files", label: "Files" },
      ],
    },
    {
      group: "Content",
      items: [
        { id: "youtube", label: "YouTube" },
        { id: "viral", label: "Viral" },
      ],
    },
    {
      group: "Team & Connect",
      items: [
        { id: "team", label: "Team" },
        { id: "projects", label: "Projects" },
        { id: "skills", label: "Skills" },
        { id: "integrations", label: "Integrations" },
      ],
    },
    {
      group: "System",
      items: [
        { id: "system", label: "System" },
        { id: "master", label: "Master" },
        { id: "database", label: "Database" },
        { id: "qa", label: "QA" },
        { id: "license", label: "License" },
        { id: "telemetry", label: "Telemetry" },
        { id: "inspector", label: "Inspector" },
        { id: "secure", label: "Secure" },
        { id: "installer", label: "Installer" },
        { id: "llm", label: "LLM Providers" },
      ],
    },
  ];

  return (
    <div className="min-h-screen bg-slate-950">
      {/* Top Navigation */}
      <div className="sticky top-0 z-50 bg-slate-900 border-b border-slate-800">
        <div className="flex items-center gap-4 px-4 py-3">
          {/* Logo */}
          <div className="font-bold text-lg text-cyan-400">
            🚀 Prosper
          </div>

          {/* Main Tabs */}
          <div className="flex items-center gap-1">
            {mainPages.map((page) => (
              <button
                key={page.id}
                onClick={() => setActiveTab(page.id)}
                className={`px-3 py-2 text-sm font-medium rounded-md transition ${
                  activeTab === page.id
                    ? "bg-cyan-600 text-white"
                    : "text-slate-300 hover:bg-slate-700"
                }`}
              >
                {page.label}
              </button>
            ))}
          </div>

          {/* Hidden Menu Button */}
          <div className="ml-auto relative">
            <button
              onClick={() => setShowHidden(!showHidden)}
              className="flex items-center gap-2 px-3 py-2 text-sm font-medium text-slate-300 hover:bg-slate-700 rounded-md transition"
            >
              <Menu size={18} />
              Advanced
              <ChevronDown size={16} />
            </button>

            {/* Hidden Menu Dropdown */}
            {showHidden && (
              <div className="absolute right-0 mt-2 bg-slate-800 border border-slate-700 rounded-lg shadow-lg p-4 w-96">
                <div className="space-y-4">
                  {hiddenPages.map((group) => (
                    <div key={group.group}>
                      <h3 className="text-xs font-bold text-cyan-400 uppercase mb-2">
                        {group.group}
                      </h3>
                      <div className="grid grid-cols-2 gap-2">
                        {group.items.map((item) => (
                          <button
                            key={item.id}
                            onClick={() => {
                              setActiveTab(item.id);
                              setShowHidden(false);
                            }}
                            className={`px-3 py-2 text-sm rounded transition text-left ${
                              activeTab === item.id
                                ? "bg-cyan-600 text-white"
                                : "bg-slate-700 text-slate-200 hover:bg-slate-600"
                            }`}
                          >
                            {item.label}
                          </button>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Content Area */}
      <div className="p-6 max-w-7xl mx-auto">
        {children}
      </div>
    </div>
  );
}
