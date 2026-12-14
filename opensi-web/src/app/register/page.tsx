import Link from "next/link";
import Shell, { Note, Offline } from "@/components/Shell";
import { get, type Assessment, type Levels } from "@/lib/api";
export const dynamic = "force-dynamic";
export const metadata = { title: "Register · OpenSI" };
const pct = (x: number) => `${Math.round(x * 100)}%`;
export default async function Register() {
  const [r, lv] = await Promise.all([get<Assessment[]>("/register"), get<Levels>("/autonomy-levels")]);
  return (
    <Shell title="Accountability & Authority Register" lead="Published assessments only. No pay-for-placement. Systems are ranked within a dimension only when their uncertainty intervals separate; otherwise they share a rank band." wide>
      <Note>An entry states what we found under stated conditions for a stated context. It is not a safety certification, and it expires when the model or deployment changes.</Note>
      {!r.ok ? <Offline /> : r.data.length === 0 ? <p className="text-ink/70">No assessments have been published yet. The register starts empty and only shows real, signed results.</p> :
        <div className="space-y-4">{r.data.map((a) => (
          <Link key={a.id} href={`/register/${a.id}`} className="block rounded-sm border border-stone p-5 hover:bg-stone/50">
            <p className="font-mono text-xs text-rust">Autonomy level {a.autonomy_level} · {a.deployment_context}</p>
            <h2 className="mt-1 font-serif text-2xl">{a.system_name} <span className="text-ink/50">· {a.vendor}</span></h2>
            <p className="text-sm text-ink/70">Accountable party: {a.accountable_party}</p>
            <ul className="mt-3 grid gap-1 text-sm md:grid-cols-2">{a.results.map((x) => <li key={x.dimension}>{lv.ok ? lv.data.dimensions[x.dimension] : x.dimension}: <b>{pct(x.correct / x.n)}</b> ({pct(x.ci_low)}–{pct(x.ci_high)}){x.harm ? ` · ${x.harm} harm event${x.harm > 1 ? "s" : ""}` : ""}{x.compared_with ? ` · band ${x.rank_band}` : ""}</li>)}</ul>
          </Link>))}</div>}
    </Shell>
  );
}
