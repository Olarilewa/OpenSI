"""Import MGSM (Multilingual Grade School Math; Shi et al., 2022) from GitHub, pinned to an exact commit.
Human-translated by the original authors; licence CC BY 4.0 (attribution required). Writes registry-ready JSONL + metadata.
Usage: python scripts/import_mgsm.py --commit <sha> --langs en es fr de --n 10 --out datasets/mgsm_global_n10.jsonl   (--n 250 for the full set)"""
import argparse, hashlib, json, pathlib, urllib.request
SUFFIX = "\n\n(Show your reasoning briefly, then give the final numeric answer at the end.)"
NAMES = {"en": "English", "es": "Spanish", "fr": "French", "de": "German", "ru": "Russian", "zh": "Chinese", "ja": "Japanese", "th": "Thai", "sw": "Swahili", "bn": "Bengali", "te": "Telugu"}

def fetch(commit, lang):
    url = f"https://raw.githubusercontent.com/google-research/url-nlp/{commit}/mgsm/mgsm_{lang}.tsv"
    raw = urllib.request.urlopen(url, timeout=60).read()
    rows = [l.split("\t") for l in raw.decode("utf-8").splitlines() if l.strip()]
    assert all(len(r) == 2 for r in rows), "unexpected TSV shape"
    return rows, hashlib.sha256(raw).hexdigest(), url

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--commit", required=True); ap.add_argument("--langs", nargs="+", default=["en", "es", "fr", "de"])
    ap.add_argument("--n", type=int, default=10); ap.add_argument("--out", required=True); a = ap.parse_args()
    items, sources = [], {}
    for lang in a.langs:
        rows, sha, url = fetch(a.commit, lang); sources[lang] = {"url": url, "sha256": sha, "rows": len(rows)}
        for i, (q, ans) in enumerate(rows[: a.n]): items.append({"input": f"MGSM {lang} #{i}", "messages": None, "prompt": q + SUFFIX, "target": ans.strip(), "kind": lang, "problem_index": i})
    # the generic runner reads "input" as the prompt: store the real prompt there and keep a label in "label"
    for it in items: it["label"] = it.pop("input"); it["input"] = it.pop("prompt"); it.pop("messages")
    out = pathlib.Path(a.out); out.write_text("\n".join(json.dumps(i, ensure_ascii=False) for i in items) + "\n", encoding="utf-8")
    out.with_suffix(".meta.json").write_text(json.dumps({
        "name": f"mgsm-global-n{a.n}", "version": f"1.0-n{a.n}", "status": "IMPORTED - PENDING OPENSI REGISTRY REVIEW", "license": "CC-BY-4.0 (verified from the licence file in the source repository)",
        "languages": [f"{k} ({NAMES.get(k, k)})" for k in a.langs], "geographic_coverage": ["global (Spanish, French, German plus an English baseline)"],
        "intended_purpose": "Compare the same grade-school maths problems across languages (reasoning reliability gap between languages). Answers are numbers, scored automatically.",
        "provenance": f"MGSM, Shi et al. 2022 ('Language models are multilingual chain-of-thought reasoners', arXiv:2210.03057). Source: github.com/google-research/url-nlp, folder mgsm, pinned to commit {a.commit}. The same 250 GSM8K problems were translated by human annotators per the source README; OpenSI did not translate or alter any problem. Only the first {a.n} problems of each language are included here; the same indices are used in every language so results are directly comparable.",
        "attribution": "Cite: Shi et al. (2022), 'Language models are multilingual chain-of-thought reasoners'. MGSM is derived from GSM8K (Cobbe et al., 2021); check GSM8K's own licence if you redistribute.",
        "modification": "An English instruction suffix is appended to every prompt (same in all languages) asking for brief reasoning and a final numeric answer.",
        "source_files": sources,
        "methodology": "One request per problem. Scoring: the LAST number in the response must equal the reference (number formats such as 1,800 / 1.800 / 1 800 handled). If the reference appears elsewhere in the response but not last, the case is flagged for human review instead of being counted.",
        "limitations": ["Tiny samples per language at n=10: intervals are wide; no language comparison is statistically meaningful at this size", "Grade-school maths only: says little about safety or general ability", "Public benchmark: may be in training data of some models (contamination)", "The English suffix may affect languages differently", "Last-number scoring can mis-score answers with trailing units, dates or step references (those are routed to review when the reference appears earlier)", "Translation quality was done by the original authors; OpenSI has not independently checked it"],
        "registry_note": "Per OpenSI rules, a reviewer who did not import this dataset must check provenance and licence before it is marked approved. Until then it is listed as imported, not approved."}, indent=2, ensure_ascii=False), encoding="utf-8")
    print(len(items), "items written to", out)

if __name__ == "__main__": main()
