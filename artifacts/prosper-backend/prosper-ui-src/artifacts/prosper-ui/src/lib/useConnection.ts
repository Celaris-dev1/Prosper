import { create } from "zustand";

const DEFAULT_BASE_URL = "/prosper-api";
const DEFAULT_SECRET = "prospernwo";

function getInitialBaseUrl(): string {
  const saved = localStorage.getItem("prosper_baseUrl") || "";
  if (!saved || saved.includes("localhost") || saved.includes("127.0.0.1")) {
    localStorage.setItem("prosper_baseUrl", DEFAULT_BASE_URL);
    return DEFAULT_BASE_URL;
  }
  return saved;
}

function getInitialSecret(): string {
  const saved = localStorage.getItem("prosper_secret") || "";
  if (!saved) {
    localStorage.setItem("prosper_secret", DEFAULT_SECRET);
    return DEFAULT_SECRET;
  }
  return saved;
}

interface ConnectionState {
  baseUrl: string;
  secret: string;
  isConnected: boolean;
  setConnection: (baseUrl: string, secret: string) => void;
  clearConnection: () => void;
}

export const useConnection = create<ConnectionState>((set) => ({
  baseUrl: getInitialBaseUrl(),
  secret: getInitialSecret(),
  isConnected: true,
  setConnection: (baseUrl: string, secret: string) => {
    localStorage.setItem("prosper_baseUrl", baseUrl);
    localStorage.setItem("prosper_secret", secret);
    set({ baseUrl, secret, isConnected: true });
  },
  clearConnection: () => {
    localStorage.removeItem("prosper_baseUrl");
    localStorage.removeItem("prosper_secret");
    set({ baseUrl: "", secret: "", isConnected: false });
  },
}));
