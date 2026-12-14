export type Msg = { role: "user" | "assistant"; content: string };
export type ProviderId = "gemini" | "openai" | "anthropic" | "local";
export type ProviderInfo = { id: ProviderId; label: string; configured: boolean; models: string[]; hint: string };

const env = (k: string) => process.env[k]?.trim() || "";
export const PROVIDER_IDS: ProviderId[] = ["gemini", "openai", "anthropic", "local"];
const LABEL: Record<ProviderId, string> = { gemini: "Google Gemini", openai: "OpenAI", anthropic: "Anthropic Claude", local: "Local model" };
const HINT: Record<ProviderId, string> = { gemini: "Set GEMINI_API_KEY on the server", openai: "Set OPENAI_API_KEY on the server", anthropic: "Set ANTHROPIC_API_KEY on the server", local: "Set LOCAL_LLM_BASE_URL (Ollama or LM Studio) on the server" };
const ENV_DEFAULT: Record<ProviderId, string> = { gemini: "GEMINI_MODEL", openai: "OPENAI_MODEL", anthropic: "ANTHROPIC_MODEL", local: "LOCAL_LLM_MODEL" };
const ENV_ALLOW: Record<ProviderId, string> = { gemini: "GEMINI_MODELS", openai: "OPENAI_MODELS", anthropic: "ANTHROPIC_MODELS", local: "LOCAL_LLM_MODELS" };
// Starting suggestions only. Real availability comes from the provider's own model list when a key is set.
const SUGGESTED: Record<ProviderId, string[]> = { gemini: ["gemini-2.5-flash", "gemini-2.5-pro"], anthropic: ["claude-sonnet-5-5", "claude-opus-5-5", "claude-haiku-5-5"], openai: [], local: [] };
const SKIP = /embedding|embed|whisper|tts|dall-e|moderation|image|imagen|veo|audio|realtime|transcribe|davinci|babbage|aqa|robotics|live|antigravity|deep-research|search|computer-use/i;

export function isConfigured(id: ProviderId): boolean {
  return id === "gemini" ? !!env("GEMINI_API_KEY") : id === "openai" ? !!env("OPENAI_API_KEY") : id === "anthropic" ? !!env("ANTHROPIC_API_KEY") : !!env("LOCAL_LLM_BASE_URL");
}
const base = (id: ProviderId) => ({ gemini: env("GEMINI_BASE_URL") || "https://generativelanguage.googleapis.com", openai: env("OPENAI_BASE_URL") || "https://api.openai.com/v1", anthropic: env("ANTHROPIC_BASE_URL") || "https://api.anthropic.com", local: env("LOCAL_LLM_BASE_URL") })[id].replace(/\/$/, "");

async function getJson<T>(url: string, headers: Record<string, string>): Promise<T> {
  const res = await fetch(url, { headers, signal: AbortSignal.timeout(6000) });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return (await res.json()) as T;
}
type Listing = { models?: { name: string; supportedGenerationMethods?: string[] }[]; data?: { id: string }[] };

