import { createRoot } from "react-dom/client";
import App from "./App";
import "./index.css";

// The connection (address and secret) is set up by ensureLocalAuth() in App: no secret is baked into the bundle.

createRoot(document.getElementById("root")!).render(<App />);
