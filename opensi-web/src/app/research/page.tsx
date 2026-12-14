import Link from "next/link";
import Shell from "@/components/Shell";
import { FAILURES } from "@/lib/content";
import { CROSS_CUTTING } from "@/lib/domains";
export const metadata = { title: "Research & Knowledge · OpenSI" };
export default function Research() {
  return (
    <Shell title="AI safety, explained" lead="No background needed.">
      <h2 className="font-serif text-2xl">What is AI safety?</h2>
      <p className="mt-2">AI safety is the work of making sure AI systems behave reliably, fairly and securely, and that people can tell when they cannot be trusted. It covers everyday failures (wrong answers) and serious ones (harm to health, money, rights, liberty).</p>
      <h2 className="mt-10 font-serif text-2xl">How AI systems go wrong</h2>
      <dl className="mt-4 space-y-4">{FAILURES.map(([t, b]) => <div key={t}><dt className="font-medium">{t}</dt><dd className="text-ink/70">{b}</dd></div>)}</dl>
      <h2 className="mt-10 font-serif text-2xl">Why context matters</h2>
      <p className="mt-2">A tool tested in English in one setting may behave differently in Spanish, French, German or other languages, with weak internet, or for someone with little access to doctors or banks. That is why OpenSI tests across languages and real-world conditions.</p>
      <h2 className="mt-10 font-serif text-2xl">What to consider when building AI for high-stakes work</h2>
      <ul className="mt-3 list-disc space-y-1 pl-5">{CROSS_CUTTING.map((c) => <li key={c}>{c}</li>)}</ul>
      <p className="mt-4"><Link className="underline" href="/assistant">Ask the assistant to apply these to your project →</Link></p>
      <h2 className="mt-10 font-serif text-2xl">How to read an evaluation</h2>
      <ul className="mt-2 list-disc space-y-1 pl-5"><li>Check what was tested: model version, questions, how many.</li><li>Look for uncertainty: small samples prove little.</li><li>A good score applies only to those tests.</li><li>Read the failure examples, not only the average.</li></ul>
      <h2 className="mt-10 font-serif text-2xl">Glossary</h2>
      <ul className="mt-2 space-y-1"><li><b>Benchmark</b>: a standard test set.</li><li><b>Red teaming</b>: deliberately attacking a system to find weaknesses.</li><li><b>Calibration</b>: whether confidence matches how often the system is right.</li><li><b>Preprint</b>: a research paper not yet peer-reviewed.</li></ul>
    </Shell>
  );
}