async function fetchLive(id: ProviderId): Promise<string[]> {
  const b = base(id);
  try {
    if (id === "gemini") {
      const d = await getJson<Listing>(`${b}/v1beta/models?pageSize=200`, { "x-goog-api-key": env("GEMINI_API_KEY") });
      return (d.models ?? []).filter((m) => (m.supportedGenerationMethods ?? ["generateContent"]).includes("generateContent")).map((m) => m.name.replace(/^models\//, "")).filter((n) => !SKIP.test(n));
    }
    if (id === "anthropic") {
      const d = await getJson<Listing>(`${b}/v1/models?limit=100`, { "x-api-key": env("ANTHROPIC_API_KEY"), "anthropic-version": "2023-06-01" });
      return (d.data ?? []).map((m) => m.id);
    }
    const key = id === "openai" ? env("OPENAI_API_KEY") : env("LOCAL_LLM_API_KEY");
    const d = await getJson<Listing>(`${b}/models`, key ? { Authorization: `Bearer ${key}` } : {});
    return (d.data ?? []).map((m) => m.id).filter((n) => id === "local" || !SKIP.test(n));
  } catch { return []; }
}

const cache = new Map<ProviderId, { at: number; models: string[] }>();
const csv = (v: string) => v.split(",").map((x) => x.trim()).filter(Boolean);

/** Models a user may pick. An explicit *_MODELS list is an exact allowlist (use it on public sites to control cost). Otherwise: the provider's live list, else suggestions. */
export async function modelsFor(id: ProviderId): Promise<string[]> {
  const allow = csv(env(ENV_ALLOW[id]));
  if (allow.length) return allow;
  const hit = cache.get(id);
  let live = hit && Date.now() - hit.at < 10 * 60_000 ? hit.models : null;
  if (!live) { live = await fetchLive(id); if (live.length) cache.set(id, { at: Date.now(), models: live }); }
  const preferred = [env(ENV_DEFAULT[id]), ...SUGGESTED[id]].filter(Boolean);
  if (live.length) return [...preferred.filter((m) => live!.includes(m)), ...live.filter((m) => !preferred.includes(m))];
  return Array.from(new Set(preferred));
}

export async function getProviders(): Promise<ProviderInfo[]> {
  return Promise.all(PROVIDER_IDS.map(async (id) => ({ id, label: LABEL[id], configured: isConfigured(id), hint: HINT[id], models: isConfigured(id) ? await modelsFor(id) : [] })));
}

export class ProviderHttpError extends Error { constructor(public status: number) { super(`provider returned HTTP ${status}`); } }
export class ProviderTimeoutError extends Error { constructor() { super("provider timed out"); } }

const timeoutMs = () => Number(env("CHAT_TIMEOUT_MS")) || 90_000;
const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

/** One retry only for temporary overload (503 or Anthropic's 529). Never retries timeouts or quota errors, so it cannot burn extra quota. */
async function postJson<T>(url: string, headers: Record<string, string>, body: unknown): Promise<T> {
  for (let attempt = 0; ; attempt++) {
    let res: Response;
    try {
      res = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json", ...headers }, body: JSON.stringify(body), signal: AbortSignal.timeout(timeoutMs()) });
    } catch (e) {
      if (e instanceof Error && (e.name === "TimeoutError" || e.name === "AbortError")) throw new ProviderTimeoutError();
      throw e;
    }
    if (res.ok) return (await res.json()) as T;
    if (attempt === 0 && (res.status === 503 || res.status === 529)) { await sleep(1500); continue; }
    throw new ProviderHttpError(res.status);
  }
}

/** Plain-language message for the person using the assistant. Details stay in the server log. */
export function describeProviderError(provider: ProviderId, e: unknown): { message: string; status: number } {
  const name = LABEL[provider];
  if (e instanceof ProviderTimeoutError) return { message: `The model took too long to answer (over ${Math.round(timeoutMs() / 1000)} seconds). Try a faster model from the list, for example a "flash" model.`, status: 504 };
  if (e instanceof ProviderHttpError) {
    if (e.status === 503 || e.status === 529) return { message: `${name} says this model is overloaded right now. This is on the provider's side, not your setup. Wait a minute and try again, or pick a different model.`, status: 503 };
    if (e.status === 429) return { message: `You have reached ${name}'s quota or rate limit for this model. Wait a while, or pick a different model.`, status: 429 };
    if (e.status === 401 || e.status === 403) return { message: `${name} rejected the API key. Check the key in .env.local and that it is allowed to use this model.`, status: 502 };
    if (e.status === 404) return { message: `${name} does not recognise this model name for your key. Pick another model from the list.`, status: 502 };
    if (e.status === 400) return { message: `${name} rejected the request. Try a different model.`, status: 502 };
    return { message: `${name} returned an error (HTTP ${e.status}). Try again or pick a different model.`, status: 502 };
  }
  return { message: "The provider request failed. Check the server settings and try again.", status: 502 };
}
type OpenAiReply = { choices?: { message?: { content?: string } }[] };
type GeminiReply = { candidates?: { content?: { parts?: { text?: string }[] } }[] };
type AnthropicReply = { content?: { text?: string }[] };

export class ModelError extends Error {}

/** `model` must be one of the allowed models for the provider; anything else is rejected, never passed through. */
export async function complete(provider: ProviderId, msgs: Msg[], system: string, model?: string): Promise<{ reply: string; model: string }> {
  const allowed = await modelsFor(provider);
  const chosen = model ? model : allowed[0];
  if (!chosen || !allowed.includes(chosen)) throw new ModelError("That model is not available for this provider.");
  const b = base(provider);
  let reply = "";
  if (provider === "gemini") {
    const d = await postJson<GeminiReply>(`${b}/v1beta/models/${encodeURIComponent(chosen)}:generateContent`, { "x-goog-api-key": env("GEMINI_API_KEY") },
      { systemInstruction: { parts: [{ text: system }] }, contents: msgs.map((m) => ({ role: m.role === "assistant" ? "model" : "user", parts: [{ text: m.content }] })) });
    reply = (d.candidates?.[0]?.content?.parts ?? []).map((p) => p.text ?? "").join("");
  } else if (provider === "anthropic") {
    const d = await postJson<AnthropicReply>(`${b}/v1/messages`, { "x-api-key": env("ANTHROPIC_API_KEY"), "anthropic-version": "2023-06-01" }, { model: chosen, max_tokens: 2000, system, messages: msgs });
    reply = (d.content ?? []).map((x) => x.text ?? "").join("");
  } else {
    const key = provider === "openai" ? env("OPENAI_API_KEY") : env("LOCAL_LLM_API_KEY");
    const d = await postJson<OpenAiReply>(`${b}/chat/completions`, key ? { Authorization: `Bearer ${key}` } : {}, { model: chosen, messages: [{ role: "system", content: system }, ...msgs] });
    reply = String(d.choices?.[0]?.message?.content ?? "");
  }
  return { reply, model: chosen };
}
