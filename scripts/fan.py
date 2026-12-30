#!/usr/bin/env python3
"""One command for the fan's engineering tools. Needs only standard Python; each tool runs in its own environment.

  status                   designs, revisions, installed tools, and which results are current
  build DESIGN             rebuild the CAD in memory and export copies for the other tools
  check DESIGN             geometry checks by agentcad and FreeCAD, two programs that share none of our CAD code
  regress                  prove the original fan is unchanged, still passes its checks, and every variant is still there
  strength DESIGN          textbook tests, then blade stress and vibration (FreeCAD + CalculiX)
  airflow bench            published test cases (OpenFOAM): a must before any fan result is believed
  motor                    what is known, assumed and missing about the motor
  render DESIGN            picture in Blender, from a copy of the CAD
  compare A B              two designs side by side
  view DESIGN              open the design on screen
  jobs | cancel JOB        what has run, what is running; stop one
  watch                    open the live page
  note TEXT                line shown at the top of the live page

DESIGN is original or a folder name in variants/. Options: --fresh (ignore kept results), --minutes N, --mesh MM.
Limits for every job: FAN_CPUS (default 6), FAN_MEMORY (default 6G). Results are kept in simulation/runs/DESIGN-REVISION/, so a
changed design can never pick up an old result."""
import argparse, hashlib, html, json, os, shutil, signal, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / "validation"))
from revision import DESIGNS, revision

RUNS = ROOT / "simulation/runs"; VENV = ROOT / "tools/venvs"; CAD = VENV / "cad/bin/python"
FREECAD = Path(os.environ.get("FREECAD_HOME", Path.home() / ".local/opt/freecad-26.3")) / "usr/bin/freecadcmd"
BLENDER = shutil.which("blender") or str(Path.home() / ".local/bin/blender")
FOAM = "opencfd/openfoam-default@sha256:33fb575aa9980d2bc42fd58c75ae698c489293ba30c991380fe3f899c622f319"      # OpenFOAM v2512
CPUS, MEMORY = os.environ.get("FAN_CPUS", "6"), os.environ.get("FAN_MEMORY", "6G")
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
load = lambda p: json.loads(Path(p).read_text()) if Path(p).exists() else None


