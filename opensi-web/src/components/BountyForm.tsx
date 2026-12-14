"use client";
import { useState } from "react";
const f = "mt-1 w-full rounded-sm border border-stone bg-ivory p-2";
export default function BountyForm() {
  const [msg, setMsg] = useState<{ ok: boolean; t: string } | null>(null);
  async function go(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault(); const form = e.currentTarget; const d: Record<string, string> = {};
    new FormData(form).forEach((v, k) => { if (String(v).trim()) d[k] = String(v); });
    const res = await fetch("/api/bounty", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(d) });
    const j = await res.json();
    if (res.ok) { setMsg({ ok: true, t: "Thank you. A reviewer will check it; accepted flaws are credited publicly and recorded in the corrections log." }); form.reset(); }
    else setMsg({ ok: false, t: j.error || "Submission failed" });
  }
  return (
    <form onSubmit={go} className="max-w-2xl space-y-3">
      <label className="block text-sm">What is wrong with our method, data or a finding?<textarea name="description" required minLength={20} rows={4} className={f} /></label>
      <label className="block text-sm">Assessment number, if any<input name="assessment_id" inputMode="numeric" className={f} /></label>
      <label className="block text-sm">Name to credit (optional)<input name="credit_name" maxLength={100} className={f} /></label>
      <button className="rounded-sm bg-ink px-5 py-3 text-sm font-medium text-ivory" type="submit">Report a flaw</button>
      {msg && <p role="status" className={`text-sm ${msg.ok ? "" : "text-rust"}`}>{msg.t}</p>}
    </form>
  );
}
