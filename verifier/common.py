# -*- coding: utf-8 -*-
"""Shared infrastructure for the independent Gearworks verifier.

The verifier talks to the game ONLY through:
  * the documented public contract `window.Gearworks` (getState / startLevel / toTitle /
    openLevels / closeLevels / resetProgress / stepTicks / resumeClock / isManualClock),
  * real (or synthesized) window keydown events (`event.code`),
  * DOM text/attributes, localStorage and Playwright screenshots of the WebGL canvas
    (decoded by the built-in pure-Python PNG decoder, no PIL needed).

It never imports, reads or patches files of the implementation under test.
The rules model + BFS solver live in `gwmodel.py` (independent restatement of the spec).
"""
import functools
import http.server
import json
import os
import socket
import socketserver
import threading
import time
import platform

import pngmini

HERE = os.path.dirname(os.path.abspath(__file__))
PKG_ROOT = os.path.dirname(HERE)
GOLDENS_PATH = os.path.join(HERE, "goldens.json")

BROWSER_ARGS = ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--disable-gpu-sandbox", "--disable-dev-shm-usage"]
PROGRESS_KEY = "gw.progress.v1"
NLEVELS = 5

KEY_FOR_DIR = {
    "up": "ArrowUp", "down": "ArrowDown", "left": "ArrowLeft", "right": "ArrowRight",
}
KEY_FOR_DIR_WASD = {
    "up": "KeyW", "down": "KeyS", "left": "KeyA", "right": "KeyD",
}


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


class StaticServer:
    def __init__(self, root):
        self.root = os.path.abspath(root)
        self.port = _free_port()
        self.srv = _Server(("127.0.0.1", self.port), functools.partial(_Handler, directory=self.root))
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        time.sleep(0.25)

    @property
    def url(self):
        return f"http://127.0.0.1:{self.port}"

    def close(self):
        self.srv.shutdown()
        self.srv.server_close()


class GamePage:
    """One browser tab bound to the Gearworks DOM/WebGL canvas and contract."""

    def __init__(self, page, base_url, console_log):
        self.page = page
        self.base_url = base_url
        self.console = console_log

    # ---- navigation
    def open(self, query="", wait_ms=180):
        self.page.goto(self.base_url + "/index.html" + query, wait_until="load")
        self.page.wait_for_function("() => !!(window.Gearworks && window.Gearworks.version)", timeout=30000)
        self.page.wait_for_timeout(wait_ms)
        return self

    def reload(self, wait_ms=180):
        self.page.reload(wait_until="load")
        self.page.wait_for_function("() => !!(window.Gearworks && window.Gearworks.version)", timeout=30000)
        self.page.wait_for_timeout(wait_ms)
        return self

    # ---- contract
    def st(self):
        return self.page.evaluate("() => window.Gearworks.getState()")

    def call(self, name, *args):
        return self.page.evaluate("([n, a]) => window.Gearworks[n](...a)", [name, list(args)])

    def start_level(self, n):
        return self.call("startLevel", n)

    def step_ticks(self, n=0):
        return self.call("stepTicks", n)

    def manual(self):
        """Switch to the manual clock (tick frozen unless stepTicks)."""
        self.page.evaluate("() => { window.Gearworks.stepTicks(0); }")

    # ---- input
    def press(self, code):
        self.page.keyboard.press(code)

    def key_down(self, code):
        self.page.keyboard.down(code)

    def key_up(self, code):
        self.page.keyboard.up(code)

    def press_dir(self, d, wasd=False):
        self.press((KEY_FOR_DIR_WASD if wasd else KEY_FOR_DIR)[d])

    def sync_keydown(self, code, repeat=False):
        return self.page.evaluate(
            """([code, repeat]) => { const ev = new KeyboardEvent('keydown', { code, repeat, bubbles: true, cancelable: true });
                 window.dispatchEvent(ev); return ev.defaultPrevented; }""", [code, repeat])

    # ---- DOM
    def text(self, sel):
        return self.page.text_content(sel)

    def hidden(self, sel):
        return self.page.eval_on_selector(
            sel, "e => !!(e.classList.contains('hidden') || e.hidden || getComputedStyle(e).display === 'none' || getComputedStyle(e).visibility === 'hidden')")

    def visible(self, sel):
        return not self.hidden(sel)

    def attr(self, sel, name):
        return self.page.get_attribute(sel, name)

    def click(self, sel):
        self.page.click(sel)

    def storage(self, key):
        raw = self.page.evaluate("(k) => localStorage.getItem(k)", key)
        if raw is None:
            return None
        try:
            return json.loads(raw)
        except Exception:
            return raw

    def set_storage(self, key, value):
        self.page.evaluate("([k, v]) => localStorage.setItem(k, v)", [key, value])

    def remove_storage(self, key):
        self.page.evaluate("(k) => localStorage.removeItem(k)", key)

    def clear_console(self):
        del self.console[:]

    def errors(self):
        return [m for m in self.console if m[0] in ("error", "pageerror") and "favicon" not in m[1].lower()]

    # ---- pixels (WebGL canvas screenshot via Playwright, decoded with pw_png mini decoder)
    def shot(self, settle_ms=140):
        if settle_ms:
            self.page.wait_for_timeout(settle_ms)
        return self.page.locator("#game").screenshot()

    def shot_stats(self, settle_ms=140, bg=(10, 14, 27)):
        return pngmini.stats(pngmini.decode_png(self.shot(settle_ms)), step=8, bg=bg)

    def shot_diff(self, probe=False):
        """Take a fresh screenshot, compare with the previous one (or just store when probe=True)."""
        shot = self.shot()
        if probe or not hasattr(self, "_last_shot"):
            self._last_shot = shot
            return None
        d = pngmini.diff(self._last_shot, shot, step=8)
        self._last_shot = shot
        return d


