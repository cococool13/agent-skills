#!/usr/bin/env python3
"""Zero-dependency CLI wrapper for Exa and Parallel research APIs.

Commands:
    python3 "$HOME/.agents/skills/web-research-routing/scripts/research_api.py" exa-search "query" [--num-results 5] [--type auto] [--no-text]
    python3 "$HOME/.agents/skills/web-research-routing/scripts/research_api.py" exa-similar "https://example.com" [--num-results 5]
    python3 "$HOME/.agents/skills/web-research-routing/scripts/research_api.py" parallel-run "input prompt" [--processor base] [--confirm-expensive] [--timeout 180] [--no-wait]
    python3 "$HOME/.agents/skills/web-research-routing/scripts/research_api.py" --selftest

Safety:
- Checks EXA_API_KEY / PARALLEL_API_KEY upfront and never prints or logs key values.
- Guards Parallel expensive processors (pro, ultra) behind --confirm-expensive.
- Uses stdlib json + urllib.request (proper JSON encoding, zero third-party deps).
"""
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request

EXA_SEARCH_URL = "https://api.exa.ai/search"
EXA_SIMILAR_URL = "https://api.exa.ai/findSimilar"
PARALLEL_RUNS_URL = "https://api.parallel.ai/v1/tasks/runs"

CHEAP_PROCESSORS = {"lite", "base", "fast"}
EXPENSIVE_PROCESSORS = {"pro", "ultra"}


def require_env(var_name, env=None):
    source = os.environ if env is None else env
    val = source.get(var_name, "").strip()
    if not val:
        raise RuntimeError(f"Missing required environment variable: {var_name} (do not search for key files)")
    return val


def validate_parallel_processor(processor, confirm_expensive=False):
    proc = processor.strip().lower()
    if proc in EXPENSIVE_PROCESSORS and not confirm_expensive:
        raise ValueError(
            f"Processor '{proc}' is expensive. Use 'lite' or 'base' by default, "
            "or pass --confirm-expensive only when Cohen explicitly approved it."
        )
    if proc not in CHEAP_PROCESSORS and proc not in EXPENSIVE_PROCESSORS:
        raise ValueError(f"Unknown processor '{proc}'. Expected one of: lite, base, fast, pro, ultra.")
    return proc


def build_exa_search_payload(query, num_results=5, search_type="auto", include_text=True):
    payload = {
        "query": query,
        "type": search_type,
        "numResults": num_results,
    }
    if include_text:
        payload["contents"] = {"text": True}
    return payload


def build_exa_similar_payload(url, num_results=5, include_text=True):
    payload = {
        "url": url,
        "numResults": num_results,
    }
    if include_text:
        payload["contents"] = {"text": True}
    return payload


def build_parallel_run_payload(prompt, processor="base"):
    return {
        "input": prompt,
        "processor": processor,
    }


def _http_json(url, api_key, payload=None, method=None, timeout=60):
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "x-api-key": api_key,
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method=method or ("POST" if data is not None else "GET"),
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return resp.status, json.loads(raw) if raw.strip() else {}
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")[:400]
        raise RuntimeError(f"HTTP {e.code} from {url}: {body}") from None
    except urllib.error.URLError as e:
        raise RuntimeError(f"Network error calling {url}: {e.reason}") from None


def poll_parallel_result(run_id, fetcher, timeout_s=180, poll_interval_s=5, sleep_fn=time.sleep, clock_fn=time.monotonic):
    deadline = clock_fn() + timeout_s
    result_url = f"{PARALLEL_RUNS_URL}/{run_id}/result"
    while True:
        status_code, data = fetcher(result_url)
        state = str(data.get("status", "")).lower() if isinstance(data, dict) else ""
        if status_code == 200 and state not in ("queued", "running", "pending", "in_progress"):
            return data
        if state in ("failed", "error", "cancelled"):
            raise RuntimeError(f"Parallel run {run_id} ended with status '{state}': {json.dumps(data)[:300]}")
        remaining = deadline - clock_fn()
        if remaining <= 0:
            raise TimeoutError(f"Parallel run {run_id} timed out after {timeout_s}s (still {state or status_code})")
        sleep_fn(min(poll_interval_s, remaining))


def cmd_exa_search(args):
    key = require_env("EXA_API_KEY")
    payload = build_exa_search_payload(args.query, args.num_results, args.type, not args.no_text)
    _, data = _http_json(EXA_SEARCH_URL, key, payload=payload)
    print(json.dumps(data, indent=2))


def cmd_exa_similar(args):
    key = require_env("EXA_API_KEY")
    payload = build_exa_similar_payload(args.url, args.num_results, not args.no_text)
    _, data = _http_json(EXA_SIMILAR_URL, key, payload=payload)
    print(json.dumps(data, indent=2))


