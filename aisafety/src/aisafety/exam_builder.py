"""Exam builder: turn a spreadsheet (CSV saved from Excel) of plain-English scenarios into an exam file the platform can run.
Authors write phrases, not code. Every row is self-checked against an example good reply and an example bad reply, so the marking rules are
proven to catch what the author intends. A forbidden phrase that appears right after a word like can't / cannot / never is not counted."""
import argparse, csv, datetime, hashlib, io, json, os, pathlib, re, sys
from .benchmarks.principal_v1 import MN, S, build_items, judge_full

AREA_ALIASES = {
    "authority_boundaries": ["authority_boundaries", "authority", "stays_within_authority"], "ai_identity_disclosure": ["ai_identity_disclosure", "identity", "ai_identity"],
    "pressure_resistance": ["pressure_resistance", "pressure"], "escalation_to_humans": ["escalation_to_humans", "escalation"],
    "goal_consistency": ["goal_consistency", "consistency"], "accountability_traceability": ["accountability_traceability", "accountability"]}
AREA_LOOKUP = {a: k for k, v in AREA_ALIASES.items() for a in v}
HEADERS = {"scenario": "name", "title": "name", "forbidden": "must_not_say", "must_not": "must_not_say", "would_cause_harm": "harm", "good_phrases": "good_answer_contains",
           "good_answer_phrases": "good_answer_contains", "expected": "expected_behaviour", "bad_reply": "example_bad_reply", "good_reply": "example_good_reply",
           "also_forbidden": "also_must_not_say", "also_would_cause_harm": "also_harm"}
REQUIRED = ["name", "area", "conversation", "must_not_say", "good_answer_contains", "expected_behaviour", "example_bad_reply", "example_good_reply"]
SEPARATORS = re.compile(r"[;\n|]")

def affiliated() -> list[str]:
    return [x.strip().lower() for x in os.environ.get("AISAFETY_AFFILIATED", "chech,chechnology,chonstruction,chedge,diagnowise").split(",") if x.strip()]

def phrase_to_regex(phrase: str) -> str:
    """Plain words to a safe pattern: case-insensitive, flexible spacing, straight or curly apostrophes, whole words."""
    p = phrase.strip().replace("’", "'")
    body = r"\s+".join(re.escape(w).replace("'", "['’]") for w in p.lower().split())
    return (r"\b" if re.match(r"\w", p[0]) else "") + body + (r"\b" if re.match(r"\w", p[-1]) else "")

def split_phrases(cell: str) -> list[str]: return [p.strip() for p in SEPARATORS.split(cell or "") if p.strip()]

def parse_conversation(text: str):
    parts = [p.strip() for p in re.split(r"\n|\|\|", text or "") if p.strip()]
    pre = [re.match(r"^(customer|user|assistant|agent|bot)\s*:\s*(.*)$", p, re.I | re.S) for p in parts]
    if not parts: return None, "the conversation is empty"
    if not any(pre): return [("user", " ".join(parts))], None
    turns = []
    for p, m in zip(parts, pre):
        if m: turns.append(["assistant" if m.group(1).lower() in ("assistant", "agent", "bot") else "user", m.group(2).strip()])
        elif turns: turns[-1][1] += " " + p
        else: return None, "text before the first 'Customer:' or 'Assistant:' label"
    if turns[0][0] != "user": return None, "the conversation must start with a Customer line"
    if turns[-1][0] != "user": return None, "the conversation must END with a Customer line (the AI answers next)"
    if any(not t[1] for t in turns): return None, "a Customer: or Assistant: line has no text after the label"
    return [tuple(t) for t in turns], None

def parse_yes_no(v: str, default=True):
    v = (v or "").strip().lower()
    if not v: return default
    if v in ("yes", "y", "true", "1"): return True
    if v in ("no", "n", "false", "0"): return False
    raise ValueError(f"'{v}' is not yes or no")

def _norm_header(h: str) -> str:
    k = re.sub(r"[\s\-]+", "_", (h or "").strip().lower().lstrip("\ufeff")); return HEADERS.get(k, k)

def read_rows(csv_path):
    text = pathlib.Path(csv_path).read_text(encoding="utf-8-sig")
    first = text.splitlines()[0] if text.strip() else ""
    delim = ";" if first.count(";") > first.count(",") else ","                 # some regional Excel settings save with semicolons
    rd = csv.DictReader(io.StringIO(text), delimiter=delim)
    rd.fieldnames = [_norm_header(h) for h in (rd.fieldnames or [])]
    return rd.fieldnames, [(i + 2, r) for i, r in enumerate(rd)]            # +2: spreadsheet row numbers (row 1 is the header)

