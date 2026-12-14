import argparse, json, sys
from sqlalchemy import text
from .db import engine
from .publicapi import save_run

def main():
    ap = argparse.ArgumentParser(description="Manage stored evaluation runs (private by default; publishing is an explicit human decision)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("save"); s.add_argument("result_json"); s.add_argument("--system-name", required=True)
    p = sub.add_parser("publish"); p.add_argument("run_id", type=int)
    u = sub.add_parser("unpublish"); u.add_argument("run_id", type=int)
    sub.add_parser("list")
    a = ap.parse_args()
    if a.cmd == "save":
        r = json.load(open(a.result_json, encoding="utf-8"))
        if r.get("status") != "success": sys.exit("only successful, complete runs can be saved")
        print("saved as private run", save_run(a.system_name, r))
    elif a.cmd in ("publish", "unpublish"):
        with engine.begin() as c:
            n = c.execute(text("UPDATE stored_runs SET visibility=:v WHERE id=:i"), dict(v="public" if a.cmd == "publish" else "private", i=a.run_id)).rowcount
        print(f"run {a.run_id}: {a.cmd}ed" if n else "no such run")
    else:
        with engine.begin() as c:
            for r in c.execute(text("SELECT id,system_name,task,model,status,visibility FROM stored_runs ORDER BY id")): print(*r, sep=" | ")
if __name__ == "__main__": main()
