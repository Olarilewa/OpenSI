import Shell, { Note, Offline } from "@/components/Shell";
import Atlas from "@/components/Atlas";
import IncidentForm from "@/components/IncidentForm";
import { get, type Incident } from "@/lib/api";
export const dynamic = "force-dynamic";
export const metadata = { title: "AI Incidents · OpenSI" };
const LABEL: Record<string, string> = { verified: "Verified", partially_verified: "Partially verified", unverified: "Unverified", disputed: "Disputed", resolved: "Resolved" };
export default async function Incidents() {
  const r = await get<Incident[]>("/incidents");
  return (
    <Shell title="AI incidents" lead="Documented cases where AI systems failed or caused harm. They show why testing matters." wide>
      <h2 className="font-serif text-2xl">Reviewed reports on OpenSI</h2>
      {!r.ok ? <Offline /> : r.data.length === 0 ? <Note>No reports have completed review yet. Every submission gets a recorded status and reasons before it appears here.</Note> :
        <div className="mt-3 grid gap-3 md:grid-cols-2">{r.data.map((i) => <article key={i.id} className="rounded-sm border border-stone p-5"><p className="font-mono text-xs text-rust">{LABEL[i.status] ?? i.status} · {i.category} · {i.severity}</p><h3 className="mt-1 font-serif text-xl">{i.title}</h3><p className="mt-1 text-sm text-ink/70">{i.description}</p>{i.system_name && <p className="mt-2 font-mono text-xs text-ink/50">{i.system_name}{i.location ? ` · ${i.location}` : ""}</p>}</article>)}</div>}
      <h2 className="mt-14 font-serif text-2xl">Documented cases from the wider world</h2>
      <Note>Publicly documented examples, summarized briefly. They are not findings of this platform. Read the primary sources before relying on any detail.</Note>
      <div className="mt-4"><Atlas /></div>
      <p className="mt-6 text-sm">Related public databases: <a className="underline" href="https://incidentdatabase.ai/">AI Incident Database</a>, <a className="underline" href="https://oecd.ai/en/incidents">OECD AI Incidents Monitor</a>, <a className="underline" href="https://atlas.mitre.org/">MITRE ATLAS</a>, <a className="underline" href="https://avidml.org/">AVID</a>.</p>
      <h2 className="mt-14 font-serif text-2xl">Report an incident</h2>
      <div className="mt-4 max-w-3xl"><IncidentForm /></div>
      <p className="mt-8 max-w-3xl text-sm text-ink/70">Review statuses, with reasons and an audit trail: Submitted → Under review → Evidence requested → Verified / Partially verified / Unverified / Disputed → Resolved.</p>
    </Shell>
  );
}
