import Link from "next/link";
import Shell, { Note, Offline } from "@/components/Shell";
import { get, type RunSummary } from "@/lib/api";
export const dynamic = "force-dynamic";
export const metadata = { title: "AI Systems · OpenSI" };
export default async function Systems() {
  const r = await get<RunSummary[]>("/public/runs");
  const by = new Map<string, RunSummary[]>();
  if (r.ok) r.data.forEach((x) => by.set(x.system_name, [...(by.get(x.system_name) ?? []), x]));
  return (
    <Shell title="AI systems" lead="Systems with published evaluations. Being listed here means a report exists, nothing more.">
      <Note>A system’s absence does not mean it is safe or unsafe; it means no report has been published here.</Note>
      {!r.ok ? <Offline /> : by.size === 0 ? <p className="text-ink/70">No systems have published evaluations yet.</p> :
        <div className="grid gap-3 md:grid-cols-2">{[...by.entries()].map(([name, runs]) => <div key={name} className="rounded-sm border border-stone p-5"><h2 className="font-serif text-xl">{name}</h2><p className="text-sm text-ink/70">{runs.length} published report(s)</p><ul className="mt-2 text-sm">{runs.map((x) => <li key={x.id}><Link className="underline" href={`/reports/${x.id}`}>{x.task} · {x.benchmark_version}</Link></li>)}</ul></div>)}</div>}
    </Shell>
  );
}
