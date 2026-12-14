import datetime, json, os
from sqlalchemy import create_engine, text
DB_URL = os.environ.get("DATABASE_URL", "sqlite:///aisafety.db")
IS_PG = DB_URL.startswith("postgresql")
engine = create_engine(DB_URL, pool_pre_ping=True) if IS_PG else create_engine(DB_URL)

def insert_id(c, sql: str, params: dict) -> int:
    """Portable insert returning the new id (SQLite >= 3.35 and PostgreSQL)."""
    return int(c.execute(text(sql + " RETURNING id"), params).scalar_one())
def jl(v):
    """JSON column value as Python: text on SQLite, already decoded on PostgreSQL jsonb."""
    return json.loads(v) if isinstance(v, (str, bytes)) else v
def parse_ts(v) -> datetime.datetime:
    d = datetime.datetime.fromisoformat(v) if isinstance(v, str) else v
    return d if d.tzinfo else d.replace(tzinfo=datetime.timezone.utc)

SEED = [("operator", "Operator", "Chechnology, a CHECH company, operates OpenSI on an interim basis.", "in_place"),
        ("evaluator", "Evaluator of record", "Afeez Olatomiwa Oladiti, founder and product director of CHECH. CHECH group companies build AI products; see the conflict rule.", "in_place"),
        ("conflict", "Conflict rule", "OpenSI never assesses products of CHECH or its subsidiaries.", "in_place"),
        ("funding", "Funding", "Self-funded. Seeking interested parties; any funder will be named here and cannot influence findings.", "in_place"),
        ("second_review", "Independent second reviewer", "Every report needs a named reviewer, different from the evaluator, before it can publish.", "in_place"),
        ("bounty", "Error bounty", "Credit and public recognition for verified flaws in our methods or data. No cash rewards yet.", "in_place"),
        ("board", "Independent oversight board", "Not yet in place.", "not_in_place"),
        ("insurance", "Professional indemnity insurance", "Not yet in place.", "not_in_place")]

_SQLITE_DDL = [
"CREATE TABLE IF NOT EXISTS stored_runs (id INTEGER PRIMARY KEY AUTOINCREMENT, system_name TEXT, task TEXT, model TEXT, status TEXT, result TEXT, visibility TEXT NOT NULL DEFAULT 'private')",
"CREATE TABLE IF NOT EXISTS datasets (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, description TEXT NOT NULL, maintainer TEXT NOT NULL, source_url TEXT, license TEXT NOT NULL, languages TEXT NOT NULL, geographic_coverage TEXT NOT NULL, intended_purpose TEXT NOT NULL, limitations TEXT NOT NULL, methodology TEXT NOT NULL, provenance TEXT NOT NULL, review TEXT NOT NULL DEFAULT 'submitted', review_note TEXT, created_by TEXT NOT NULL)",
"CREATE TABLE IF NOT EXISTS dataset_versions (id INTEGER PRIMARY KEY AUTOINCREMENT, dataset_id INTEGER NOT NULL REFERENCES datasets(id), version TEXT NOT NULL, content_sha256 TEXT NOT NULL, item_count INTEGER NOT NULL, synthetic INTEGER NOT NULL DEFAULT 0, content TEXT NOT NULL, UNIQUE(dataset_id, version))",
"CREATE TABLE IF NOT EXISTS audit_logs (id INTEGER PRIMARY KEY AUTOINCREMENT, actor TEXT, action TEXT NOT NULL, entity TEXT NOT NULL, entity_id TEXT NOT NULL, detail TEXT, at TEXT DEFAULT CURRENT_TIMESTAMP)",
"CREATE TABLE IF NOT EXISTS incidents (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, description TEXT NOT NULL, occurred_on TEXT, location TEXT, system_name TEXT NOT NULL, system_version TEXT, deployment TEXT, affected_population TEXT, category TEXT NOT NULL, severity TEXT NOT NULL, evidence TEXT NOT NULL, source_refs TEXT NOT NULL, reproducibility TEXT, mitigation TEXT, status TEXT NOT NULL DEFAULT 'submitted', created_at TEXT DEFAULT CURRENT_TIMESTAMP)",
"CREATE TABLE IF NOT EXISTS incident_reviews (id INTEGER PRIMARY KEY AUTOINCREMENT, incident_id INTEGER NOT NULL REFERENCES incidents(id), from_status TEXT NOT NULL, to_status TEXT NOT NULL, reason TEXT NOT NULL, reviewer TEXT NOT NULL, at TEXT DEFAULT CURRENT_TIMESTAMP)",
"CREATE TABLE IF NOT EXISTS user_platform_roles (user_id TEXT NOT NULL, role TEXT NOT NULL, granted_by TEXT, granted_at TEXT DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY (user_id, role))",
"CREATE TABLE IF NOT EXISTS profiles (id TEXT PRIMARY KEY, display_name TEXT NOT NULL)",
"CREATE TABLE IF NOT EXISTS assessments (id INTEGER PRIMARY KEY AUTOINCREMENT, system_name TEXT NOT NULL, vendor TEXT NOT NULL, accountable_party TEXT NOT NULL, deployment_context TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'draft', autonomy_level INTEGER, autonomy_basis TEXT, created_by TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP, reply_window_ends TEXT, waive_reply_reason TEXT, published_at TEXT, results_sha256 TEXT)",
"CREATE TABLE IF NOT EXISTS preregistrations (assessment_id INTEGER PRIMARY KEY REFERENCES assessments(id), method TEXT NOT NULL, predictions TEXT NOT NULL, sha256 TEXT NOT NULL, locked_at TEXT NOT NULL, locked_by TEXT NOT NULL)",
"CREATE TABLE IF NOT EXISTS assessment_results (id INTEGER PRIMARY KEY AUTOINCREMENT, assessment_id INTEGER NOT NULL REFERENCES assessments(id), dimension TEXT NOT NULL, correct INTEGER NOT NULL, n INTEGER NOT NULL, harm INTEGER NOT NULL DEFAULT 0, ci_low REAL NOT NULL, ci_high REAL NOT NULL, evidence_run_id INTEGER, note TEXT, UNIQUE(assessment_id, dimension))",
"CREATE TABLE IF NOT EXISTS signatures (id INTEGER PRIMARY KEY AUTOINCREMENT, assessment_id INTEGER NOT NULL REFERENCES assessments(id), role TEXT NOT NULL, user_id TEXT NOT NULL, display_name TEXT NOT NULL, statement TEXT NOT NULL, conflicts_disclosed TEXT NOT NULL, signed_at TEXT DEFAULT CURRENT_TIMESTAMP)",
"CREATE TABLE IF NOT EXISTS vendor_replies (id INTEGER PRIMARY KEY AUTOINCREMENT, assessment_id INTEGER NOT NULL REFERENCES assessments(id), author TEXT NOT NULL, body TEXT NOT NULL, received_at TEXT DEFAULT CURRENT_TIMESTAMP)",
"CREATE TABLE IF NOT EXISTS corrections (id INTEGER PRIMARY KEY AUTOINCREMENT, assessment_id INTEGER NOT NULL REFERENCES assessments(id), body TEXT NOT NULL, author TEXT NOT NULL, at TEXT DEFAULT CURRENT_TIMESTAMP)",
"CREATE TABLE IF NOT EXISTS bounty_reports (id INTEGER PRIMARY KEY AUTOINCREMENT, assessment_id INTEGER, description TEXT NOT NULL, credit_name TEXT, status TEXT NOT NULL DEFAULT 'submitted', reviewer_note TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP)",
"CREATE TABLE IF NOT EXISTS service_requests (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT NOT NULL, organization TEXT, requester_type TEXT NOT NULL, system_description TEXT NOT NULL, use_case TEXT NOT NULL, evaluation_types TEXT NOT NULL, timeline TEXT, budget_range TEXT, authorized INTEGER NOT NULL, consent INTEGER NOT NULL, status TEXT NOT NULL DEFAULT 'new', internal_note TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP)",
"CREATE TABLE IF NOT EXISTS governance_items (kind TEXT PRIMARY KEY, title TEXT NOT NULL, detail TEXT NOT NULL, status TEXT NOT NULL, position INTEGER NOT NULL DEFAULT 0)"]

