export default function Shell({ title, lead, children, wide }: { title: string; lead?: string; children?: React.ReactNode; wide?: boolean }) {
  return (
    <main className={`mx-auto px-6 py-16 ${wide ? "max-w-6xl" : "max-w-4xl"}`}>
      <h1 className="font-serif text-4xl font-light md:text-5xl">{title}</h1>
      {lead && <p className="mt-4 max-w-2xl text-lg text-ink/70">{lead}</p>}
      <div className="mt-10">{children}</div>
    </main>
  );
}
export function Note({ children }: { children: React.ReactNode }) {
  return <p className="my-5 max-w-3xl border-l-4 border-rust bg-stone/60 p-3 text-sm">{children}</p>;
}
export function Offline() {
  return <Note><b>Evaluation service not reachable.</b> Nothing is shown rather than showing placeholders. Start the backend (see README) and set AISAFETY_API_URL.</Note>;
}
