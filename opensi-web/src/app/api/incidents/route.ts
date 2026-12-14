import { NextRequest, NextResponse } from "next/server";
import { backendBase } from "@/lib/api";

export const runtime = "nodejs";
const hits = new Map<string, number[]>();
function limited(ip: string): boolean {
  const now = Date.now(), r = (hits.get(ip) ?? []).filter((t) => now - t < 10 * 60_000);
  r.push(now); hits.set(ip, r); return r.length > 5;
}

export async function POST(req: NextRequest) {
  const ip = req.headers.get("x-forwarded-for")?.split(",")[0]?.trim() || "local";
  if (limited(ip)) return NextResponse.json({ error: "Too many submissions. Please try again later." }, { status: 429 });
  const token = process.env.AISAFETY_API_TOKEN;
  if (!token) return NextResponse.json({ error: "Submissions are not enabled on this server." }, { status: 503 });
  let b: Record<string, unknown>;
  try { b = await req.json(); } catch { return NextResponse.json({ error: "Invalid request." }, { status: 400 }); }
  const refs = String(b.source_refs ?? "").split(/\s+/).filter(Boolean).slice(0, 10);
  const payload = { ...b, source_refs: refs };
  try {
    const res = await fetch(`${backendBase}/incidents`, { method: "POST", headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` }, body: JSON.stringify(payload), signal: AbortSignal.timeout(10_000) });
    if (res.status === 422) return NextResponse.json({ error: "Please check the form: the title needs 5+ characters, the description 20+, evidence 10+, and sources must be full http(s) links." }, { status: 422 });
    if (!res.ok) return NextResponse.json({ error: "Could not submit right now." }, { status: 502 });
    const d = (await res.json()) as { id: number };
    return NextResponse.json({ id: d.id, status: "submitted" });
  } catch { return NextResponse.json({ error: "The incident service is not reachable." }, { status: 502 }); }
}
