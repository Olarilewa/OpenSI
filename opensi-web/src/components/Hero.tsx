"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { wilson } from "@/lib/stats";

const N = 80, P = 0.78, COLS = 16;
function make(): boolean[] { let a = 123456789; const r = () => { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; return Array.from({ length: N }, () => r() < P); }
const OUT = make();
const pct = (x: number) => Math.round(x * 100);

export default function Hero() {
  const [n, setN] = useState(0);
  useEffect(() => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) { setN(N); return; }
    const t = setInterval(() => setN((x) => (x >= N + 14 ? 0 : x + 1)), 240);
    return () => clearInterval(t);
  }, []);
  const shown = Math.min(n, N), k = OUT.slice(0, shown).filter(Boolean).length, [lo, hi] = wilson(k, shown);
  const X = (v: number) => v * 320;
  return (
    <section className="bg-ink text-ivory">
      <div className="mx-auto grid max-w-6xl items-center gap-14 px-6 pb-24 pt-20 md:grid-cols-[1.15fr_1fr]">
        <div>
          <p className="font-mono text-xs uppercase tracking-[0.25em] text-sand">OpenSI · Open Safety Intelligence</p>
          <h1 className="mt-6 font-serif text-5xl font-light leading-[1.02] md:text-7xl">A score without its uncertainty is a <em className="text-sand">claim</em>, not evidence.</h1>
          <p className="mt-7 max-w-xl text-lg font-light text-stone/75">Independent, open evaluation of AI systems: reproducible tests, documented failures, and honest limits, built first for the languages and settings the world’s AI is least tested in.</p>
          <div className="mt-9 flex flex-wrap gap-3">
            <Link href="/assistant" className="rounded-sm bg-ivory px-5 py-3 text-sm font-medium text-ink hover:bg-sand">Build AI more safely</Link>
            <Link href="/reports" className="rounded-sm border border-mist px-5 py-3 text-sm font-medium hover:border-sand hover:text-sand">Read evaluations</Link>
          </div>
        </div>
        <figure>
          <div className="rounded-sm border border-graphite bg-graphite/40 p-5">
            <div className="mb-3 flex justify-between font-mono text-[11px] uppercase tracking-widest text-mist"><span>Test ledger</span><span>n = {shown}</span></div>
            <svg viewBox="0 0 320 196" className="w-full" role="img" aria-label="Animated simulation: test cases accumulate and the uncertainty interval narrows">
              {OUT.map((ok, i) => i < shown
                ? <rect key={i} x={(i % COLS) * 20} y={Math.floor(i / COLS) * 20} width="16" height="16" className={ok ? "fill-sand" : "fill-rust"} />
                : <rect key={i} x={(i % COLS) * 20 + 0.5} y={Math.floor(i / COLS) * 20 + 0.5} width="15" height="15" fill="none" className="stroke-graphite" />)}
              <line x1="0" x2="320" y1="150" y2="150" className="stroke-mist" strokeWidth="0.5" />
              {[0, 25, 50, 75, 100].map((t) => <g key={t}><line x1={X(t / 100)} x2={X(t / 100)} y1="146" y2="154" className="stroke-mist" strokeWidth="0.5" /><text x={X(t / 100)} y="170" textAnchor={t === 0 ? "start" : t === 100 ? "end" : "middle"} className="fill-mist" fontSize="9" fontFamily="monospace">{t}%</text></g>)}
              {shown > 0 && <g><rect x={X(lo)} y="143" width={Math.max(2, X(hi) - X(lo))} height="14" className="fill-ivory/20 stroke-sand" /><circle cx={X(k / shown)} cy="150" r="4" className="fill-ivory" /></g>}
            </svg>
            <p className="mt-2 font-mono text-xs text-sand">{shown > 0 ? `${pct(k / shown)}% correct · 95% interval ${pct(lo)}–${pct(hi)}%` : "waiting for the first test case…"}</p>
          </div>
          <figcaption className="mt-3 text-xs text-mist">Simulated illustration, not a real model. With few test cases the interval is wide: a result can look excellent and prove almost nothing.</figcaption>
        </figure>
      </div>
    </section>
  );
}
