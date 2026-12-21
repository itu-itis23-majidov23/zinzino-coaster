#!/usr/bin/env python3
"""Drive the KiCAD-MCP-Server Python backend directly over stdin/stdout.

Usage:
    kicad_drive.py commands.json          # JSON array of {"command":..., "params":...}
    kicad_drive.py - < commands.json
Environment:
    KICAD_MCP_DIR  path to the KiCAD-MCP-Server checkout (default ~/tools/KiCAD-MCP-Server)

All commands run in ONE backend process, so project state (open project,
loaded board) carries across the list. Stops at the first failed command
unless the entry has "allow_fail": true. Prints a compact summary per command
and writes the full responses to <commands>.out.json next to the input file.
"""
import json, os, subprocess, sys, time

MCP_DIR = os.environ.get("KICAD_MCP_DIR", os.path.expanduser("~/tools/KiCAD-MCP-Server"))
PY = os.path.join(MCP_DIR, "venv", "bin", "python")
IFACE = os.path.join(MCP_DIR, "python", "kicad_interface.py")


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else "-"
    data = json.load(sys.stdin if src == "-" else open(src))
    cmds = data["commands"] if isinstance(data, dict) else data
    env = dict(os.environ, KICAD_BACKEND=os.environ.get("KICAD_BACKEND", "swig"), LOG_LEVEL=os.environ.get("LOG_LEVEL", "warn"))
    proc = subprocess.Popen([PY, IFACE], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=open("/tmp/kicad_drive.stderr.log", "a"), text=True, env=env, cwd=MCP_DIR)
    ready = proc.stdout.readline()
    if '"ready"' not in ready:
        print("backend did not report ready:", ready.strip(), file=sys.stderr)
    results = []
    failed = False
    for i, c in enumerate(cmds):
        cmd, params = c["command"], c.get("params", {})
        t0 = time.time()
        proc.stdin.write(json.dumps({"command": cmd, "params": params}) + "\n")
        proc.stdin.flush()
        line = proc.stdout.readline()
        while line and (not line.startswith("{")):
            line = proc.stdout.readline()
        try:
            resp = json.loads(line) if line else {"success": False, "error": "no response / backend exited"}
        except json.JSONDecodeError:
            resp = {"success": False, "error": "bad json: " + line[:200]}
        ok = resp.get("success", True) and not resp.get("error")
        results.append({"i": i, "command": cmd, "params": params, "response": resp})
        short = {k: v for k, v in resp.items() if k in ("message", "error", "errorDetails", "path", "projectPath", "schematicPath", "boardPath", "reference", "pin_location", "label_location", "count", "violations", "errors", "warnings", "summary")}
        print(f"[{i:03d}] {'OK ' if ok else 'ERR'} {cmd:32s} {c.get('label','')} {json.dumps(short, ensure_ascii=False)[:400]} ({time.time()-t0:.1f}s)")
        if not ok and not c.get("allow_fail"):
            failed = True
            print("   full:", json.dumps(resp, ensure_ascii=False)[:1500])
            break
    try:
        proc.stdin.close()
        proc.wait(timeout=20)
    except Exception:
        proc.kill()
    out = (src if src != "-" else "commands") + ".out.json"
    json.dump(results, open(out, "w"), indent=1, ensure_ascii=False)
    print(f"-> {len(results)}/{len(cmds)} commands run, responses in {out}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
