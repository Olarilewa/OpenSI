import argparse, json
from sqlalchemy import text
from .db import engine, jl
from .service_requests import STATUSES

def main():
    ap = argparse.ArgumentParser(description="OpenSI team: view and triage evaluation requests (operator tool; contains personal data)")
    s = ap.add_subparsers(dest="cmd", required=True)
    l = s.add_parser("list"); l.add_argument("--status", choices=STATUSES)
    sh = s.add_parser("show"); sh.add_argument("id", type=int)
    st = s.add_parser("set-status"); st.add_argument("id", type=int); st.add_argument("status", choices=STATUSES); st.add_argument("--note", required=True)
    a = ap.parse_args()
    with engine.begin() as c:
        if a.cmd == "list":
            q = "SELECT id,status,requester_type,name,organization,created_at FROM service_requests" + (" WHERE status=:s" if a.status else "") + " ORDER BY id DESC"
            for r in c.execute(text(q), dict(s=a.status) if a.status else {}): print(*r, sep=" | ")
        elif a.cmd == "show":
            r = c.execute(text("SELECT * FROM service_requests WHERE id=:i"), dict(i=a.id)).mappings().first()
            print(json.dumps(dict(r, evaluation_types=jl(r["evaluation_types"]), created_at=str(r["created_at"])), indent=2, ensure_ascii=False) if r else "no such request")
        else:
            n = c.execute(text("UPDATE service_requests SET status=:s, internal_note=:n WHERE id=:i"), dict(s=a.status, n=a.note, i=a.id)).rowcount
            print("updated" if n else "no such request")
if __name__ == "__main__": main()
