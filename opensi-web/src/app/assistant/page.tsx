import Chat from "@/components/Chat";
import { DOMAINS } from "@/lib/domains";
export const metadata = { title: "Assistant · OpenSI" };
export default async function Assistant({ searchParams }: { searchParams: Promise<{ domain?: string }> }) {
  const { domain } = await searchParams;
  const d = DOMAINS.find((x) => x.id === domain);
  return (
    <main className="mx-auto max-w-3xl px-6 py-16">
      <h1 className="font-serif text-4xl font-light md:text-5xl">Safe-build assistant</h1>
      <p className="mt-4 text-lg text-ink/70">Describe the AI platform you want to build. It explains how to build it as safely as possible, flags risks you may not have considered, and says where AI should not decide alone. Works with Gemini, OpenAI, Anthropic or a local model, whichever the server has configured.</p>
      <div className="mt-8"><Chat domain={d?.id} starter={d?.ask} /></div>
    </main>
  );
}
