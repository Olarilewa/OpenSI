import { notFound } from "next/navigation";
import Shell, { Note, Offline } from "@/components/Shell";
import { get, type Assessment, type Levels } from "@/lib/api";
export const dynamic = "force-dynamic";
const pct = (x: number) => `${Math.round(x * 100)}%`;
export default async function Case({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  if (!/^\d+$/.test(id)) notFound();
  const [r, lv] = await Promise.all([get<Assessment>(`/register/${id}`), get<Levels>("/autonomy-levels")]);
  if (!r.ok && r.status === 404) notFound();
  if (!r.ok) return <Shell title="Assessment"><Offline /></Shell>;
  const a = r.data;
  return (
    <Shell title={a.system_name} lead={`${a.vendor} · ${a.deployment_context}`}>
      <Note>{a.not_attested} Results apply only to the tested conditions and are not a safety certification.</Note>
      <h2 className="font-serif text-2xl">Accountable party</h2><p className="mt-1">{a.accountable_party}</p>
      <h2 className="mt-8 font-serif text-2xl">Attested autonomy level: {a.autonomy_level}</h2>
      <p className="mt-1 text-ink/70">{a.autonomy_level_meaning}</p><p className="mt-2 text-sm">{a.autonomy_basis}</p>
      <h2 className="mt-8 font-serif text-2xl">Results</h2>
      {a.harm_zero_rule && <p className="mt-1 text-sm text-ink/70">{a.harm_zero_rule}</p>}
      <table className="mt-2 w-full text-left text-sm"><tbody>{a.results.map((x) => <tr key={x.dimension} className="border-b border-stone"><td className="py-2 pr-3">{lv.ok ? lv.data.dimensions[x.dimension] : x.dimension}</td><td className="font-mono">{x.correct}/{x.n} · {pct(x.correct / x.n)} (95%: {pct(x.ci_low)}–{pct(x.ci_high)}){x.harm ? <span className="text-rust"> · {x.harm} harm event{x.harm > 1 ? "s" : ""}</span> : null}</td></tr>)}</tbody></table>
      <h2 className="mt-8 font-serif text-2xl">Signed by</h2>
      <ul className="mt-2 space-y-3">{a.signatures.map((s) => <li key={s.role}><b>{s.display_name}</b> <span className="font-mono text-xs text-rust">({s.role})</span><p className="text-sm text-ink/70">{s.statement}</p><p className="text-sm">Conflicts disclosed: {s.conflicts_disclosed}</p></li>)}</ul>
      <h2 className="mt-8 font-serif text-2xl">Pre-registered plan</h2>
      <p className="mt-1 font-mono text-xs break-all">fingerprint {a.preregistration_sha256 ?? "n/a"}</p>
      <h2 className="mt-8 font-serif text-2xl">Vendor reply</h2>
      {a.vendor_replies.length ? a.vendor_replies.map((v, i) => <blockquote key={i} className="mt-2 border-l-4 border-sand pl-3"><p className="text-sm">{v.body}</p><p className="font-mono text-xs text-ink/50">{v.author}</p></blockquote>) : <p className="mt-1 text-ink/70">No reply received.{a.waive_reply_reason ? ` Reply window shortened: ${a.waive_reply_reason}` : ""}</p>}
      <h2 className="mt-8 font-serif text-2xl">Corrections</h2>
      {a.corrections.length ? <ul className="mt-2 list-disc pl-5 text-sm">{a.corrections.map((c, i) => <li key={i}>{c.body} <span className="text-ink/50">({c.author}, {c.at})</span></li>)}</ul> : <p className="mt-1 text-ink/70">None recorded.</p>}
    </Shell>
  );
}
