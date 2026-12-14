import pathlib, pglast
def test_all_migrations_parse():
    files = sorted(pathlib.Path("migrations").glob("*.sql")); assert len(files) >= 4
    for f in files: assert len(pglast.parse_sql(f.read_text())) >= 1, f.name        # syntax only; real execution is in tests/pg
def test_rls_enabled_in_migrations_for_sensitive_tables():
    sql = "\n".join(f.read_text() for f in sorted(pathlib.Path("migrations").glob("*.sql")))
    for t in ["evaluation_projects", "evaluation_runs", "evaluation_cases", "api_credentials", "datasets", "audit_logs", "user_platform_roles", "incidents", "assessments"]:
        assert f"ALTER TABLE {t} ENABLE ROW LEVEL SECURITY" in sql, t
