/**
 * LLM client with provider failover chain, mirroring the litellm config:
 * NVIDIA NIM → Groq → Gemini → Cerebras (all OpenAI-compatible).
 * Override via LLM_PROVIDER_CHAIN env: "provider:model:base_url:key,..." (base_url optional)
 */

interface Provider {
  name: string;
  model: string;
  baseUrl: string;
  apiKey: string;
}

const CHAIN: Provider[] = [
  {
    name: 'nvidia',
    model: process.env.NVIDIA_MODEL ?? 'mistralai/mistral-nemotron',
    baseUrl: process.env.NVIDIA_BASE_URL ?? 'https://integrate.api.nvidia.com/v1',
    apiKey: process.env.NVIDIA_API_KEY ?? '',
  },
  {
    name: 'groq',
    model: process.env.GROQ_MODEL ?? 'openai/gpt-oss-120b',
    baseUrl: process.env.GROQ_BASE_URL ?? 'https://api.groq.com/openai/v1',
    apiKey: process.env.GROQ_API_KEY ?? '',
  },
  {
    name: 'gemini',
    model: process.env.GEMINI_MODEL ?? 'gemini-2.5-flash',
    baseUrl:
      process.env.GEMINI_BASE_URL ?? 'https://generativelanguage.googleapis.com/v1beta/openai',
    apiKey: process.env.GEMINI_API_KEY ?? '',
  },
  {
    name: 'cerebras',
    model: process.env.CEREBRAS_MODEL ?? 'gpt-oss-120b',
    baseUrl: process.env.CEREBRAS_BASE_URL ?? 'https://api.cerebras.ai/v1',
    apiKey: process.env.CEREBRAS_API_KEY ?? '',
  },
].filter((p) => p.apiKey);

export interface ChatMessage {
  role: 'system' | 'user' | 'assistant';
  content: string;
}

export interface ChatResult {
  text: string;
  provider: string;
  model: string;
}

export class LlmError extends Error {}

export async function chat(
  messages: ChatMessage[],
  opts: { temperature?: number; maxTokens?: number; timeoutMs?: number } = {}
): Promise<ChatResult> {
  if (CHAIN.length === 0) {
    throw new LlmError(
      'no LLM providers configured — set NVIDIA_API_KEY / GROQ_API_KEY / GEMINI_API_KEY / CEREBRAS_API_KEY'
    );
  }

  const errors: string[] = [];
  for (const p of CHAIN) {
    try {
      const text = await callProvider(p, messages, opts);
      return { text, provider: p.name, model: p.model };
    } catch (err) {
      errors.push(`${p.name}: ${String((err as Error)?.message ?? err)}`);
    }
  }
  throw new LlmError(`all providers failed — ${errors.join(' | ')}`);
}

async function callProvider(
  p: Provider,
  messages: ChatMessage[],
  opts: { temperature?: number; maxTokens?: number; timeoutMs?: number }
): Promise<string> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), opts.timeoutMs ?? 45000);
  try {
    const res = await fetch(`${p.baseUrl}/chat/completions`, {
      method: 'POST',
      headers: {
        authorization: `Bearer ${p.apiKey}`,
        'content-type': 'application/json',
      },
      body: JSON.stringify({
        model: p.model,
        messages,
        temperature: opts.temperature ?? 0.3,
        max_tokens: opts.maxTokens ?? 2048,
      }),
      signal: controller.signal,
    });
    if (!res.ok) {
      const body = await res.text().catch(() => '');
      throw new Error(`HTTP ${res.status} ${body.slice(0, 200)}`);
    }
    const json = (await res.json()) as {
      choices?: Array<{ message?: { content?: string } }>;
    };
    const text = json.choices?.[0]?.message?.content;
    if (!text) throw new Error('empty completion');
    return text;
  } finally {
    clearTimeout(timer);
  }
}

/** Which providers are live (for UI badge). */
export function providerChain(): Array<{ name: string; model: string }> {
  return CHAIN.map((p) => ({ name: p.name, model: p.model }));
}
