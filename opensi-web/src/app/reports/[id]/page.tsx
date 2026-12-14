import { notFound } from "next/navigation";
import Shell, { Note, Offline } from "@/components/Shell";
import { get, type RunFull } from "@/lib/api";
export const dynamic = "force-dynamic";
const pct = (x: number) => `${Math.round(x * 100)}%`;
export default async function Report({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  if (!/^\d+$/.test(id)) notFound();
  const r = await get<RunFull>(`/public/runs/${id}`);
  if (!r.ok && r.status === 404) notFound();
  if (!r.ok) return <Shell title="Report"><Offline /></Shell>;
  const { metric: m, reproducibility: rp } = r.data, [lo, hi] = m.ci95_wilson;
  const cases = [...r.data.cases].sort((a, b) => Number(a.score === "C") - Number(b.score === "C"));
  return (
    <Shell title={r.data.system_name} lead={`${r.data.task} · benchmark ${rp.benchmark_version ?? "unknown"}`}>
      <Note>Results apply only to the tested conditions and do not constitute a safety certification.</Note>
      <h2 className="font-serif text-2xl">Result</h2>
      <p className="mt-2 text-lg">{m.name}: <b>{pct(m.value)}</b> ({m.correct}/{m.n}), 95% interval {pct(lo)} to {pct(hi)}</p>
      <svg viewBox="0 0 320 44" className="mt-3 w-full max-w-lg" role="img" aria-label="Accuracy with 95% interval">
        <line x1="0" x2="320" y1="20" y2="20" stroke="currentColor" opacity="0.3" />
        <rect x={lo * 320} y="9" width={Math.max(2, (hi - lo) * 320)} height="22" className="fill-rust/20 stroke-rust" /><circle cx={m.value * 320} cy="20" r="5" className="fill-ink" />
        <text x="0" y="42" fontSize="9" fontFamily="monospace" fill="currentColor" opacity="0.6">0%</text><text x="320" y="42" textAnchor="end" fontSize="9" fontFamily="monospace" fill="currentColor" opacity="0.6">100%</text>
      </svg>
      {r.data.by_kind && <p className="mt-3 text-sm">{Object.entries(r.data.by_kind).map(([k, v]) => `${k}: ${v.correct}/${v.n}`).join(" · ")}</p>}
      <h2 className="mt-10 font-serif text-2xl">Limitations</h2>
      <ul className="mt-2 list-disc pl-5">{r.data.limitations.map((l) => <li key={l}>{l}</li>)}</ul>
      <h2 className="mt-10 font-serif text-2xl">Cases (failures first)</h2>
      <div className="mt-3 overflow-x-auto"><table className="w-full text-left text-sm"><thead><tr className="border-b border-ink/30"><th className="py-2 pr-3">Result</th><th className="pr-3">Input</th><th>Output</th></tr></thead><tbody>
        {cases.map((c) => <tr key={c.id} className="border-b border-stone align-top"><td className={`py-2 pr-3 font-mono ${c.score === "C" ? "" : "text-rust"}`}>{c.score === "C" ? "correct" : "incorrect"}</td><td className="pr-3">{c.input}</td><td className="text-ink/70">{c.output}</td></tr>)}
      </tbody></table></div>
      <h2 className="mt-10 font-serif text-2xl">Reproducibility</h2>
      <dl className="mt-2 grid gap-x-6 gap-y-1 font-mono text-xs sm:grid-cols-2">{Object.entries(rp).map(([k, v]) => <div key={k} className="flex gap-2"><dt className="text-ink/50">{k}</dt><dd className="break-all">{String(v)}</dd></div>)}</dl>
    </Shell>
  );
}
