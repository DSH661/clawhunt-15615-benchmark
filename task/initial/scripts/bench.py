#!/usr/bin/env python3
"""Deterministic-ish benchmark for Gearworks (headless Chrome + PlayCanvas WebGL via Playwright).

Metrics
  start_level_ms        : wall time of Gearworks.startLevel(5) incl. PlayCanvas board rebuild + render (avg of 3)
  ticks_2000_ms         : wall time of Gearworks.stepTicks(2000)
  snapshot_1000_ms      : wall time of 1000 x getState()
  raf_median/p95/max_ms : requestAnimationFrame intervals over 120 frames while playing level 5

Usage: python scripts/bench.py [--root DIR] [--out FILE]
"""
import argparse
import functools
import http.server
import json
import os
import platform
import socket
import socketserver
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_ROOT = os.path.dirname(HERE)


class _Handler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *args):
        pass


class _Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def _free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def find_browser():
    env = os.environ.get("LV_BROWSER")
    cands = [env] if env else []
    cands += [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        "/usr/bin/google-chrome", "/usr/bin/google-chrome-stable", "/usr/bin/chromium", "/usr/bin/chromium-browser",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    ]
    for c in cands:
        if c and os.path.exists(c):
            return c
    return None


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=DEFAULT_ROOT)
    ap.add_argument("--out", default="")
    args = ap.parse_args(argv)

    root = os.path.abspath(args.root)
    port = _free_port()
    srv = _Server(("127.0.0.1", port), functools.partial(_Handler, directory=root))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    time.sleep(0.2)

    from playwright.sync_api import sync_playwright

    result = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "root": root,
        "env": {"python": platform.python_version(), "os": platform.platform()},
        "metrics": {},
        "console_errors": [],
    }
    try:
        with sync_playwright() as p:
            exe = find_browser()
            kw = {"headless": True, "args": ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--disable-gpu-sandbox"]}
            if exe:
                kw["executable_path"] = exe
            browser = p.chromium.launch(**kw)
            result["env"]["browser"] = "Chrome/" + browser.version
            result["env"]["browser_path"] = exe or "(playwright bundled)"
            page = browser.new_page(viewport={"width": 1280, "height": 800})
            errors = []
            page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(f"http://127.0.0.1:{port}/index.html?manual=1", wait_until="load")
            page.wait_for_function("() => !!(window.Gearworks && window.Gearworks.version)", timeout=30000)
            page.wait_for_timeout(300)
            m = result["metrics"]
            m["start_level_ms"] = page.evaluate(
                """() => { const G = window.Gearworks; G.startLevel(5); const t0 = performance.now();
                for (let i = 0; i < 3; i++) { G.startLevel(1); G.startLevel(5); }
                const t1 = performance.now(); return +( (t1 - t0) / 6 ).toFixed(3); }""")
            m["ticks_2000_ms"] = page.evaluate(
                """() => { const G = window.Gearworks; const t0 = performance.now(); G.stepTicks(2000); const t1 = performance.now();
                return +(t1 - t0).toFixed(3); }""")
            m["snapshot_1000_ms"] = page.evaluate(
                """() => { const G = window.Gearworks; const t0 = performance.now(); let x = 0;
                for (let i = 0; i < 1000; i++) x += G.getState().tick; const t1 = performance.now(); return +(t1 - t0).toFixed(3); }""")
            m["raf"] = page.evaluate(
                """() => new Promise(res => { const ts = []; let last = performance.now();
                function f(now) { ts.push(now - last); last = now;
                  if (ts.length < 120) requestAnimationFrame(f);
                  else { const s = ts.slice().sort((a, b) => a - b); res({ median_ms: +s[60].toFixed(3), p95_ms: +s[Math.floor(s.length * 0.95)].toFixed(3), max_ms: +s[s.length - 1].toFixed(3) }); } }
                requestAnimationFrame(f); })""")
            st = page.evaluate("() => window.Gearworks.getState()")
            m["state_summary"] = {"state": st["state"], "level": st["level"], "cols": st["cols"], "rows": st["rows"], "moves": st["moves"]}
            result["console_errors"] = errors
            browser.close()
    finally:
        srv.shutdown()
        srv.server_close()

    text = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text + "\n")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
