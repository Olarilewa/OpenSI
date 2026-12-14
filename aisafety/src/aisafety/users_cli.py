import argparse
from sqlalchemy import text
from .db import engine
ROLES = ["registered", "developer", "evaluator", "researcher", "dataset_contributor", "reviewer", "platform_admin"]
def main():
    ap = argparse.ArgumentParser(description="Grant platform roles (run by the operator; roles live in OUR database, not in tokens)")
    s = ap.add_subparsers(dest="cmd", required=True)
    g = s.add_parser("grant"); g.add_argument("user_id"); g.add_argument("role", choices=ROLES); g.add_argument("--name", help="public display name used on signatures")
    s.add_parser("list")
    a = ap.parse_args()
    with engine.begin() as c:
        if a.cmd == "grant":
            c.execute(text("INSERT INTO user_platform_roles (user_id,role) VALUES (:u,:r) ON CONFLICT DO NOTHING"), dict(u=a.user_id, r=a.role))
            if a.name: c.execute(text("INSERT INTO profiles (id,display_name) VALUES (:u,:n) ON CONFLICT (id) DO UPDATE SET display_name=EXCLUDED.display_name"), dict(u=a.user_id, n=a.name))
            print("granted", a.role, "to", a.user_id)
        else:
            for r in c.execute(text("SELECT p.display_name, r.user_id, r.role FROM user_platform_roles r LEFT JOIN profiles p ON p.id=r.user_id ORDER BY r.user_id")): print(*r, sep=" | ")
if __name__ == "__main__": main()
