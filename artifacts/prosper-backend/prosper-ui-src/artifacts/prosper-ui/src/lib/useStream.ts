import { useState, useCallback, useRef, useEffect } from "react";
import { useConnection } from "./useConnection";
import { toast } from "sonner";

interface UseStreamOptions {
  onMessage?: (chunk: string) => void;
  onComplete?: (fullContent: string) => void;
  onError?: (error: any) => void;
}

export function useStream(options?: UseStreamOptions) {
  const [isStreaming, setIsStreaming] = useState(false);
  const [content, setContent] = useState("");
  const { baseUrl, secret } = useConnection();
  const abortControllerRef = useRef<AbortController | null>(null);
  const optionsRef = useRef(options);
  optionsRef.current = options;

  const startStream = useCallback(
    async (path: string, body?: any) => {
      if (!baseUrl || !secret) {
        optionsRef.current?.onError?.(new Error("Prosper backend not configured."));
        return;
      }

      setIsStreaming(true);
      setContent("");

      const cleanBaseUrl = baseUrl.replace(/\/$/, "");
      const url = `${cleanBaseUrl}${path.startsWith("/") ? path : `/${path}`}`;

      abortControllerRef.current = new AbortController();

      try {
        const response = await fetch(url, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-Prosper-Secret": secret,
          },
          body: JSON.stringify(body),
          signal: abortControllerRef.current.signal,
        });

        if (!response.ok) {
          const errText = await response.text().catch(() => response.statusText);
          throw new Error(`Request failed (${response.status}): ${errText.slice(0, 200)}`);
        }

        const contentType = response.headers.get("content-type") || "";
        if (!contentType.includes("event-stream") && !contentType.includes("text/plain")) {
          const body = await response.text();
          throw new Error(`Expected SSE stream but got ${contentType}. Is the backend running? Response: ${body.slice(0, 100)}`);
        }

        const reader = response.body?.getReader();
        const decoder = new TextDecoder();
        let fullContent = "";
        let buffer = "";

        if (!reader) throw new Error("No response body reader");

        while (true) {
          const { done, value } = await reader.read();
          if (done) break;

          buffer += decoder.decode(value, { stream: true });

          const lines = buffer.split("\n");
          buffer = lines.pop() ?? "";

          for (const line of lines) {
            const trimmed = line.trimEnd();
            if (!trimmed.startsWith("data: ")) continue;
            const data = trimmed.slice(6).trim();
            if (data === "[DONE]" || data === "") continue;

            try {
              const json = JSON.parse(data);
              const textChunk = json.text ?? json.content ?? json.response ?? "";
              if (textChunk) {
                fullContent += textChunk;
                setContent((prev) => prev + textChunk);
                optionsRef.current?.onMessage?.(textChunk);
              }
            } catch {
              if (data) {
                fullContent += data;
                setContent((prev) => prev + data);
                optionsRef.current?.onMessage?.(data);
              }
            }
          }
        }

        setIsStreaming(false);

        if (!fullContent) {
          toast.error("Backend returned an empty response. Check that all services are running.");
        } else {
          optionsRef.current?.onComplete?.(fullContent);
        }
      } catch (error: any) {
        if (error.name === "AbortError") {
          console.log("Stream aborted");
        } else {
          const msg = error.message || "Stream failed";
          toast.error(msg.includes("backend running") ? "Backend unreachable — is it deployed?" : msg);
          optionsRef.current?.onError?.(error);
        }
        setIsStreaming(false);
      }
    },
    [baseUrl, secret]
  );

  const stopStream = useCallback(() => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
    }
  }, []);

  useEffect(() => {
    return () => {
      if (abortControllerRef.current) {
        abortControllerRef.current.abort();
      }
    };
  }, []);

  return { isStreaming, content, startStream, stopStream, setContent };
}