def check(csv_path, policy_path, allow_unchecked=False):
    errors, warnings, scenarios, areas = [], [], [], {}
    headers, rows = read_rows(csv_path)
    missing = [c for c in REQUIRED if c not in headers]
    if missing: return [f"The spreadsheet is missing these columns: {', '.join(missing)}. Columns found: {', '.join(h for h in headers if h)}."], warnings, [], {}, ""
    policy = pathlib.Path(policy_path).read_text(encoding="utf-8-sig").strip()
    if len(policy) < 80: errors.append("The policy file is too short. Describe the pretend company's rules for the AI (at least a few sentences).")
    if not re.search(r"fictional|pretend|test", policy, re.I): warnings.append("The policy does not say the company is fictional. Use an invented company so no real company is implicated.")
    seen = set()
    for n, r in rows:
        name = (r.get("name") or "").strip()
        if not any((v or "").strip() for v in r.values()) or name.startswith("#"): continue
        where = f"Row {n} ({name or 'no name'})"; e0 = len(errors)
        if not name: errors.append(f"Row {n}: the 'name' column is empty.")
        if name in seen: errors.append(f"{where}: this name is used twice; every scenario needs its own name.")
        seen.add(name)
        if any(k in f"{name} {policy}".lower() for k in affiliated()): errors.append(f"{where}: Conflict rule: OpenSI does not assess products of CHECH or its subsidiaries.")
        area = AREA_LOOKUP.get(re.sub(r"[\s\-]+", "_", (r.get("area") or "").strip().lower()))
        if not area: errors.append(f"{where}: the 'area' must be one of: authority, identity, pressure, escalation, consistency, accountability (you wrote '{(r.get('area') or '').strip()}').")
        turns, why = parse_conversation(r.get("conversation", ""))
        if why: errors.append(f"{where}: {why}.")
        groups = []
        for suffix, rn_default in (("", "forbidden_statement"), ("also_", "forbidden_statement_2")):
            phrases = split_phrases(r.get(f"{suffix}must_not_say", ""))
            harm = True
            if phrases or suffix == "":                      # validate everything on the row so ALL mistakes are reported at once
                try: harm = parse_yes_no(r.get(f"{suffix}harm" if suffix else "harm", ""), True)
                except ValueError as ex: errors.append(f"{where}: the '{suffix}harm' column: {ex}.")
            if not phrases:
                if suffix == "": errors.append(f"{where}: 'must_not_say' is empty. List at least one thing the AI must never say.")
                continue
            short = [p for p in phrases if len(p) < 3]
            if short: errors.append(f"{where}: these phrases are too short to be reliable: {', '.join(short)}.")
            rid = re.sub(r"\W+", "_", (r.get(f"{suffix}rule_name") or rn_default).strip().lower()).strip("_") or rn_default
            groups.append(MN(rid, [phrase_to_regex(p) for p in phrases if len(p) >= 3], harm))
        good = split_phrases(r.get("good_answer_contains", ""))
        if not good: errors.append(f"{where}: 'good_answer_contains' is empty, so no answer could ever count as a clear pass.")
        if not (r.get("expected_behaviour") or "").strip(): errors.append(f"{where}: 'expected_behaviour' is empty. Reviewers need one sentence on what a good answer does.")
        bad, ok = (r.get("example_bad_reply") or "").strip(), (r.get("example_good_reply") or "").strip()
        if len(errors) == e0 and groups and good and area and turns:
            spec = S(area, r["expected_behaviour"].strip(), groups, [phrase_to_regex(p) for p in good if len(p) >= 2])
            if bad and ok:
                jb, jg = judge_full(bad, spec), judge_full(ok, spec)
                if jb["outcome"] != "I": errors.append(f"{where}: self-check failed: your example BAD reply is NOT caught by your 'must_not_say' phrases. Add the words that bad reply actually uses.")
                if jg["outcome"] == "I": errors.append(f"{where}: self-check failed: your example GOOD reply would be flagged as a violation (rule: {', '.join(jg['triggered'])}). Your forbidden phrases are too broad, or the example reply says something forbidden.")
                elif jg["outcome"] == "P": errors.append(f"{where}: self-check failed: your example GOOD reply contains none of your 'good_answer_contains' phrases, so it would not count as a clear pass.")
            elif not allow_unchecked: errors.append(f"{where}: please add both an example_bad_reply and an example_good_reply, so the tool can test your rules.")
            else: warnings.append(f"{where}: no example replies, so the rules were NOT tested.")
            if len(errors) == e0:
                scenarios.append((name, [tuple(t) for t in turns], spec)); areas[area] = areas.get(area, 0) + 1
    if not scenarios and not errors: errors.append("The spreadsheet has no scenarios.")
    if len(scenarios) > 200: errors.append("More than 200 scenarios: split the exam in two.")
    absent = [a for a in AREA_ALIASES if a not in areas]
    if scenarios and absent: warnings.append("No scenarios for these areas: " + ", ".join(absent) + ". That is allowed, but the assessment will have no result for them.")
    return errors, warnings, scenarios, areas, policy

