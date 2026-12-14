import Link from "next/link";
import Shell, { Note, Offline } from "@/components/Shell";
import { get, type RunSummary } from "@/lib/api";
export const dynamic = "force-dynamic";
export const metadata = { title: "Reports · OpenSI" };
const pct = (x: number) => `${Math.round(x * 100)}%`;
export default async function Reports() {
  const r = await get<RunSummary[]>("/public/runs");
  return (
    <Shell title="Reports" lead="Published evaluation reports, with methods, intervals and limits. Nothing here is a safety certification.">
      {!r.ok ? <Offline /> : r.data.length === 0 ? <Note>No reports have been published yet. Runs are private until their owner publishes them.</Note> : (
        <div className="space-y-3">{r.data.map((x) => (
          <Link key={x.id} href={`/reports/${x.id}`} className="block rounded-sm border border-stone p-5 hover:bg-stone/50">
            <p className="font-mono text-xs text-rust">{x.synthetic ? "Pipeline test · synthetic" : x.draft ? "Draft benchmark" : "Evaluation"} · {x.benchmark_version}</p>
            <h2 className="mt-1 font-serif text-xl">{x.system_name} <span className="text-ink/50">· {x.task}</span></h2>
            <p className="mt-1 text-sm text-ink/70">{pct(x.accuracy)} correct ({x.correct}/{x.n}), 95% interval {pct(x.ci95[0])} to {pct(x.ci95[1])} · {x.model}</p>
          </Link>))}</div>)}
    </Shell>
  );
}