def folder(design): return RUNS / f"{design}-{revision(design)}"
def digest(*x): return hashlib.sha256(json.dumps(x, default=str, sort_keys=True).encode()).hexdigest()[:16]
def filehash(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


# ------------------------------------------------------------------ jobs: limits, time budget, cancel, kept results
def job(name, where, argv, needs=(), minutes=10, container=False):
    """Run one tool with a time, CPU and memory limit. The same inputs and settings are not run twice. Returns True if it worked."""
    where = Path(where); where.mkdir(parents=True, exist_ok=True); rec = where / f"{name}.job.json"; log = where / f"{name}.log"
    key = digest([str(a).replace(str(ROOT), "") for a in argv], [filehash(p) for p in needs]); old = load(rec); minutes = ARGS.minutes or minutes
    if old and old["key"] == key and old["status"] == "done" and not ARGS.fresh:
        print(f"  kept   {name} (ran in {old['seconds']} s on {old['started'][:16]})"); return True
    unit = f"fan-{name}-{digest(str(where))[:6]}"; t = time.time()
    r = dict(name=name, where=str(where.relative_to(ROOT)), key=key, unit=unit, container=container, status="running", started=time.strftime("%Y-%m-%d %H:%M:%S"), limit_minutes=minutes, cpus=CPUS, memory=MEMORY)
    if container:
        cmd = ["docker", "run", "--rm", "--init", "--name", unit, "--network", "none", "--cpus", CPUS, "--memory", MEMORY.lower(), "--memory-swap", MEMORY.lower(), "-u", f"{os.getuid()}:{os.getgid()}", "-e", "HOME=/tmp",
               "-v", f"{where}:{where}", "-w", str(where), "--entrypoint", "bash", FOAM, "-c", "source /usr/lib/openfoam/openfoam2512/etc/bashrc; " + argv[0]]
    else:
        cmd = ["systemd-run", "--user", "--scope", "--quiet", "--collect", f"--unit={unit}", "-p", f"MemoryMax={MEMORY}", "-p", "MemorySwapMax=0", "-p", f"CPUQuota={int(CPUS) * 100}%", "nice", "-n", "10", *map(str, argv)]
    with open(log, "w") as f: p = subprocess.Popen(cmd, stdout=f, stderr=subprocess.STDOUT, cwd=ROOT, env=dict(os.environ, FAN_CPUS=CPUS))
    peak = cpu = 0; group = None; state = None
    while p.poll() is None:
        time.sleep(.5)
        try:
            pid = subprocess.run(["docker", "inspect", "-f", "{{.State.Pid}}", unit], capture_output=True, text=True).stdout.strip() if container and not group else p.pid
            if not group and str(pid) not in ("", "0"):
                g = Path("/sys/fs/cgroup") / Path(f"/proc/{pid}/cgroup").read_text().split("::")[1].strip().lstrip("/"); group = g if unit in str(g) or "docker-" in str(g) else None
            if group: peak = max(peak, int((group / "memory.peak").read_text())); cpu = int((group / "cpu.stat").read_text().split()[1]) / 1e6
        except (OSError, ValueError, IndexError): pass
        r.update(seconds=round(time.time() - t, 1), peak_mb=round(peak / 1e6), cpu_seconds=round(cpu, 1)); rec.write_text(json.dumps(r, indent=1)); page()
        if time.time() - t > minutes * 60: state = "out of time"; stop(r)
    r.update(status="done" if p.returncode == 0 else state or ("cancelled" if (load(rec) or {}).get("cancel") else "failed"), exit=p.returncode, seconds=round(time.time() - t, 1)); rec.write_text(json.dumps(r, indent=1)); page()
    print(f"  {r['status']:6s} {name}: {r['seconds']} s, {r['cpu_seconds'] if 'cpu_seconds' in r else 0} CPU s, {r.get('peak_mb', 0)} MB")
    if r["status"] != "done": print("    " + "\n    ".join(log.read_text(errors="replace").strip().splitlines()[-6:]))
    return r["status"] == "done"


def stop(r):
    subprocess.run(["docker", "stop", "-t", "5", r["unit"]] if r["container"] else ["systemctl", "--user", "stop", r["unit"] + ".scope"], capture_output=True)


def jobs(): return sorted((load(p) for p in RUNS.rglob("*.job.json")), key=lambda r: r["started"])


# ------------------------------------------------------------------ live page
def page():
    e = html.escape; notes = (RUNS / "notes.txt").read_text().strip().splitlines() if (RUNS / "notes.txt").exists() else []
    icon = {"done": "✅", "running": "⏳", "failed": "❌", "out of time": "⏱️", "cancelled": "⏹️"}; rows = ""
    for r in reversed(jobs()):
        tail = ""
        if r["status"] == "running":
            lines = [q for q in (ROOT / r["where"] / f"{r['name']}.log").read_text(errors="replace").splitlines() if q.strip()][-1:]
            tail = f"<div class=log>{e(lines[0][:160])}</div>" if lines else ""
        rows += f"<tr class='{r['status'].split()[0]}'><td>{icon.get(r['status'], '')} {e(r['name'])}{tail}</td><td>{e(Path(r['where']).name)}</td><td>{r.get('seconds', 0):.0f} s</td><td>{r.get('peak_mb', 0)} MB</td><td>{r['started'][11:16]}</td></tr>"
    pics = sorted((p for p in RUNS.rglob("*.png") if p.stat().st_size > 5000), key=lambda p: -p.stat().st_mtime)[:6]
    cards = "".join(f"<figure><a href='{p.relative_to(RUNS)}'><img src='{p.relative_to(RUNS)}?{int(p.stat().st_mtime)}'></a><figcaption>{e(p.stem.replace('-', ' '))}<br><small>{e(p.relative_to(RUNS).parts[0])}</small></figcaption></figure>" for p in pics)
    tmp = RUNS / f".live-{os.getpid()}.html"
    tmp.write_text(f"""<!doctype html><meta charset=utf-8><meta http-equiv=refresh content=4><title>Fan engineering: live</title><style>
:root{{color-scheme:light dark;--b:#fbfaf8;--f:#1d2226;--m:#6b747c;--l:#dedbd5;--c:#fff}}@media(prefers-color-scheme:dark){{:root{{--b:#15181b;--f:#e8eaec;--m:#98a2ab;--l:#2d3338;--c:#1d2125}}}}
body{{font:16px/1.5 system-ui,sans-serif;background:var(--b);color:var(--f);max-width:1040px;margin:32px auto;padding:0 20px}}h1{{font-size:24px;margin:0}}h2{{font-size:17px;margin:32px 0 8px}}small,.m{{color:var(--m)}}
.now{{background:var(--c);border:1px solid var(--l);border-radius:10px;padding:14px 18px;margin:18px 0;font-size:18px}}ol{{padding-left:22px}}table{{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}}
td,th{{text-align:left;padding:7px 10px;border-bottom:1px solid var(--l);vertical-align:top}}th{{color:var(--m);font-weight:500}}.running td{{background:var(--c)}}.log{{font:12px/1.4 ui-monospace,monospace;color:var(--m);overflow-wrap:anywhere}}
.p{{display:grid;grid-template-columns:repeat(auto-fill,minmax(290px,1fr));gap:16px}}figure{{margin:0;background:var(--c);border:1px solid var(--l);border-radius:10px;overflow:hidden}}img{{width:100%;aspect-ratio:4/3;object-fit:contain;display:block;background:#fff}}figcaption{{padding:8px 12px}}</style>
<h1>Fan engineering: live</h1><div class=m>Updated {time.strftime('%H:%M:%S')}. This page refreshes itself.</div>
<div class=now><b>Now:</b> {e(notes[-1]) if notes else 'nothing is running'}</div>{'<details><summary>Earlier steps</summary><ol>' + ''.join(f'<li>{e(n)}</li>' for n in notes[:-1]) + '</ol></details>' if len(notes) > 1 else ''}
<h2>Jobs</h2><table><tr><th>Job<th>Design and revision<th>Time<th>Memory<th>Started</tr>{rows}</table><h2>Latest pictures</h2><div class=p>{cards or '<span class=m>none yet</span>'}</div>""")
    tmp.replace(RUNS / "live.html")


# ------------------------------------------------------------------ commands
def build(design):
    d = folder(design) / "cad"
    if (d / "geometry.json").exists() and not ARGS.fresh: return d
    print(f"{design}, revision {revision(design)}: building")
    if not job("build-cad", folder(design), [CAD, ROOT / "validation/geometry.py", "export", design, d], [ROOT / "validation/geometry.py"], 4): sys.exit(1)
    return d


def check(design):
    d = build(design); f = folder(design); v = ROOT / "validation"
    ok = job("agentcad", f, [sys.executable, v / "agentcad_check.py", d, f / "agentcad.json"], [v / "agentcad_check.py", d / "geometry.json"], 6)
    n = 4
    with ThreadPoolExecutor(n) as pool: ok &= all(pool.map(lambda i: job(f"freecad-{i + 1}of{n}", f, [FREECAD, v / "freecad_check.py", "--pass", d, f / f"freecad-{i}.json", i, n], [v / "freecad_check.py", d / "geometry.json"], 6), range(n)))
    if not ok: sys.exit(1)
    a, c = load(f / "agentcad.json"), [load(f / f"freecad-{i}.json") for i in range(n)]
    out = dict(design=design, revision=revision(design), agentcad=dict(tool=a["tool"], parts=a["parts"], problems=a["problems"]),
               freecad=dict(tool=c[0]["tool"], parts=c[0]["parts"], problems=c[0]["problems"], overlaps=sum((x["overlaps"] for x in c), []), pairs_tested=sum(x["solid_pairs_tested"] for x in c), imbalance_g_mm=c[0]["imbalance_g_mm"], rotating_g=c[0]["rotating_g"]))
    (f / "check.json").write_text(json.dumps(out, indent=1) + "\n"); print(json.dumps(out, indent=1)); page(); return out


def strength(design):
    d = build(design); s = ROOT / "simulation/structural/fem.py"; f = folder(design); rpm = max(x["rpm"] for x in load(DESIGNS[design] / "architecture/parameters.json")["speeds"]); mesh = ARGS.mesh or 10
    fem = lambda case, out, r, m, lim: job(case if case != "blade" else f"blade-strength-{m:g}mm", out, [FREECAD, s, "--pass", case, d, out / (case if case != "blade" else f"strength-{m:g}mm"), r, m], [s, d / "geometry.json"], lim)
    b = RUNS / "benchmarks"
    if not (fem("bench-beam", b, 0, 4, 2) and fem("bench-ring", b, 10000, 5, 2)): sys.exit("The textbook tests did not run")
    checks = [c for k in ("bench-beam", "bench-ring") for c in load(b / k / "result.json")["checks"]]
    for c in checks: print(f"  {'pass' if c['ok'] else 'FAIL'}   {c['name']}: {c['fem']:g} {c['unit']}, theory {c['theory']:g} ({c['error_percent']:+.2f}%)")
    if not all(c["ok"] for c in checks): sys.exit("A textbook test failed, so the fan is not simulated")
    if design != "original": sys.exit("Only the original's blade and arm are set up; a variant with another blade joint needs its own supports in fem.py")
    if fem("blade", f, rpm, mesh, 15): print(json.dumps(load(f / f"strength-{mesh:g}mm/result.json"), indent=1))


def main():
    global ARGS
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, usage="scripts/fan.py COMMAND [DESIGN ...] [options]")
    p.add_argument("command"); p.add_argument("args", nargs="*"); p.add_argument("--fresh", action="store_true"); p.add_argument("--minutes", type=float); p.add_argument("--mesh", type=float); ARGS = p.parse_args(); a = ARGS.args; RUNS.mkdir(parents=True, exist_ok=True)
    def design(i=0):
        if len(a) <= i or a[i] not in DESIGNS: sys.exit(f"Give a design: {', '.join(DESIGNS)}")
        return a[i]
    c = ARGS.command
    if c == "build": print(build(design()))
    elif c == "check": check(design())
    elif c == "strength": strength(design())
    elif c == "jobs":
        for r in jobs(): print(f"{r['status']:12s} {r['started'][5:16]}  {r.get('seconds', 0):7.1f} s  {r.get('peak_mb', 0):6d} MB  {r['name']:26s} {r['where']}")
    elif c == "cancel":
        hit = [r for r in jobs() if r["status"] == "running" and a and a[0] in r["name"]]
        for r in hit: q = ROOT / r["where"] / f"{r['name']}.job.json"; q.write_text(json.dumps(dict(r, cancel=True))); stop(r); print("stopped", r["name"])
        if not hit: print("No running job has that name")
    elif c == "note":
        with open(RUNS / "notes.txt", "a") as f: f.write(" ".join(a) + "\n")
        page()
    elif c == "watch": page(); subprocess.Popen(["xdg-open", str(RUNS / "live.html")], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    else: p.print_help(); sys.exit(2)


if __name__ == "__main__": main()
