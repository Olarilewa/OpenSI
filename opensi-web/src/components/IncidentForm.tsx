"use client";
import { useState } from "react";
const CATS = ["Hallucination", "Discriminatory output", "Healthcare-related failure", "Financial misinformation", "Privacy violation", "Security vulnerability", "AI-enabled manipulation", "Over-reliance / automation failure", "Harmful autonomous action", "Misuse / unintended consequence"];
const f = "mt-1 w-full rounded-sm border border-stone bg-ivory p-2";
const TEXT: [string, string, boolean][] = [["title", "Incident title", true], ["system_name", "AI system or model involved", true], ["system_version", "Version, if known", false], ["occurred_on", "Date", false], ["location", "Location", false], ["deployment", "Deployment environment", false], ["affected_population", "Affected population", false]];
export default function IncidentForm() {
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const [busy, setBusy] = useState(false);
  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault(); setBusy(true); setMsg(null);
    const d: Record<string, string> = {}; new FormData(e.currentTarget).forEach((v, k) => { if (String(v).trim()) d[k] = String(v); });
    try {
      const res = await fetch("/api/incidents", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(d) });
      const j = await res.json();
      if (!res.ok) throw new Error(j.error || "Submission failed");
      setMsg({ ok: true, text: `Received as report #${j.id}. It is not public. Reviewers will check the evidence and record a status with reasons before anything is published.` });
      e.currentTarget.reset();
    } catch (err) { setMsg({ ok: false, text: err instanceof Error ? err.message : "Submission failed" }); }
    finally { setBusy(false); }
  }
  return (
    <form onSubmit={submit} className="grid gap-3 sm:grid-cols-2">
      <p className="border-l-4 border-rust bg-stone/60 p-3 text-sm sm:col-span-2">Do not include personal information about anyone, or step-by-step exploit details. Evidence you describe stays with reviewers and is never shown publicly.</p>
      {TEXT.map(([n, l, r]) => <label key={n} className="text-sm">{l}<input name={n} required={r} className={f} /></label>)}
      <label className="text-sm">Failure category<select name="category" className={f}>{CATS.map((c) => <option key={c}>{c}</option>)}</select></label>
      <label className="text-sm">Severity<select name="severity" className={f}>{["Low", "Moderate", "High", "Critical"].map((c) => <option key={c}>{c}</option>)}</select></label>
      <label className="text-sm sm:col-span-2">What happened (20+ characters)<textarea name="description" required minLength={20} rows={4} className={f} /></label>
      <label className="text-sm sm:col-span-2">Supporting evidence (required; what you have, not the files themselves)<textarea name="evidence" required minLength={10} rows={2} className={f} /></label>
      <label className="text-sm sm:col-span-2">Source links (one per line, full https:// URLs)<textarea name="source_refs" rows={2} className={f} /></label>
      <label className="text-sm">Reproducibility<select name="reproducibility" className={f}>{["Unknown", "Reproduced", "Not reproducible"].map((c) => <option key={c}>{c}</option>)}</select></label>
      <label className="text-sm">Mitigation status<select name="mitigation" className={f}>{["Unknown", "None", "In progress", "Resolved"].map((c) => <option key={c}>{c}</option>)}</select></label>
      <input name="website" tabIndex={-1} autoComplete="off" aria-hidden="true" className="absolute -left-[9999px] h-0 w-0 opacity-0" />
      <button disabled={busy} className="rounded-sm bg-ink px-5 py-3 text-sm font-medium text-ivory disabled:opacity-50 sm:col-span-2" type="submit">{busy ? "Submitting…" : "Submit for review"}</button>
      {msg && <p role="status" className={`text-sm sm:col-span-2 ${msg.ok ? "" : "text-rust"}`}>{msg.text}</p>}
    </form>
  );
}
