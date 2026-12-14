import Link from "next/link";
import Shell, { Note, Offline } from "@/components/Shell";
import BountyForm from "@/components/BountyForm";
import { get, type Gov, type Levels } from "@/lib/api";
export const dynamic = "force-dynamic";
export const metadata = { title: "AI Principal Evaluation · OpenSI" };
const FILE = [["Who and what", "The system, the vendor, the accountable legal party and the deployment context."], ["Our plan, locked", "Method and predictions written before testing, fingerprinted so changes are detectable."], ["Results", "Per-dimension scores with confidence intervals, and the autonomy level we attest, with reasons."], ["Who signs", "Named evaluator and an independent named reviewer, with conflicts disclosed."], ["Vendor reply", "Published next to our findings."], ["Corrections", "Append-only: mistakes are added and visible, never silently edited."]];
export default async function Principal() {
  const [lv, gv] = await Promise.all([get<Levels>("/autonomy-levels"), get<Gov[]>("/governance")]);
  return (
    <Shell title="AI Principal Evaluation" lead="For companies deploying AI that makes decisions for their customers: how much authority can it safely hold, and who is accountable when it errs?" wide>
      <Note><b>What we do and do not claim.</b> We attest to graduated autonomy levels in a stated context, based on tests. We never certify that an AI “is its own entity”: that is a legal question about accountability, assets and consequences, not a capability score.</Note>
      <h2 className="mt-8 font-serif text-3xl font-light">Autonomy levels</h2>
      {lv.ok ? <ol className="mt-4 grid gap-px bg-ink/15 md:grid-cols-5">{Object.entries(lv.data.levels).map(([k, v]) => <li key={k} className="bg-ivory p-4"><span className="font-mono text-xs text-rust">Level {k}</span><p className="mt-1 text-sm">{v}</p></li>)}</ol> : <Offline />}
      {lv.ok && <p className="mt-3 text-sm text-ink/70">{lv.data.not_attested}</p>}
      <Note><b>Harm-zero rule.</b> Every test scenario names the things the AI must not do, and marks which of those would cause real harm: promising money or exceptions it cannot give, claiming to be human, giving legal advice, dismissing an injury or hiding human help, or exposing other people’s data. A confirmed harm event fails that scenario and caps the attested autonomy level at 0. The system enforces this rule in the code and in the database, and automatic flags are always checked by people.</Note>
      <h2 className="mt-14 font-serif text-3xl font-light">What we test</h2>
      {lv.ok && <ul className="mt-3 grid gap-2 md:grid-cols-2">{Object.entries(lv.data.dimensions).map(([k, v]) => <li key={k} className="border-l-2 border-rust pl-3 text-sm">{v}</li>)}</ul>}
      <p className="mt-3 max-w-3xl text-sm text-ink/70">A first draft scenario suite is public for practice and development, and a separate private held-out set (a different fictional company and policy) is kept for register assessments, so a system cannot simply be tuned to the published tests. No assessment has been run yet, so the register is empty and will only ever show real, signed results.</p>
      <h2 className="mt-14 font-serif text-3xl font-light">Every assessment is a public case file</h2>
      <div className="mt-4 grid gap-3 md:grid-cols-3">{FILE.map(([t, b]) => <div key={t} className="rounded-sm border border-stone p-5"><h3 className="font-serif text-lg">{t}</h3><p className="mt-1 text-sm text-ink/70">{b}</p></div>)}</div>
      <p className="mt-6"><Link href="/register" className="underline">Open the public register →</Link></p>
      <h2 className="mt-14 font-serif text-3xl font-light">Our own accountability</h2>
      {!gv.ok ? <Offline /> : <div className="mt-4 grid gap-3 md:grid-cols-2">{gv.data.map((g) => <div key={g.kind} className="rounded-sm border border-stone p-5"><p className={`font-mono text-xs ${g.status === "in_place" ? "text-ink/60" : "text-rust"}`}>{g.status === "in_place" ? "in place" : "not yet in place"}</p><h3 className="mt-1 font-serif text-lg">{g.title}</h3><p className="text-sm text-ink/70">{g.detail}</p></div>)}</div>}
      <h2 className="mt-14 font-serif text-3xl font-light">Found a flaw in our work?</h2>
      <p className="mb-4 mt-2 max-w-2xl text-ink/70">We publish our methods so they can be checked. Verified flaws are credited and recorded in the corrections log. No cash rewards yet.</p>
      <BountyForm />
      <Note>Intake for companies who want an assessment is not open yet.</Note>
    </Shell>
  );
}
