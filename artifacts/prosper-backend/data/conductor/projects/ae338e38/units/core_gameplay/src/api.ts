const API_BASE_URL: string =
  (window as unknown as { API_BASE_URL?: string }).API_BASE_URL || 'http://localhost:8000';

export function getApiBaseUrl(): string {
  return API_BASE_URL;
}

export async function apiGet<T>(path: string): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`);
  if (!response.ok) {
    throw new Error(`API GET ${path} failed with status ${response.status}`);
  }
  return (await response.json()) as T;
}

export async function apiPost<T>(path: string, body?: unknown): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (!response.ok) {
    throw new Error(`API POST ${path} failed with status ${response.status}`);
  }
  return (await response.json()) as T;
}