class VerifierContext:
    """Owns the static server and the browser; hands out fresh-context pages per check."""

    def __init__(self, target_dir):
        self.target_dir = os.path.abspath(target_dir)
        self.server = None
        self.pw = None
        self.browser = None
        self.browser_path = None
        self._contexts = []
        self.cache = {}

    def __enter__(self):
        from playwright.sync_api import sync_playwright
        self.server = StaticServer(self.target_dir)
        self.pw = sync_playwright().start()
        self.browser_path = find_browser()
        kw = {"headless": True, "args": BROWSER_ARGS}
        if self.browser_path:
            kw["executable_path"] = self.browser_path
        self.browser = self.pw.chromium.launch(**kw)
        return self

    def __exit__(self, *exc):
        for item in self._contexts:
            try:
                item[0].close()
            except Exception:
                pass
        try:
            self.browser.close()
        except Exception:
            pass
        try:
            self.pw.stop()
        except Exception:
            pass
        try:
            self.server.close()
        except Exception:
            pass
        return False

    def new_page(self, viewport=None):
        ctx = self.browser.new_context(viewport=viewport or {"width": 1280, "height": 800})
        page = ctx.new_page()
        log = []
        page.on("console", lambda m: log.append((m.type, m.text)))
        page.on("pageerror", lambda e: log.append(("pageerror", str(e))))
        self._contexts.append((ctx, page, log))
        return GamePage(page, self.server.url, log), ctx

    def close_transient(self):
        """Close every context created by the check that just ran."""
        for item in list(self._contexts):
            try:
                item[0].close()
            except Exception:
                pass
            try:
                self._contexts.remove(item)
            except ValueError:
                pass

    @property
    def env(self):
        try:
            bver = self.browser.version
        except Exception:
            bver = "?"
        return {"python": platform.python_version(), "os": platform.platform(), "browser": "Chrome/" + str(bver),
                "browser_path": self.browser_path or "(playwright bundled)", "target": self.target_dir}


# ---------------------------------------------------------------------------------------------
# Comparison helpers
# ---------------------------------------------------------------------------------------------
def cmp_value(actual, expected, path, diffs):
    if isinstance(expected, dict):
        if not isinstance(actual, dict):
            diffs.append(f"{path}: expected dict, got {type(actual).__name__}")
            return
        for k in expected:
            if k not in actual:
                diffs.append(f"{path}.{k}: missing")
                continue
            cmp_value(actual[k], expected[k], f"{path}.{k}", diffs)
        for k in actual:
            if k not in expected:
                diffs.append(f"{path}.{k}: unexpected key")
    elif isinstance(expected, list):
        if not isinstance(actual, list):
            diffs.append(f"{path}: expected list, got {type(actual).__name__}")
            return
        if len(actual) != len(expected):
            diffs.append(f"{path}: length {len(actual)} != {len(expected)}")
            return
        for i, (a, e) in enumerate(zip(actual, expected)):
            cmp_value(a, e, f"{path}[{i}]", diffs)
    elif isinstance(expected, bool) or expected is None or isinstance(expected, str):
        if actual != expected or type(actual) is not type(expected):
            diffs.append(f"{path}: {actual!r} != {expected!r}")
    elif isinstance(expected, (int, float)):
        if isinstance(actual, bool) or actual != expected:
            diffs.append(f"{path}: {actual!r} != {expected!r}")
    else:
        if actual != expected:
            diffs.append(f"{path}: {actual!r} != {expected!r}")


def cmp_golden(actual, expected):
    diffs = []
    cmp_value(actual, expected, "$", diffs)
    return diffs


class CheckFail(Exception):
    pass


def require(cond, msg):
    if not cond:
        raise CheckFail(msg)


def load_goldens(path=GOLDENS_PATH):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)
