import { STATUS } from "@/lib/content";
export const metadata = { title: "What works today · OpenSI" };
export default function Status() {
  return (
    <main className="mx-auto max-w-4xl px-6 py-16">
      <h1 className="font-serif text-4xl">What works today</h1>
      <p className="mt-3 text-lg text-graphite">An honest status. Nothing is claimed beyond what is stated.</p>
      <div className="mt-8 overflow-x-auto"><table className="w-full text-left text-sm"><tbody>
        {STATUS.map(([a, b]) => <tr key={a} className="border-b border-stone"><td className="py-3 pr-4 font-medium">{a}</td><td className="py-3 text-graphite">{b}</td></tr>)}
      </tbody></table></div>
    </main>
  );
}
