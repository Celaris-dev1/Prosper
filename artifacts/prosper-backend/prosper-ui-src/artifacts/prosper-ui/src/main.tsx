import { createRoot } from "react-dom/client";
import App from "./App";
import "./index.css";

// Auto-configure connection to local backend if not already set
(function autoConnect() {
  const base = import.meta.env.BASE_URL?.replace(/\/$/, "") || "";
  const apiPath = `${base}/api`;
  if (!localStorage.getItem("prosper_baseUrl")) {
    localStorage.setItem("prosper_baseUrl", `${window.location.origin}${apiPath}`);
  }
  if (!localStorage.getItem("prosper_secret")) {
    const secret = import.meta.env.VITE_PROSPER_SECRET || "prosper-replit";
    localStorage.setItem("prosper_secret", secret);
  }
})();

createRoot(document.getElementById("root")!).render(<App />);
