"use client";
import { useState } from "react";
import { CASES } from "@/lib/content";
const FILTERS = ["All", "Healthcare", "Bias", "Hallucination", "Over-reliance", "Security", "Governance"];
export default function Atlas() {
  const [f, setF] = useState("All"), [sel, setSel] = useState(0);
  const years = Array.from(new Set(CASES.map((c) => c.year))).sort();
  const hit = (t: string) => f === "All" || t.toLowerCase().includes(f.toLowerCase()) || (f === "Bias" && t.includes("iscrimination"));
  const c = CASES[sel];
  return (
    <div>
      <div className="flex flex-wrap gap-2">{FILTERS.map((x) => <button key={x} onClick={() => setF(x)} className={`rounded-sm border px-3 py-1 text-xs ${f === x ? "border-ink bg-ink text-ivory" : "border-ink/30 hover:bg-stone"}`}>{x}</button>)}</div>
      <div className="mt-6 grid grid-flow-col auto-cols-fr gap-px border-b border-ink/40 pb-3">
        {years.map((y) => (
          <div key={y} className="flex flex-col items-center gap-2">
            <div className="flex min-h-[72px] flex-col-reverse items-center gap-2">
              {CASES.map((cs, i) => cs.year === y && (
                <button key={i} onClick={() => setSel(i)} aria-label={cs.title} aria-pressed={sel === i}
                  className={`h-4 w-4 rounded-full border-2 transition ${hit(cs.tag) ? "border-rust" : "border-ink/15 opacity-40"} ${sel === i ? "bg-rust" : "bg-ivory hover:bg-rust/40"}`} />
              ))}
            </div>
            <span className="font-mono text-xs text-ink/60">{y}</span>
          </div>
        ))}
      </div>
      <article className="mt-6 max-w-2xl">
        <p className="font-mono text-xs uppercase tracking-wide text-rust">{c.year} · {c.tag}</p>
        <h3 className="mt-2 font-serif text-2xl">{c.title}</h3>
        <p className="mt-2 text-ink/80">{c.body}</p>
        <p className="mt-3 font-mono text-xs text-ink/50">Source: {c.source}. Publicly documented; not an OpenSI finding. Check primary sources.</p>
      </article>
    </div>
  );
}
