"use client";
import { useState } from "react";
import { wilson } from "@/lib/stats";
const nFrom = (pos: number) => Math.round(4 * Math.pow(100, pos / 100));
const PRESETS: [string, number][] = [["4 cases (our smoke test)", 4], ["33 cases (our draft set)", 33], ["400 cases", 400]];
const posFrom = (n: number) => (Math.log(n / 4) / Math.log(100)) * 100;

export default function IntervalLab() {
  const [pos, setPos] = useState(posFrom(33)), [acc, setAcc] = useState(90);
  const n = nFrom(pos), k = Math.round((acc / 100) * n), [lo, hi] = wilson(k, n);
  const L = Math.round(lo * 100), H = Math.round(hi * 100);
  return (
    <div className="grid gap-10 md:grid-cols-2">
      <div>
        <div className="flex flex-wrap gap-2">{PRESETS.map(([t, v]) => <button key={t} onClick={() => setPos(posFrom(v))} className="rounded-sm border border-ink/30 px-3 py-1 text-xs hover:bg-stone">{t}</button>)}</div>
        <label className="mt-6 block text-sm">Test cases: <b className="font-mono">{n}</b>
          <input type="range" min={0} max={100} step={1} value={pos} onChange={(e) => setPos(Number(e.target.value))} className="mt-2 w-full accent-rust" /></label>
        <label className="mt-5 block text-sm">Observed accuracy: <b className="font-mono">{acc}%</b>
          <input type="range" min={0} max={100} value={acc} onChange={(e) => setAcc(Number(e.target.value))} className="mt-2 w-full accent-rust" /></label>
      </div>
      <div>
        <svg viewBox="0 0 320 70" className="w-full" role="img" aria-label={`Interval from ${L}% to ${H}%`}>
          <line x1="0" x2="320" y1="35" y2="35" stroke="currentColor" strokeWidth="0.6" opacity="0.4" />
          {[0, 25, 50, 75, 100].map((t) => <text key={t} x={(t / 100) * 320} y="64" textAnchor={t === 0 ? "start" : t === 100 ? "end" : "middle"} fontSize="9" fontFamily="monospace" fill="currentColor" opacity="0.6">{t}%</text>)}
          <rect x={lo * 320} y="22" width={Math.max(2, (hi - lo) * 320)} height="26" className="fill-rust/20 stroke-rust" />
          <circle cx={(k / n) * 320} cy="35" r="5" className="fill-ink" />
        </svg>
        <p className="mt-3 text-lg">With <b>{n}</b> test cases and <b>{k}</b> correct, the true accuracy could plausibly be anywhere from <b className="text-rust">{L}%</b> to <b className="text-rust">{H}%</b>.</p>
        <p className="mt-2 text-sm text-ink/70">Wilson 95% interval, computed live. More cases narrow it slowly: this is why every OpenSI report shows the interval and flags small samples.</p>
      </div>
    </div>
  );
}
