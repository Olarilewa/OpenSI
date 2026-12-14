import Link from "next/link";
import Hero from "@/components/Hero";
import IntervalLab from "@/components/IntervalLab";
import Atlas from "@/components/Atlas";
import Compass from "@/components/Compass";
import { PERSONAS } from "@/lib/content";

const steps = [["01", "Register", "Describe the AI system and connect it with your own credentials."], ["02", "Test", "Pick a documented benchmark or build a suite; every setting is recorded."], ["03", "Inspect", "Read individual cases, not just averages, with uncertainty shown."], ["04", "Review", "Humans check samples; disagreements are recorded and adjudicated."], ["05", "Publish", "Reports state limits and apply only to what was tested."]];

export default function Home() {
  return (
    <main>
      <Hero />
      <section className="mx-auto max-w-6xl px-6 py-24">
        <p className="font-mono text-xs uppercase tracking-[0.25em] text-rust">01 · The problem with scores</p>
        <h2 className="mt-4 max-w-3xl font-serif text-4xl font-light md:text-5xl">Try it: how much can a handful of tests really tell you?</h2>
        <div className="mt-10"><IntervalLab /></div>
      </section>
      <section className="bg-stone/50">
        <div className="mx-auto max-w-6xl px-6 py-24">
          <p className="font-mono text-xs uppercase tracking-[0.25em] text-rust">02 · Why independent testing</p>
          <h2 className="mt-4 max-w-3xl font-serif text-4xl font-light md:text-5xl">AI fails in the real world, in ways its makers did not test for.</h2>
          <div className="mt-10"><Atlas /></div>
          <Link href="/incidents" className="mt-8 inline-block text-sm underline">All documented cases, and report your own →</Link>
        </div>
      </section>
      <section className="bg-ink text-ivory">
        <div className="mx-auto max-w-6xl px-6 py-24">
          <p className="font-mono text-xs uppercase tracking-[0.25em] text-sand">03 · Safe-build compass</p>
          <h2 className="mt-4 max-w-3xl font-serif text-4xl font-light md:text-5xl">Building AI where mistakes cost lives, liberty or livelihoods?</h2>
          <p className="mt-4 max-w-2xl text-stone/70">Choose a domain to see where it fails and where AI should not decide alone. The assistant turns this into a full plan for your project.</p>
          <div className="mt-10"><Compass /></div>
        </div>
      </section>
      <section className="mx-auto max-w-6xl px-6 py-24">
        <p className="font-mono text-xs uppercase tracking-[0.25em] text-rust">04 · AI Principal Evaluation</p>
        <h2 className="mt-4 max-w-3xl font-serif text-4xl font-light md:text-5xl">How much authority can this AI be trusted with, and who answers when it errs?</h2>
        <p className="mt-4 max-w-2xl text-ink/70">Companies deploying customer-facing AI can have it assessed for the decisions it may make on its own: graduated autonomy levels in a stated context, a named accountable party, and a public register where every finding is signed, pre-registered and open to correction.</p>
        <div className="mt-6 flex flex-wrap gap-3"><Link href="/principal" className="rounded-sm bg-ink px-5 py-3 text-sm font-medium text-ivory">How it works</Link><Link href="/register" className="rounded-sm border border-ink px-5 py-3 text-sm font-medium">Public register</Link></div>
      </section>
      <section className="mx-auto max-w-6xl px-6 pb-24">
        <p className="font-mono text-xs uppercase tracking-[0.25em] text-rust">05 · How it works</p>
        <div className="mt-8 grid gap-px bg-ink/20 md:grid-cols-5">
          {steps.map(([n, t, b]) => <div key={n} className="bg-ivory p-5"><span className="font-mono text-xs text-rust">{n}</span><h3 className="mt-2 font-serif text-xl">{t}</h3><p className="mt-1 text-sm text-ink/70">{b}</p></div>)}
        </div>
        <h2 className="mt-20 font-serif text-3xl font-light">Who it is for</h2>
        <div className="mt-6 grid gap-px overflow-hidden border border-stone bg-stone sm:grid-cols-2 lg:grid-cols-3">
          {PERSONAS.map(([t, b]) => <div key={t} className="bg-ivory p-5"><h3 className="font-medium">{t}</h3><p className="mt-1 text-sm text-ink/70">{b}</p></div>)}
        </div>
        <p className="mt-10 max-w-3xl border-l-4 border-rust bg-stone/60 p-4 text-sm"><b>Early development.</b> The evaluation core, review workflow and this web app run today; many modules are still planned. <Link className="underline" href="/status">See exactly what works.</Link></p>
      </section>
    </main>
  );
}