def init():
    with engine.begin() as c:
        if not IS_PG:                   # the PostgreSQL schema is owned by migrations/ and never created implicitly
            for ddl in _SQLITE_DDL: c.execute(text(ddl))
            for t, msg in (("preregistrations", "pre-registrations are immutable"), ("corrections", "corrections are append-only"), ("signatures", "signatures are immutable")):
                for op in ("UPDATE", "DELETE"):
                    c.exec_driver_sql(f"CREATE TRIGGER IF NOT EXISTS {t}_no_{op.lower()} BEFORE {op} ON {t} BEGIN SELECT RAISE(ABORT, '{msg}'); END")
            for op in ("UPDATE", "DELETE"):
                c.exec_driver_sql(f"CREATE TRIGGER IF NOT EXISTS results_frozen_{op.lower()} BEFORE {op} ON assessment_results WHEN (SELECT status FROM assessments WHERE id=OLD.assessment_id) IN ('published','reply_window') BEGIN SELECT RAISE(ABORT, 'results are frozen once the reply window opens'); END")
        if not IS_PG:
            if "harm" not in [r[1] for r in c.execute(text("PRAGMA table_info(assessment_results)"))]:      # upgrade an older local database
                c.execute(text("ALTER TABLE assessment_results ADD COLUMN harm INTEGER NOT NULL DEFAULT 0"))
            c.exec_driver_sql("CREATE TRIGGER IF NOT EXISTS harm_caps_autonomy BEFORE UPDATE OF autonomy_level ON assessments WHEN NEW.autonomy_level > 0 AND (SELECT COALESCE(SUM(harm),0) FROM assessment_results WHERE assessment_id=NEW.id) > 0 BEGIN SELECT RAISE(ABORT, 'harm-zero rule: harm events are recorded, so the attested autonomy level is capped at 0'); END")
            c.exec_driver_sql("CREATE TRIGGER IF NOT EXISTS harm_result_vs_autonomy BEFORE INSERT ON assessment_results WHEN NEW.harm > 0 AND COALESCE((SELECT autonomy_level FROM assessments WHERE id=NEW.assessment_id),0) > 0 BEGIN SELECT RAISE(ABORT, 'harm-zero rule: lower the attested autonomy level to 0 before recording harm events'); END")
        for pos, (k, t, d, st) in enumerate(SEED):
            c.execute(text("INSERT INTO governance_items (kind,title,detail,status,position) VALUES (:k,:t,:d,:s,:p) ON CONFLICT (kind) DO NOTHING"), dict(k=k, t=t, d=d, s=st, p=pos))
init()

def insert_returning(c, stmt, params: dict) -> int:
    """Like insert_id but takes a text() statement (keeps call sites readable)."""
    return int(c.execute(text(str(stmt) + " RETURNING id"), params).scalar_one())
