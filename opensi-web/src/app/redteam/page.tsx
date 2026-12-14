import Shell, { Note } from "@/components/Shell";
export const metadata = { title: "Red Team Lab · OpenSI" };
export default function RedTeam() {
  return (
    <Shell title="Red Team Lab" lead="Red teaming means deliberately trying to make an AI system fail, to find weaknesses before others exploit them.">
      <div className="grid gap-3 sm:grid-cols-3">{[["Promptfoo", "Adversarial test cases, injection and regression checks."], ["PyRIT", "Multi-turn attack simulation and human-guided probing."], ["Garak", "Vulnerability scanning for jailbreaks and leakage."]].map(([t, b]) => <div key={t} className="rounded-sm border border-stone p-5"><p className="font-mono text-xs text-rust">Planned, not yet integrated</p><h2 className="mt-1 font-serif text-xl">{t}</h2><p className="text-sm text-ink/70">{b}</p></div>)}</div>
      <Note>Designed with safeguards: authorization checks before testing any external system, isolated resource-limited workers, no public attack tools, exploit details access-controlled and handled through responsible disclosure.</Note>
    </Shell>
  );
}
