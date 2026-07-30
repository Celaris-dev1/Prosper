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
