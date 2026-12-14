"use client";
import { useEffect, useRef, useState } from "react";

type Msg = { role: "user" | "assistant"; content: string };
const STARTERS = [
  "How do I build a platform that uses AI to detect and protect my company against cyberattacks as safely as possible?",
  "How do I build a platform that uses AI to explain symptoms to patients, with clinicians in control?",
  "How do I use AI in a government institution that handles immigration decisions as safely as possible?",
];
type PInfo = { id: string; label: string; configured: boolean; models: string[]; hint: string };

export default function Chat({ domain, starter }: { domain?: string; starter?: string }) {
  const [providers, setProviders] = useState<PInfo[] | null>(null);
  const [sel, setSel] = useState(""); // "provider::model"
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const end = useRef<HTMLDivElement>(null);

  useEffect(() => {
    fetch("/api/chat").then((r) => r.json()).then((d: { providers: PInfo[] }) => { setProviders(d.providers); const f = d.providers.find((p) => p.configured && p.models.length); setSel(f ? `${f.id}::${f.models[0]}` : ""); }).catch(() => setProviders([]));
  }, []);
  useEffect(() => { end.current?.scrollIntoView({ behavior: "smooth" }); }, [msgs, busy]);

  async function send(text: string) {
    const t = text.trim();
    if (!t || busy) return;
    const next = [...msgs, { role: "user" as const, content: t }];
    setMsgs(next); setInput(""); setBusy(true); setError("");
    try {
      const res = await fetch("/api/chat", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ messages: next, provider: sel.split("::")[0], model: sel.slice(sel.indexOf("::") + 2), domain }) });
      const d = await res.json();
      if (!res.ok) throw new Error(d.error || "Request failed");
      setMsgs([...next, { role: "assistant", content: d.reply }]);
    } catch (e) { setError(e instanceof Error ? e.message : "Request failed"); }
    finally { setBusy(false); }
  }

  return (
    <div className="rounded-sm border border-stone bg-white/50">
      <div className="border-b border-stone bg-stone/50 p-3 text-xs text-graphite">
        AI-generated guidance. It can be wrong. It is not medical, legal or regulatory advice and never a safety clearance. For emergencies, contact local emergency services.
      </div>
      <div className="flex items-center gap-3 border-b border-stone p-3 text-sm">
        <label htmlFor="prov" className="text-mist">Model</label>
        {providers ? (
          <div className="flex min-w-0 flex-col gap-1">
            <select id="prov" value={sel} onChange={(e) => setSel(e.target.value)} className="max-w-full rounded-sm border border-stone bg-ivory p-1">
              {sel === "" && <option value="">No model available</option>}
              {providers.map((p) => p.configured && p.models.length ? (
                <optgroup key={p.id} label={p.label}>{p.models.map((m) => <option key={m} value={`${p.id}::${m}`}>{m}</option>)}</optgroup>
              ) : (
                <optgroup key={p.id} label={p.label}><option disabled value="">{p.configured ? "No models found for this key" : `Not configured: ${p.hint}`}</option></optgroup>
              ))}
            </select>
            <span className="text-xs text-mist">Greyed-out providers have no API key on the server. Models are listed from each provider when its key is set.</span>
          </div>
        ) : <span className="text-rust">Checking providers…</span>}
      </div>
      <div className="min-h-[320px] space-y-4 p-4" aria-live="polite">
        {msgs.length === 0 && (
          <div>
            <p className="text-graphite">Ask how to build, test and govern AI where failure could harm people. Try:</p>
            <div className="mt-3 flex flex-col gap-2">
              {(starter ? [starter, ...STARTERS] : STARTERS).slice(0, 3).map((s) => <button key={s} onClick={() => send(s)} disabled={!sel} className="rounded-sm border border-stone p-3 text-left text-sm hover:bg-stone/60 disabled:opacity-50">{s}</button>)}
            </div>
          </div>
        )}
        {msgs.map((m, i) => (
          <div key={i} className={m.role === "user" ? "ml-auto max-w-[85%] rounded-sm bg-ink p-3 text-ivory" : "max-w-[92%] whitespace-pre-wrap rounded-sm bg-stone/60 p-3"}>{m.content}</div>
        ))}
        {busy && <p className="text-sm text-mist">Thinking…</p>}
        {error && <p role="alert" className="text-sm text-rust">{error}</p>}
        <div ref={end} />
      </div>
      <form className="flex gap-2 border-t border-stone p-3" onSubmit={(e) => { e.preventDefault(); send(input); }}>
        <label htmlFor="q" className="sr-only">Your question</label>
        <textarea id="q" value={input} onChange={(e) => setInput(e.target.value)} rows={2} maxLength={4000} placeholder="Describe your use case and what happens if the AI is wrong…" className="flex-1 rounded-sm border border-stone bg-ivory p-2 text-sm" />
        <button disabled={busy || !sel || !input.trim()} className="rounded-sm bg-ink px-5 text-sm font-medium text-ivory disabled:opacity-40">Send</button>
      </form>
    </div>
  );
}