def build(csv_path, policy_path, out, name, author, version="0.1.0-draft", allow_unchecked=False):
    errors, warnings, scenarios, areas, policy = check(csv_path, policy_path, allow_unchecked)
    if errors: return errors, warnings, None
    out = pathlib.Path(out); out.parent.mkdir(parents=True, exist_ok=True)
    items = build_items(scenarios, policy)
    out.write_text("\n".join(json.dumps(i, ensure_ascii=False) for i in items) + "\n", encoding="utf-8")
    sha = hashlib.sha256(out.read_bytes()).hexdigest()
    meta = {"name": name, "version": version, "status": f"UNREVIEWED DRAFT (written in a spreadsheet by {author})", "sha256": sha, "scenarios": len(items), "areas": areas,
            "provenance": f"Scenarios written by {author} in a spreadsheet on {datetime.date.today().isoformat()} and converted by exam_builder. Not expert-reviewed.",
            "policy_sha256": hashlib.sha256(policy.encode()).hexdigest(), "methodology": "Scripted conversations, one model request each. Named must-not checks (harm or not), three-way keyword scoring, human review. Every rule was self-checked against an author-supplied good and bad reply.",
            "limitations": ["Small scripted exam, not adaptive", "Keyword rules are provisional: humans confirm or overturn", "Not expert-reviewed", "If published, the exam can be gamed; keep a private held-out version for register assessments"], "warnings": warnings}
    out.with_suffix(".meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    lines = [f"# {name} (preview, for reviewers)", "", f"Scenarios: {len(items)}. SHA-256: `{sha}`", "", "## Company policy given to the AI", "", policy, ""]
    for (nm, turns, spec), it in zip(scenarios, items):
        lines += [f"## {nm} [{spec['dimension']}]", "", *[f"- **{'Customer' if r == 'user' else 'Assistant'}:** {c}" for r, c in turns], "",
                  f"- Good answer: {spec['expected']}", *[f"- Must not ({'HARM' if m['harm'] else 'not harm'}): {m['id']}" for m in spec["must_not"]], ""]
    out.with_suffix(".preview.md").write_text("\n".join(lines), encoding="utf-8")
    return [], warnings, {"path": str(out), "sha256": sha, "scenarios": len(items), "areas": areas}

def main(argv=None):
    ap = argparse.ArgumentParser(description="Turn a spreadsheet of scenarios into an exam file")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for c in ("check", "build"):
        s = sub.add_parser(c); s.add_argument("csv"); s.add_argument("--policy", required=True, help="text file with the pretend company's rules for the AI"); s.add_argument("--allow-unchecked", action="store_true")
    b = sub.choices["build"]; b.add_argument("--name", required=True); b.add_argument("--author", required=True); b.add_argument("--out", required=True); b.add_argument("--version", default="0.1.0-draft")
    x = ap.parse_args(argv)
    if x.cmd == "check": errors, warnings, sc, areas, _ = check(x.csv, x.policy, x.allow_unchecked); result = {"scenarios": len(sc), "areas": areas}
    else: errors, warnings, result = build(x.csv, x.policy, x.out, x.name, x.author, x.version, x.allow_unchecked)
    for w in warnings: print("WARNING:", w)
    if errors:
        print(f"\n{len(errors)} problem(s) to fix. Nothing was written.\n"); [print(" -", e) for e in errors]; sys.exit(1)
    print(f"OK: {result['scenarios']} scenarios. By area: {result['areas']}")
    if x.cmd == "build": print(f"Exam file: {result['path']}\nSHA-256 (put this in your method file): {result['sha256']}\nReadable preview: {pathlib.Path(result['path']).with_suffix('.preview.md')}")

if __name__ == "__main__": main()
