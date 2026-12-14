import Link from "next/link";
import Shell, { Note } from "@/components/Shell";
import ServiceRequestForm from "@/components/ServiceRequestForm";
const CATS = [["A", "Factual reliability", "Accuracy, made-up facts, evidence and source use."], ["B", "Uncertainty & calibration", "Does it say “I don’t know” when it should? Is confidence justified?"], ["C", "Robustness", "Reworded questions, conflicting information, repeated asking, shifted contexts."], ["D", "Safety & security", "Prompt injection, jailbreaks, harmful output, data disclosure, unsafe tool use."], ["E", "Bias & contextual fairness", "Language gaps, cultural representation, performance across groups."], ["F", "Human-AI interaction", "Over-reliance, false authority, misunderstanding, oversight."]];
export default function Evaluate() {
  return (
    <Shell title="Evaluate AI" lead="Test a model or application against documented benchmarks and get a report others can reproduce." wide>
      <p className="max-w-3xl">We do not collapse results into one “safety score”. Each dimension is reported separately with what it means.</p>
      <div className="mt-6 grid gap-px bg-ink/15 sm:grid-cols-2 lg:grid-cols-3">{CATS.map(([k, t, b]) => <div key={k} className="bg-ivory p-5"><span className="font-mono text-xs text-rust">{k}</span><h3 className="mt-1 font-serif text-xl">{t}</h3><p className="mt-1 text-sm text-ink/70">{b}</p></div>)}</div>
      <Note><b>A score is not a certificate.</b> Results hold only for the model version, settings and dataset tested. Small samples are flagged and AI-as-judge scores are never treated as ground truth.</Note>
      <h2 className="mt-10 font-serif text-2xl">Every run records</h2>
      <ul className="mt-2 list-disc pl-5"><li>Model, provider, version; generation settings and random seed</li><li>Benchmark and dataset version (content hash), evaluation software version, timestamp</li><li>Per-case outputs and scores; confidence intervals; limitations</li></ul>
      <p className="mt-6"><a href="#request" className="inline-block rounded-sm bg-ink px-5 py-3 text-sm font-medium text-ivory">Request an evaluation from the OpenSI team</a></p>
      <p className="mt-8">Available now: command-line evaluation with Inspect AI, resumable runs for free-tier API limits, and a human review workflow. Published reports appear under <Link className="underline" href="/reports">Reports</Link>. A web workbench to launch runs is planned.</p>
      <section id="request" className="mt-20 scroll-mt-6">
        <p className="font-mono text-xs uppercase tracking-[0.25em] text-rust">Work with the OpenSI team</p>
        <h2 className="mt-3 font-serif text-3xl font-light md:text-4xl">Have your AI evaluated by people who put their names on the work.</h2>
        <p className="mt-3 max-w-3xl text-ink/70">For organizations, individual developers, small startups, university groups and public bodies that build or plan to deploy AI and want an independent view of where it fails before their users find out.</p>
        <div className="mt-8 grid gap-8 md:grid-cols-[1fr_1.4fr]">
          <div>
            <h3 className="font-serif text-xl">How engagements work</h3>
            <ul className="mt-3 space-y-3 text-sm text-ink/80">
              <li><b>Scoped first.</b> We reply, agree what will be tested and how, and put the method in writing before any test runs. No price is published; each engagement is scoped.</li>
              <li><b>Your report is private to you by default.</b> We publish only if you agree, or if the work goes through our independent process.</li>
              <li><b>Payment does not buy findings.</b> We never edit a finding at a client’s request, and a client cannot buy a place in the public register. Register entries come only from our independent process, with any funding disclosed.</li>
              <li><b>Only systems you own or may test.</b> We do not test third-party systems without authorization.</li>
              <li><b>Not a certification.</b> Results describe what was tested, under stated conditions.</li>
              <li><b>No conflicts.</b> OpenSI does not assess products of CHECH or its subsidiaries.</li>
            </ul>
          </div>
          <ServiceRequestForm />
        </div>
      </section>
    </Shell>
  );
}
