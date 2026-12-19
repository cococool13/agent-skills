#!/usr/bin/env python3
"""Minimal stdio client for Apple's Xcode MCP (`xcrun mcpbridge`). Xcode must be open.

  xcode_mcp.py tools                       # list tool names
  xcode_mcp.py schema <Tool>               # print inputSchema for a tool
  xcode_mcp.py call <Tool> '<json args>'   # call one tool, print result
  xcode_mcp.py script <file.json>          # run [[tool, args], ...] in one session, timing each
"""
import collections
import json
import queue
import re
import subprocess
import sys
import threading
import time

_EOF = object()
_PLACEHOLDER_RE = re.compile(r"%\(([^)]+)\)s")


def _substitute(obj, ctx):
    if not ctx:
        return obj
    if isinstance(obj, str):
        return _PLACEHOLDER_RE.sub(lambda m: str(ctx[m.group(1)]) if m.group(1) in ctx else m.group(0), obj)
    if isinstance(obj, list):
        return [_substitute(v, ctx) for v in obj]
    if isinstance(obj, dict):
        return {k: _substitute(v, ctx) for k, v in obj.items()}
    return obj


class Bridge:
    def __init__(self):
        self.p = subprocess.Popen(
            ["xcrun", "mcpbridge"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
        )
        self.q = queue.Queue()
        self.n = 0
        self._stderr = collections.deque(maxlen=100)
        threading.Thread(target=self._read_stdout, daemon=True).start()
        threading.Thread(target=self._read_stderr, daemon=True).start()
        try:
            self.req(
                "initialize",
                {
                    "protocolVersion": "2025-06-18",
                    "capabilities": {},
                    "clientInfo": {"name": "slim-sim", "version": "1"},
                },
            )
            self._send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        except Exception:
            self.close()
            raise

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        self.close()

    def _read_stdout(self):
        try:
            for line in self.p.stdout:
                try:
                    self.q.put(json.loads(line))
                except ValueError:
                    pass
        finally:
            self.q.put(_EOF)

    def _read_stderr(self):
        try:
            for line in self.p.stderr:
                self._stderr.append(line.rstrip("\n"))
        except Exception:
            pass

    def stderr_tail(self):
        return "\n".join(self._stderr).strip()

    def _send(self, m):
        if self.p.poll() is not None:
            raise RuntimeError(f"mcpbridge exited ({self.p.returncode}): {self.stderr_tail()}")
        try:
            self.p.stdin.write(json.dumps(m) + "\n")
            self.p.stdin.flush()
        except BrokenPipeError as exc:
            raise RuntimeError(f"mcpbridge pipe closed ({self.p.poll()}): {self.stderr_tail()}") from exc

    def req(self, method, params, timeout=900):
        self.n += 1
        req_id = self.n
        self._send({"jsonrpc": "2.0", "id": req_id, "method": method, "params": params})
        end = time.time() + timeout
        while time.time() < end:
            try:
                m = self.q.get(timeout=max(0.1, end - time.time()))
            except queue.Empty:
                break
            if m is _EOF:
                rc = self.p.poll()
                tail = self.stderr_tail()
                raise RuntimeError(f"mcpbridge stdout closed unexpectedly (rc={rc}): {tail or 'no stderr'}")
            if m.get("id") == req_id:
                if "error" in m:
                    raise RuntimeError(m["error"])
                return m["result"]
        raise TimeoutError(f"{method} timed out after {timeout}s; stderr: {self.stderr_tail()}")

    def call(self, name, args):
        return self.req("tools/call", {"name": name, "arguments": args})

    def close(self):
        try:
            if self.p.stdin and not self.p.stdin.closed:
                self.p.stdin.close()
        except OSError:
            pass
        if self.p.poll() is None:
            try:
                self.p.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.p.terminate()
                try:
                    self.p.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    self.p.kill()


def show(r):
    for c in r.get("content", []):
        if c.get("type") == "text":
            print(c["text"][:4000])
        else:
            print(f"[{c.get('type')} {c.get('mimeType', '')} {len(c.get('data', ''))} b64 chars]")
    if r.get("structuredContent"):
        print(json.dumps(r["structuredContent"])[:4000])


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__.strip())
    cmd = sys.argv[1]
    with Bridge() as b:
        if cmd == "tools":
            for t in b.req("tools/list", {})["tools"]:
                print(t["name"], "-", (t.get("description") or "").split("\n")[0][:110])
        elif cmd == "schema":
            if len(sys.argv) < 3:
                sys.exit("usage: xcode_mcp.py schema <Tool>")
            for t in b.req("tools/list", {})["tools"]:
                if t["name"] == sys.argv[2]:
                    print(json.dumps(t["inputSchema"], indent=1))
        elif cmd == "call":
            if len(sys.argv) < 3:
                sys.exit("usage: xcode_mcp.py call <Tool> '<json args>'")
            show(b.call(sys.argv[2], json.loads(sys.argv[3] if len(sys.argv) > 3 else "{}")))
        elif cmd == "script":
            if len(sys.argv) < 3:
                sys.exit("usage: xcode_mcp.py script <file.json>")
            t0 = time.time()
            ctx = {}
            with open(sys.argv[2], encoding="utf-8") as fh:
                steps = json.load(fh)
            for name, args in steps:
                args = _substitute(args, ctx)
                s = time.time()
                r = b.call(name, args)
                print(f"--- {name} {time.time() - s:.1f}s")
                show(r)
                sc = r.get("structuredContent") or {}
                ctx.update({k: v for k, v in sc.items() if isinstance(v, (str, int))})
            print(f"=== total {time.time() - t0:.1f}s")
        else:
            sys.exit(__doc__.strip())