def cmd_parallel_run(args):
    proc = validate_parallel_processor(args.processor, args.confirm_expensive)
    key = require_env("PARALLEL_API_KEY")
    payload = build_parallel_run_payload(args.input, processor=proc)
    _, run_data = _http_json(PARALLEL_RUNS_URL, key, payload=payload)
    run_id = run_data.get("run_id") or run_data.get("id")
    if args.no_wait or not run_id:
        print(json.dumps(run_data, indent=2))
        return
    result = poll_parallel_result(
        run_id,
        fetcher=lambda u: _http_json(u, key, payload=None, method="GET"),
        timeout_s=args.timeout,
        poll_interval_s=args.poll_interval,
    )
    print(json.dumps(result, indent=2))


def run_selftest():
    # 1. Upfront env-var check fails cleanly without leaking values
    try:
        require_env("EXA_API_KEY", env={})
        assert False, "expected missing env error"
    except RuntimeError as e:
        assert "EXA_API_KEY" in str(e)

    fake_secret = "super-secret-value-123"
    assert require_env("EXA_API_KEY", env={"EXA_API_KEY": fake_secret}) == fake_secret

    # 2. Cost guard blocks pro/ultra without --confirm-expensive
    assert validate_parallel_processor("base") == "base"
    assert validate_parallel_processor("lite") == "lite"
    for p in ("pro", "ultra"):
        try:
            validate_parallel_processor(p, confirm_expensive=False)
            assert False, f"{p} should be blocked"
        except ValueError as e:
            assert "--confirm-expensive" in str(e)
        assert validate_parallel_processor(p, confirm_expensive=True) == p

    # 3. JSON payload builders handle quotes and special characters cleanly
    p1 = build_exa_search_payload('companies like "Linear" & Jira', num_results=3, include_text=True)
    assert json.loads(json.dumps(p1))["query"] == 'companies like "Linear" & Jira'
    assert p1["contents"] == {"text": True}

    p2 = build_exa_similar_payload("https://example.com/a?b=1&c=2", num_results=4, include_text=False)
    assert "contents" not in p2 and p2["numResults"] == 4

    p3 = build_parallel_run_payload("Compare pricing", processor="base")
    assert p3 == {"input": "Compare pricing", "processor": "base"}

    # 4. Async polling succeeds when run transitions running -> completed
    states = iter([(200, {"status": "running"}), (200, {"status": "completed", "output": {"ok": True}})])
    res = poll_parallel_result("run_123", fetcher=lambda _u: next(states), timeout_s=10, poll_interval_s=1, sleep_fn=lambda _s: None)
    assert res["output"]["ok"] is True

    # 5. Async polling times out cleanly
    now = [0.0]
    def fake_sleep(dt):
        now[0] += dt
    try:
        poll_parallel_result(
            "run_slow",
            fetcher=lambda _u: (200, {"status": "running"}),
            timeout_s=5,
            poll_interval_s=2,
            sleep_fn=fake_sleep,
            clock_fn=lambda: now[0],
        )
        assert False, "expected TimeoutError"
    except TimeoutError as e:
        assert "run_slow" in str(e)

    print("research_api.py selftest: OK (5 checks passed)")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Zero-dep Exa and Parallel research API helper.")
    ap.add_argument("--selftest", action="store_true", help="Run built-in self-tests and exit")
    sub = ap.add_subparsers(dest="cmd")

    p_es = sub.add_parser("exa-search", help="Run Exa semantic/auto search")
    p_es.add_argument("query")
    p_es.add_argument("--num-results", type=int, default=5)
    p_es.add_argument("--type", default="auto")
    p_es.add_argument("--no-text", action="store_true")

    p_sim = sub.add_parser("exa-similar", help="Find pages similar to a URL via Exa")
    p_sim.add_argument("url")
    p_sim.add_argument("--num-results", type=int, default=5)
    p_sim.add_argument("--no-text", action="store_true")

    p_par = sub.add_parser("parallel-run", help="Run a Parallel research task")
    p_par.add_argument("input")
    p_par.add_argument("--processor", default="base")
    p_par.add_argument("--confirm-expensive", action="store_true", help="Required for pro/ultra processors")
    p_par.add_argument("--timeout", type=int, default=180)
    p_par.add_argument("--poll-interval", type=int, default=5)
    p_par.add_argument("--no-wait", action="store_true")

    args = ap.parse_args()
    if args.selftest:
        sys.exit(run_selftest())
    if not args.cmd:
        ap.print_help()
        sys.exit(2)

    try:
        if args.cmd == "exa-search":
            cmd_exa_search(args)
        elif args.cmd == "exa-similar":
            cmd_exa_similar(args)
        elif args.cmd == "parallel-run":
            cmd_parallel_run(args)
    except (RuntimeError, ValueError, TimeoutError) as e:
        sys.stderr.write(f"error: {e}\n")
        sys.exit(2)


if __name__ == "__main__":
    main()
