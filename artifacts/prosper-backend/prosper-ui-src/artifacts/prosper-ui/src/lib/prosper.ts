import { toast } from "sonner";

export async function prosperFetch(path: string, options: RequestInit = {}) {
  const baseUrl = localStorage.getItem("prosper_baseUrl");
  const secret = localStorage.getItem("prosper_secret");

  if (!baseUrl || !secret) {
    throw new Error("Prosper backend not configured.");
  }

  const cleanBaseUrl = baseUrl.replace(/\/$/, "");
  const url = `${cleanBaseUrl}${path.startsWith("/") ? path : `/${path}`}`;

  const headers = new Headers(options.headers);
  headers.set("X-Prosper-Secret", secret);
  if (!headers.has("Content-Type") && !(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }

  try {
    const response = await fetch(url, {
      ...options,
      headers,
    });

    if (!response.ok) {
      const errorText = await response.text();
      let errorDetail = response.statusText;
      try {
        const errJson = JSON.parse(errorText);
        errorDetail = errJson.detail || errJson.message || errorDetail;
      } catch (e) {
        errorDetail = errorText || errorDetail;
      }
      throw new Error(`API Error: ${response.status} - ${errorDetail}`);
    }

    // Check if the response is JSON before parsing
    const contentType = response.headers.get("content-type");
    if (contentType && contentType.includes("application/json")) {
        return await response.json();
    }
    
    return await response.text();
    
  } catch (error: any) {
    toast.error(error.message || "Failed to fetch from Prosper backend.");
    throw error;
  }
}

/**
 * Make the UI work with no typing: when this page is served by the backend on the same machine, ask it for its secret once and keep it.
 * Returns true when the UI can call the API. A remote or hosted setup still uses the connection dialog.
 */
export async function ensureLocalAuth(): Promise<boolean> {
  try {
    if (localStorage.getItem("prosper_secret")) {
      if (!localStorage.getItem("prosper_baseUrl")) localStorage.setItem("prosper_baseUrl", "/prosper-api");
      return true;
    }
    const r = await fetch("/setup/api/local-secret", { headers: { "X-Prosper-Local": "1" } });
    if (!r.ok) return false;
    const { secret } = await r.json();
    if (!secret) return false;
    localStorage.setItem("prosper_secret", secret);
    localStorage.setItem("prosper_baseUrl", "/prosper-api");
    return true;
  } catch {
    return false;
  }
}

/** Fetch with the saved secret and no toast; for calls that handle their own errors (the chat). */
export async function prosperRequest(path: string, init: RequestInit = {}): Promise<Response> {
  const base = (localStorage.getItem("prosper_baseUrl") || "/prosper-api").replace(/\/$/, "");
  const headers = new Headers(init.headers);
  headers.set("X-Prosper-Secret", localStorage.getItem("prosper_secret") || "");
  if (init.body && !headers.has("Content-Type")) headers.set("Content-Type", "application/json");
  return fetch(`${base}${path.startsWith("/") ? path : `/${path}`}`, { ...init, headers });
}
