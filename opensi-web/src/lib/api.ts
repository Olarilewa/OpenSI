const BASE = process.env.AISAFETY_API_URL ?? "http://127.0.0.1:8000";
export type Result<T> = { ok: true; data: T } | { ok: false; status?: number };
export type RunSummary = { id: number; system_name: string; model: string; task: string; accuracy: number; correct: number; n: number; ci95: [number, number]; benchmark_version: string | null; run_at: string | null; synthetic: boolean; draft: boolean };
export type Case = { id: string; input: string; output: string; score: string; kind?: string | null };
export type RunFull = { id: number; system_name: string; task: string; metric: { name: string; value: number; n: number; correct: number; ci95_wilson: [number, number] }; cases: Case[]; limitations: string[]; reproducibility: Record<string, string | number | null>; by_kind?: Record<string, { n: number; correct: number }> };
export type Incident = { id: number; title: string; description: string; occurred_on: string | null; location: string | null; system_name: string; system_version: string | null; deployment: string | null; affected_population: string | null; category: string; severity: string; status: string; source_refs: string[]; review_reason?: string | null };
export type DatasetRow = { id: number; name: string; license: string; languages: string[]; review: string };

export async function get<T>(path: string): Promise<Result<T>> {
  try {
    const res = await fetch(`${BASE}${path}`, { cache: "no-store", signal: AbortSignal.timeout(5000) });
    if (!res.ok) return { ok: false, status: res.status };
    return { ok: true, data: (await res.json()) as T };
  } catch { return { ok: false }; }
}
export const backendBase = BASE;

export type PResult = { dimension: string; correct: number; n: number; harm: number; ci_low: number; ci_high: number; note: string | null; rank_band?: number; compared_with?: number };
export type Sig = { role: string; display_name: string; statement: string; conflicts_disclosed: string; signed_at: string };
export type Assessment = { harm_zero_rule?: string; id: number; system_name: string; vendor: string; accountable_party: string; deployment_context: string; autonomy_level: number; autonomy_level_meaning: string; autonomy_basis: string; published_at: string; results: PResult[]; signatures: Sig[]; vendor_replies: { author: string; body: string; received_at: string }[]; corrections: { body: string; author: string; at: string }[]; results_sha256: string; not_attested: string; waive_reply_reason: string | null; preregistration?: { method: string; predictions: string; sha256: string; locked_at: string }; preregistration_sha256?: string | null };
export type Gov = { kind: string; title: string; detail: string; status: string };
export type Levels = { levels: Record<string, string>; not_attested: string; dimensions: Record<string, string> };
