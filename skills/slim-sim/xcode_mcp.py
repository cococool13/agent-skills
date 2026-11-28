#!/usr/bin/env python3
"""Minimal stdio client for Apple's Xcode MCP (`xcrun mcpbridge`). Xcode must be open.

  xcode_mcp.py tools                       # list tool names
  xcode_mcp.py call <Tool> '<json args>'   # call one tool, print result
  xcode_mcp.py script <file.json>          # run [[tool, args], ...] in one session, timing each
"""
import json, subprocess, sys, time, threading, queue

class Bridge:
    def __init__(self):
        self.p = subprocess.Popen(["xcrun", "mcpbridge"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL, text=True, bufsize=1)
        self.q, self.n = queue.Queue(), 0
        threading.Thread(target=self._read, daemon=True).start()
        self.req("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                "clientInfo": {"name": "slim-sim", "version": "1"}})
        self._send({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def _read(self):
        for line in self.p.stdout:
            try: self.q.put(json.loads(line))
            except ValueError: pass

    def _send(self, m):
        self.p.stdin.write(json.dumps(m) + "\n"); self.p.stdin.flush()

    def req(self, method, params, timeout=900):
        self.n += 1; i = self.n
        self._send({"jsonrpc": "2.0", "id": i, "method": method, "params": params})
        end = time.time() + timeout
        while time.time() < end:
            m = self.q.get(timeout=max(1, end - time.time()))
            if m.get("id") == i:
                if "error" in m: raise RuntimeError(m["error"])
                return m["result"]
        raise TimeoutError(method)

    def call(self, name, args):
        return self.req("tools/call", {"name": name, "arguments": args})

def show(r):
    for c in r.get("content", []):
        if c.get("type") == "text": print(c["text"][:4000])
        else: print(f"[{c.get('type')} {c.get('mimeType','')} {len(c.get('data',''))} b64 chars]")
    if r.get("structuredContent"): print(json.dumps(r["structuredContent"])[:4000])

if __name__ == "__main__":
    b = Bridge(); cmd = sys.argv[1]
    if cmd == "tools":
        for t in b.req("tools/list", {})["tools"]:
            print(t["name"], "-", (t.get("description") or "").split("\n")[0][:110])
    elif cmd == "schema":
        for t in b.req("tools/list", {})["tools"]:
            if t["name"] == sys.argv[2]: print(json.dumps(t["inputSchema"], indent=1))
    elif cmd == "call":
        show(b.call(sys.argv[2], json.loads(sys.argv[3] if len(sys.argv) > 3 else "{}")))
    elif cmd == "script":
        t0 = time.time(); ctx = {}
        for name, args in json.load(open(sys.argv[2])):
            args = json.loads(json.dumps(args) % ctx) if ctx else args
            s = time.time(); r = b.call(name, args)
            print(f"--- {name} {time.time()-s:.1f}s"); show(r)
            sc = r.get("structuredContent") or {}
            ctx.update({k: v for k, v in sc.items() if isinstance(v, (str, int))})
        print(f"=== total {time.time()-t0:.1f}s")
