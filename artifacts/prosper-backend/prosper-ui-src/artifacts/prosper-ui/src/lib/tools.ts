/** The pages that used to sit in the header's Advanced menu. They still work; Settings → More tools opens them. */
export const MORE_TOOLS: { group: string; items: { id: string; label: string }[] }[] = [
  { group: "Build", items: [{ id: "game", label: "Game builder" }, { id: "packs", label: "Your packs" }, { id: "build", label: "Autonomous tasks" }, { id: "code", label: "Code" }, { id: "arcade", label: "Arcade" }, { id: "creative", label: "Creative" }] },
  { group: "Interact", items: [{ id: "think", label: "Think" }, { id: "research", label: "Research" }, { id: "analyze", label: "Analyze" }, { id: "act", label: "Act" }, { id: "run", label: "Run" }, { id: "autonomous", label: "Autonomous" }, { id: "planner", label: "Planner" }, { id: "foreman", label: "Foreman" }] },
  { group: "Knowledge", items: [{ id: "memory", label: "Memory" }, { id: "library", label: "GDD library" }, { id: "learn", label: "Learn" }, { id: "archive", label: "Archive" }, { id: "files", label: "Files" }] },
  { group: "Content", items: [{ id: "youtube", label: "YouTube" }, { id: "viral", label: "Viral" }] },
  { group: "Team", items: [{ id: "team", label: "Team" }, { id: "projects", label: "Projects" }, { id: "skills", label: "Skills" }, { id: "integrations", label: "Integrations" }] },
  { group: "System", items: [{ id: "system", label: "System" }, { id: "master", label: "Master" }, { id: "database", label: "Database" }, { id: "qa", label: "QA" }, { id: "license", label: "Licence" }, { id: "telemetry", label: "Telemetry" }, { id: "inspector", label: "Inspector" }, { id: "secure", label: "Secure" }, { id: "installer", label: "Installer" }, { id: "llm", label: "LLM providers" }] },
];
