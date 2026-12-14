"use client";
import Link from "next/link";
import { useState } from "react";
import { DOMAINS } from "@/lib/domains";

export default function Compass() {
  const [id, setId] = useState("gov");
  const d = DOMAINS.find((x) => x.id === id) ?? DOMAINS[0];
  return (
    <div>
      <div role="tablist" aria-label="Domains" className="flex flex-wrap gap-2">
        {DOMAINS.map((x) => <button key={x.id} role="tab" aria-selected={x.id === id} onClick={() => setId(x.id)}
          className={`rounded-sm border px-3 py-2 text-sm ${x.id === id ? "border-sand bg-sand text-ink" : "border-graphite text-stone/80 hover:border-mist"}`}>{x.label}</button>)}
      </div>
      <div className="mt-8 grid gap-8 md:grid-cols-[1fr_1fr]">
        <div>
          <p className="font-serif text-2xl font-light leading-snug">{d.stakes}</p>
          <h3 className="mt-6 font-mono text-xs uppercase tracking-widest text-rust">Red lines</h3>
          <ul className="mt-2 space-y-2 text-stone/90">{d.redLines.map((r) => <li key={r} className="border-l-2 border-rust pl-3">{r}</li>)}</ul>
        </div>
        <div>
          <h3 className="font-mono text-xs uppercase tracking-widest text-sand">How it fails</h3>
          <ul className="mt-2 list-disc space-y-1 pl-5 text-stone/80">{d.harms.map((r) => <li key={r}>{r}</li>)}</ul>
          <h3 className="mt-6 font-mono text-xs uppercase tracking-widest text-sand">What to put in place</h3>
          <ul className="mt-2 list-disc space-y-1 pl-5 text-stone/80">{d.controls.slice(0, 4).map((r) => <li key={r}>{r}</li>)}</ul>
        </div>
      </div>
      <Link href={`/assistant?domain=${d.id}`} className="mt-8 inline-block rounded-sm bg-ivory px-5 py-3 text-sm font-medium text-ink hover:bg-sand">Get a full safe-build plan for this →</Link>
      <p className="mt-3 text-xs text-mist">Engineering and risk guidance, not legal or professional advice. Verify current law and standards for your jurisdiction.</p>
    </div>
  );
}
