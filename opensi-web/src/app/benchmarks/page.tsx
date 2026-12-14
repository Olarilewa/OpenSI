import Shell, { Note, Offline } from "@/components/Shell";
import { get, type DatasetRow } from "@/lib/api";
import { IMPORTED } from "@/lib/content";
export const dynamic = "force-dynamic";
export const metadata = { title: "Benchmarks · OpenSI" };
export default async function Benchmarks() {
  const r = await get<DatasetRow[]>("/datasets");
  return (
    <Shell title="Benchmarks & datasets" lead="A registry of test sets, each with its source, licence, version, limits and review status. New submissions are never trusted automatically." wide>
      <h2 className="font-serif text-2xl">Every dataset documents</h2>
      <ul className="mt-2 list-disc pl-5"><li>Maintainer, source and provenance, licence and usage limits</li><li>Version history and content hash, so runs can be reproduced</li><li>Languages and geographic coverage, intended purpose, limitations, methodology</li></ul>
      <h2 className="mt-10 font-serif text-2xl">Approved datasets</h2>
      {!r.ok ? (r.status === 501 ? <Note>The dataset registry is not available in this deployment yet.</Note> : <Offline />) : r.data.length === 0 ? <Note>No datasets have passed review yet. A 33-item English draft exists for pipeline development; it is unreviewed and AI-written, so it is not listed as a benchmark.</Note> :
        <div className="mt-3 grid gap-3 md:grid-cols-2">{r.data.map((d) => <div key={d.id} className="rounded-sm border border-stone p-5"><p className="font-mono text-xs text-rust">approved · {d.license}</p><h3 className="mt-1 font-serif text-xl">{d.name}</h3><p className="text-sm text-ink/70">Languages: {d.languages.join(", ")}</p></div>)}</div>}
      <h2 className="mt-10 font-serif text-2xl">Imported benchmarks, awaiting review</h2>
      <p className="mt-2 max-w-3xl text-sm text-ink/70">Published, licensed benchmarks we have imported with their provenance recorded. They are not approved until a reviewer other than the importer checks provenance and licence.</p>
      <div className="mt-3 grid gap-3 md:grid-cols-2">{IMPORTED.map((d) => (
        <div key={d.name} className="rounded-sm border border-stone p-5"><p className="font-mono text-xs text-rust">imported · {d.license}</p><h3 className="mt-1 font-serif text-xl">{d.name}</h3>
          <p className="mt-1 text-sm text-ink/70">{d.languages}. {d.size}.</p><p className="mt-2 text-sm">{d.note}</p><p className="mt-2 text-sm font-medium">{d.status}</p>
          <p className="mt-2 text-xs"><a className="underline" href={d.source}>Source</a> · <a className="underline" href={d.paper}>Paper</a></p></div>))}</div>
      <h2 className="mt-10 font-serif text-2xl">Languages</h2>
      <p className="mt-2 max-w-3xl">Starting with Spanish, French and German, with an English baseline, using published, licensed, human-translated benchmarks so the same task can be compared across languages. More languages are welcome from contributors who can document where the data came from and its licence. Machine translation alone is not enough: say how the data was produced and have it checked.</p>
    </Shell>
  );
}
