import json, sys
from .runner import run_task, render_markdown
def main():
    if len(sys.argv) < 3: sys.exit("usage: python -m aisafety.cli <task> <provider/model> [--json]")
    print(f"Running {sys.argv[1]} on {sys.argv[2]} ... (Ctrl+C to stop; set $env:AISAFETY_DISPLAY=\"plain\" for live progress)", file=sys.stderr)
    r = run_task(sys.argv[1], sys.argv[2])
    if r["status"] != "success": sys.exit(f"run failed: {r.get('error')}\nhint: {r.get('hint')}\ncauses: {r.get('causes')}")
    print(json.dumps(r, indent=2) if "--json" in sys.argv else render_markdown(r, sys.argv[2]))
if __name__ == "__main__": main()
