import { NextRequest, NextResponse } from "next/server";
import { complete, describeProviderError, getProviders, ModelError, PROVIDER_IDS, isConfigured, type Msg, type ProviderId } from "@/lib/providers";
import { DOMAINS, buildSystemPrompt, matchDomains } from "@/lib/domains";

export const runtime = "nodejs";
const MAX_MSGS = 20, MAX_CHARS = 4000, LIMIT = 10, WINDOW_MS = 60_000;
const hits = new Map<string, number[]>(); // in-memory limiter: fine for one instance; use a shared store in production

function limited(ip: string): boolean {
  const now = Date.now();
  const recent = (hits.get(ip) ?? []).filter((t) => now - t < WINDOW_MS);
  recent.push(now); hits.set(ip, recent);
  return recent.length > LIMIT;
}

export async function GET() {
  return NextResponse.json({ providers: await getProviders() }); // names, availability and model ids only; never keys
}

export async function POST(req: NextRequest) {
  const ip = req.headers.get("x-forwarded-for")?.split(",")[0]?.trim() || "local";
  if (limited(ip)) return NextResponse.json({ error: "Too many requests. Please wait a minute." }, { status: 429 });
  let body: { messages?: Msg[]; provider?: string; model?: string; domain?: string };
  try { body = await req.json(); } catch { return NextResponse.json({ error: "Invalid JSON." }, { status: 400 }); }
  const msgs = body.messages;
  const valid = Array.isArray(msgs) && msgs.length > 0 && msgs.length <= MAX_MSGS && msgs[msgs.length - 1].role === "user" &&
    msgs.every((m) => (m.role === "user" || m.role === "assistant") && typeof m.content === "string" && m.content.length > 0 && m.content.length <= MAX_CHARS);
  if (!valid) return NextResponse.json({ error: `Send 1 to ${MAX_MSGS} messages, each up to ${MAX_CHARS} characters, ending with a user message.` }, { status: 400 });
  const configured = PROVIDER_IDS.filter(isConfigured);
  if (configured.length === 0) return NextResponse.json({ error: "No AI provider is configured on the server. See .env.example." }, { status: 503 });
  if (body.provider && !PROVIDER_IDS.includes(body.provider as ProviderId)) return NextResponse.json({ error: "Unknown provider." }, { status: 400 });
  if (body.provider && !isConfigured(body.provider as ProviderId)) return NextResponse.json({ error: "That provider has no API key on the server. Choose a model from a configured provider, or add its key to .env.local." }, { status: 400 });
  const provider = (body.provider as ProviderId | undefined) ?? configured[0];
  try {
    const forced = DOMAINS.some((d) => d.id === body.domain) ? body.domain : undefined;
    const system = buildSystemPrompt(matchDomains(msgs.map((m) => m.content).join(" "), forced));
    const out = await complete(provider, msgs, system, typeof body.model === "string" ? body.model : undefined);
    if (!out.reply) return NextResponse.json({ error: "The provider returned an empty answer." }, { status: 502 });
    return NextResponse.json({ reply: out.reply, provider, model: out.model });
  } catch (e) {
    if (e instanceof ModelError) return NextResponse.json({ error: e.message }, { status: 400 });
    console.error("chat provider error:", provider, e instanceof Error ? e.message : "unknown");
    const d = describeProviderError(provider, e);
    return NextResponse.json({ error: d.message }, { status: d.status });
  }
}
