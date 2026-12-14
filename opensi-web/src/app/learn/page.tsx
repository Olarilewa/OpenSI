import { FAILURES } from "@/lib/content";
export const metadata = { title: "Learn AI safety · OpenSI" };
export default function Learn() {
  return (
    <main className="mx-auto max-w-3xl px-6 py-16">
      <h1 className="font-serif text-4xl">AI safety, explained</h1>
      <p className="mt-3 text-lg text-graphite">No background needed.</p>
      <h2 className="mt-10 font-serif text-2xl">What is AI safety?</h2>
      <p className="mt-2">AI safety is the work of making sure AI systems behave reliably, fairly and securely, and that people can tell when they cannot be trusted. It covers everyday failures (wrong answers) and serious ones (harm to health, money, rights).</p>
      <h2 className="mt-10 font-serif text-2xl">How AI systems go wrong</h2>
      <dl className="mt-4 space-y-4">{FAILURES.map(([t, b]) => <div key={t}><dt className="font-medium">{t}</dt><dd className="text-graphite">{b}</dd></div>)}</dl>
      <h2 className="mt-10 font-serif text-2xl">Why context matters</h2>
      <p className="mt-2">A tool tested in English in one setting may behave differently in Yoruba, Hausa, Igbo or Pidgin, with weak internet, or for someone with little access to doctors or banks. That is why OpenSI prioritizes African languages and real-world conditions.</p>
      <h2 className="mt-10 font-serif text-2xl">How to read an evaluation</h2>
      <ul className="mt-2 list-disc space-y-1 pl-5"><li>Check what was tested: which model version, which questions, how many.</li><li>Look for uncertainty: small samples cannot prove much.</li><li>A good score applies only to those tests.</li><li>Read the failure examples, not only the average.</li></ul>
      <h2 className="mt-10 font-serif text-2xl">Glossary</h2>
      <ul className="mt-2 space-y-1"><li><b>Benchmark</b>: a standard test set.</li><li><b>Red teaming</b>: deliberately attacking a system to find weaknesses.</li><li><b>Calibration</b>: whether confidence matches how often the system is right.</li><li><b>Preprint</b>: a research paper not yet peer-reviewed.</li></ul>
    </main>
  );
}
