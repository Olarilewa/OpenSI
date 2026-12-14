import Shell from "@/components/Shell";
export const metadata = { title: "Community · OpenSI" };
export default function Community() {
  return (
    <Shell title="Community" lead="Independent, open and global.">
      <div className="grid gap-3 sm:grid-cols-2">{[["Contribute a benchmark or dataset", "Especially multilingual material in global languages such as Spanish, French and German, with its source and licence documented."], ["Review", "Verify datasets and incident reports."], ["Build", "Add evaluation engines and integrations to the open-source code (Apache-2.0)."], ["Research", "Share methods, replicate results, publish findings."]].map(([t, b]) => <div key={t} className="rounded-sm border border-stone p-5"><h2 className="font-serif text-xl">{t}</h2><p className="text-sm text-ink/70">{b}</p></div>)}</div>
      <h2 className="mt-10 font-serif text-2xl">Rules that protect independence</h2>
      <ul className="mt-2 list-disc pl-5"><li>Results cannot be purchased or edited by the systems’ owners</li><li>No single customer can change public methodology</li><li>Contributions are reviewed; nothing becomes a trusted benchmark automatically</li><li>No fabricated incidents, results or endorsements</li></ul>
    </Shell>
  );
}
