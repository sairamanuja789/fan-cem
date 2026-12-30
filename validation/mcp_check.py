"""Starts an MCP server the way an agent would, lists its tools and makes calls. Standard library only.
usage: mcp_check.py SERVER [TOOL '{"json": "arguments"}'] ...     prints one JSON line for the tool list and one for each call"""
import json, subprocess, sys, threading, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class Server:
    def __init__(self, name, limit=90):
        log = ROOT / "simulation/runs" / f"mcp-{name}.log"; log.parent.mkdir(parents=True, exist_ok=True)
        self.p = subprocess.Popen(["bash", str(ROOT / "scripts/mcp.sh"), name], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=open(log, "w"), text=True, bufsize=1)
        self.n = 0; self.timer = threading.Timer(limit, self.p.kill); self.timer.start()
        self.info = self.ask("initialize", dict(protocolVersion="2025-06-18", capabilities={}, clientInfo=dict(name="fan-check", version="1")))
        self.p.stdin.write(json.dumps(dict(jsonrpc="2.0", method="notifications/initialized")) + "\n")

    def ask(self, method, params):
        self.n += 1; self.p.stdin.write(json.dumps(dict(jsonrpc="2.0", id=self.n, method=method, params=params)) + "\n")
        for line in self.p.stdout:
            try: m = json.loads(line)
            except ValueError: continue
            if m.get("id") == self.n and "method" not in m:
                if "error" in m: raise RuntimeError(m["error"])
                return m["result"]
        raise RuntimeError("the server stopped or ran out of time; see simulation/runs/mcp-*.log")

    def call(self, tool, args):
        r = self.ask("tools/call", dict(name=tool, arguments=args))
        return not r.get("isError"), "\n".join(c.get("text", f"[{c['type']}]") for c in r["content"])

    def close(self):
        self.timer.cancel(); self.p.stdin.close()
        try: self.p.wait(15)
        except subprocess.TimeoutExpired: self.p.kill()


if __name__ == "__main__":
    name, *rest = sys.argv[1:]; t = time.time(); s = Server(name)
    try:
        tools = s.ask("tools/list", {})["tools"]; print(json.dumps(dict(server=name, info=s.info["serverInfo"], tools=[x["name"] for x in tools], seconds=round(time.time() - t, 1))))
        for tool, args in zip(rest[::2], rest[1::2]):
            t = time.time(); ok, text = s.call(tool, json.loads(args)); print(json.dumps(dict(call=tool, ok=ok, seconds=round(time.time() - t, 1), text=text[:1500])))
    finally: s.close()
