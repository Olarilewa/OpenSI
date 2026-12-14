"use client";
import { useState } from "react";
const TYPES = ["Organization / company", "Individual developer", "Small startup", "University / research group", "Government / public body", "Other"];
const EVALS = ["Factual reliability", "Safety & security testing (red teaming)", "Bias & multilingual performance", "Authority & accountability (AI Principal)", "Over-reliance & human-AI interaction", "Not sure yet"];
const f = "mt-1 w-full rounded-sm border border-stone bg-ivory p-2";

export default function ServiceRequestForm() {
  const [msg, setMsg] = useState<{ ok: boolean; t: string } | null>(null);
  const [busy, setBusy] = useState(false);
  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault(); const form = e.currentTarget; setBusy(true); setMsg(null);
    const fd = new FormData(form);
    const body: Record<string, unknown> = { evaluation_types: fd.getAll("evaluation_types"), authorized: fd.get("authorized") === "on", consent: fd.get("consent") === "on" };
    fd.forEach((v, k) => { if (!["evaluation_types", "authorized", "consent"].includes(k) && String(v).trim()) body[k] = String(v); });
    try {
      const res = await fetch("/api/service-requests", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
      const j = await res.json();
      if (!res.ok) throw new Error(j.error || "Submission failed");
      setMsg({ ok: true, t: `Thank you. Your request (#${j.id}) has reached the OpenSI team. We will reply by email to discuss scope. Nothing has been tested yet and no commitment has been made on either side.` });
      form.reset();
    } catch (err) { setMsg({ ok: false, t: err instanceof Error ? err.message : "Submission failed" }); }
    finally { setBusy(false); }
  }
  return (
    <form onSubmit={submit} className="grid gap-4 sm:grid-cols-2">
      <label className="text-sm">Your name<input name="name" required minLength={2} autoComplete="name" className={f} /></label>
      <label className="text-sm">Email<input name="email" type="email" required autoComplete="email" className={f} /></label>
      <label className="text-sm">Organization (optional)<input name="organization" autoComplete="organization" className={f} /></label>
      <label className="text-sm">I am a<select name="requester_type" className={f}>{TYPES.map((t) => <option key={t}>{t}</option>)}</select></label>
      <label className="text-sm sm:col-span-2">The AI system (what it is, what it runs on, who uses it)<textarea name="system_description" required minLength={20} rows={3} className={f} /></label>
      <label className="text-sm sm:col-span-2">What decisions or advice it gives, and what happens if it is wrong<textarea name="use_case" required minLength={20} rows={3} className={f} /></label>
      <fieldset className="sm:col-span-2"><legend className="text-sm">What would you like checked? (choose at least one)</legend>
        <div className="mt-2 grid gap-1 sm:grid-cols-2">{EVALS.map((t) => <label key={t} className="flex items-start gap-2 text-sm"><input type="checkbox" name="evaluation_types" value={t} className="mt-1 accent-rust" />{t}</label>)}</div>
      </fieldset>
      <label className="text-sm">Timeline (optional)<input name="timeline" placeholder="e.g. before our launch in March" className={f} /></label>
      <label className="text-sm">Budget range (optional)<input name="budget_range" className={f} /></label>
      <label className="flex items-start gap-2 text-sm sm:col-span-2"><input type="checkbox" name="authorized" required className="mt-1 accent-rust" />I own this system or am authorized to have it tested.</label>
      <label className="flex items-start gap-2 text-sm sm:col-span-2"><input type="checkbox" name="consent" required className="mt-1 accent-rust" />OpenSI may contact me about this request. I understand the details I enter are used to respond to it.</label>
      <p className="text-xs text-ink/60 sm:col-span-2">Do not include secrets, API keys, personal data about other people, or confidential material here. We will agree how to share access safely later.</p>
      <input name="website" tabIndex={-1} autoComplete="off" aria-hidden="true" className="absolute -left-[9999px] h-0 w-0 opacity-0" />
      <button disabled={busy} className="rounded-sm bg-ink px-5 py-3 text-sm font-medium text-ivory disabled:opacity-50 sm:col-span-2" type="submit">{busy ? "Sending…" : "Send request to the OpenSI team"}</button>
      {msg && <p role="status" className={`text-sm sm:col-span-2 ${msg.ok ? "" : "text-rust"}`}>{msg.t}</p>}
    </form>
  );
}
