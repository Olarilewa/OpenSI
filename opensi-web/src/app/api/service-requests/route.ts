import { NextRequest, NextResponse } from "next/server";
import { backendBase } from "@/lib/api";

export const runtime = "nodejs";
const hits = new Map<string, number[]>();
function limited(ip: string): boolean {
  const now = Date.now(), r = (hits.get(ip) ?? []).filter((t) => now - t < 10 * 60_000);
  r.push(now); hits.set(ip, r); return r.length > 3;
}

/** Optional: notify the OpenSI team by email through Resend when RESEND_API_KEY and NOTIFY_TO are set. A failed email never fails the request: it is stored first. */
async function notify(b: Record<string, unknown>, id: number) {
  const key = process.env.RESEND_API_KEY, to = process.env.NOTIFY_TO;
  if (!key || !to) return;
  const types = Array.isArray(b.evaluation_types) ? (b.evaluation_types as string[]).join(", ") : "";
  const text = `New evaluation request #${id}\n\nFrom: ${b.name} <${b.email}>\nOrganization: ${b.organization ?? "-"}\nType: ${b.requester_type}\nWants: ${types}\nTimeline: ${b.timeline ?? "-"}  Budget: ${b.budget_range ?? "-"}\n\nSystem:\n${b.system_description}\n\nUse case:\n${b.use_case}\n\nTriage with: python -m aisafety.requests_cli show ${id}`;
  try {
    await fetch(process.env.RESEND_API_URL ?? "https://api.resend.com/emails", {
      method: "POST", headers: { Authorization: `Bearer ${key}`, "Content-Type": "application/json" }, signal: AbortSignal.timeout(8000),
      body: JSON.stringify({ from: process.env.RESEND_FROM ?? "OpenSI <onboarding@resend.dev>", to: to.split(",").map((x) => x.trim()), reply_to: String(b.email), subject: `OpenSI evaluation request #${id}`, text }),
    });
  } catch (e) { console.error("request email failed:", e instanceof Error ? e.message : "unknown"); }
}

export async function POST(req: NextRequest) {
  const ip = req.headers.get("x-forwarded-for")?.split(",")[0]?.trim() || "local";
  if (limited(ip)) return NextResponse.json({ error: "Too many requests from this address. Please try again later." }, { status: 429 });
  const token = process.env.AISAFETY_API_TOKEN;
  if (!token) return NextResponse.json({ error: "Requests are not enabled on this server." }, { status: 503 });
  let b: Record<string, unknown>;
  try { b = await req.json(); } catch { return NextResponse.json({ error: "Invalid request." }, { status: 400 }); }
  try {
    const res = await fetch(`${backendBase}/service-requests`, { method: "POST", headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` }, body: JSON.stringify(b), signal: AbortSignal.timeout(10_000) });
    if (res.status === 422) {
      const d = (await res.json().catch(() => ({}))) as { detail?: unknown };
      const msg = typeof d.detail === "string" ? d.detail : "Please check the form: a valid email, descriptions of at least 20 characters, and at least one kind of evaluation are required.";
      return NextResponse.json({ error: msg }, { status: 422 });
    }
    if (!res.ok) return NextResponse.json({ error: "Could not submit right now. Please try again later." }, { status: 502 });
    const out = (await res.json()) as { id: number };
    await notify(b, out.id);
    return NextResponse.json({ id: out.id });
  } catch { return NextResponse.json({ error: "The service is not reachable. Please try again later." }, { status: 502 }); }
}
