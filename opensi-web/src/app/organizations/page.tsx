import Shell, { Note } from "@/components/Shell";
export const metadata = { title: "Organizations · OpenSI" };
export default function Orgs() {
  return (
    <Shell title="Organizations" lead="For teams assessing AI before adopting or deploying it.">
      <div className="grid gap-3 sm:grid-cols-2">{[["Inventory & use cases", "List AI systems and how they are used."], ["Risk classification", "Classify use cases by risk."], ["Evaluation scheduling", "Plan and repeat evaluations."], ["Remediation & evidence", "Track fixes and collect evidence."]].map(([t, b]) => <div key={t} className="rounded-sm border border-stone p-5"><h2 className="font-serif text-xl">{t}</h2><p className="text-sm text-ink/70">{b}</p></div>)}</div>
      <p className="mt-6">Reference frameworks: NIST AI Risk Management Framework and Generative AI Profile · ISO/IEC 42001 and 23894 · OECD AI Principles · EU AI Act · Singapore AI Verify.</p>
      <Note>Mappings are guidance for organizing evidence. They do not establish legal compliance or certification. Planned, not yet built.</Note>
    </Shell>
  );
}
