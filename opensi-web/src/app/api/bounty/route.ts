import { NextRequest, NextResponse } from "next/server";
import { backendBase } from "@/lib/api";
export const runtime = "nodejs";
const hits = new Map<string, number[]>();
export async function POST(req: NextRequest) {
  const ip = req.headers.get("x-forwarded-for")?.split(",")[0]?.trim() || "local", now = Date.now();
  const r = (hits.get(ip) ?? []).filter((t) => now - t < 10 * 60_000); r.push(now); hits.set(ip, r);
  if (r.length > 5) return NextResponse.json({ error: "Too many submissions. Please try again later." }, { status: 429 });
  const token = process.env.AISAFETY_API_TOKEN;
  if (!token) return NextResponse.json({ error: "Submissions are not enabled on this server." }, { status: 503 });
  let b: { description?: string; credit_name?: string; assessment_id?: string };
  try { b = await req.json(); } catch { return NextResponse.json({ error: "Invalid request." }, { status: 400 }); }
  const body = { description: b.description, credit_name: b.credit_name || undefined, assessment_id: b.assessment_id && /^\d+$/.test(b.assessment_id) ? Number(b.assessment_id) : undefined };
  try {
    const res = await fetch(`${backendBase}/bounty`, { method: "POST", headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` }, body: JSON.stringify(body), signal: AbortSignal.timeout(10_000) });
    if (res.status === 422) return NextResponse.json({ error: "Please describe the flaw in at least 20 characters." }, { status: 422 });
    if (!res.ok) return NextResponse.json({ error: "Could not submit right now." }, { status: 502 });
    return NextResponse.json({ ok: true });
  } catch { return NextResponse.json({ error: "The service is not reachable." }, { status: 502 }); }
}
