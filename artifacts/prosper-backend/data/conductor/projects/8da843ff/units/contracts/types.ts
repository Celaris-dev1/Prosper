export interface Health {
  status: 'ok';
  version: string;
}

export interface Probe {
  id: string;
  name: string;
  description?: string;
  target: string;
  interval_seconds: number;
  enabled: boolean;
  created_at: string;
  updated_at: string;
}

export interface ProbeCreate {
  name: string;
  description?: string;
  target: string;
  interval_seconds: number;
  enabled?: boolean;
}

export interface ProbeUpdate {
  name?: string;
  description?: string;
  target?: string;
  interval_seconds?: number;
  enabled?: boolean;
}

export interface ProbeList {
  items: Probe[];
  total: number;
  limit: number;
  offset: number;
}

export interface Error {
  code: string;
  message: string;
  details?: Record<string, unknown>;
}