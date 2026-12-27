# -*- coding: utf-8 -*-
"""Pytest fixtures for the Gearworks baseline suite (Playwright + local Chrome/Edge/Chromium).

Serves the workspace under test (default: parent of tests/, or LV_TARGET) over loopback HTTP.
Headless Chrome is launched with SwiftShader WebGL flags so the PlayCanvas canvas renders.
"""
import functools
import http.server
import os
import socket
import socketserver
import struct
import threading
import time
import zlib

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.environ.get("LV_TARGET") or os.path.dirname(HERE))
BROWSER_ARGS = ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--disable-gpu-sandbox", "--disable-dev-shm-usage"]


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


def decode_png(data):
    """Minimal PNG decoder (8-bit RGB/RGBA, non-interlaced) -> (w, h, bpp, pixels)."""
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    pos, idat, w, h = 8, [], None, None
    bpp = 3
    while pos < len(data):
        ln = struct.unpack(">I", data[pos:pos + 4])[0]
        ctype = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + ln]
        pos += 12 + ln
        if ctype == b"IHDR":
            w, h, bitdepth, colortype, _c, _f, interlace = struct.unpack(">IIBBBBB", chunk)
            assert bitdepth == 8 and interlace == 0 and colortype in (2, 6)
            bpp = 3 if colortype == 2 else 4
        elif ctype == b"IDAT":
            idat.append(chunk)
        elif ctype == b"IEND":
            break
    raw = zlib.decompress(b"".join(idat))
    stride = w * bpp
    out = bytearray(h * stride)
    prev = bytearray(stride)
    p = 0
    for y in range(h):
        f = raw[p]
        p += 1
        line = bytearray(raw[p:p + stride])
        p += stride
        if f == 1:
            for i in range(bpp, stride):
                line[i] = (line[i] + line[i - bpp]) & 0xFF
        elif f == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 0xFF
        elif f == 3:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 0xFF
        elif f == 4:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 0xFF
        out[y * stride:(y + 1) * stride] = line
        prev = line
    return w, h, bpp, bytes(out)


def png_stats(data, step=8, bg=(10, 14, 27)):
    w, h, bpp, px = decode_png(data)
    n = lit = diff = 0
    colors = set()
    for y in range(0, h, step):
        row = y * w * bpp
        for x in range(0, w, step):
            i = row + x * bpp
            r, g, b = px[i], px[i + 1], px[i + 2]
            n += 1
            if r + g + b > 60:
                lit += 1
            if abs(r - bg[0]) + abs(g - bg[1]) + abs(b - bg[2]) > 24:
                diff += 1
            colors.add((r >> 4, g >> 4, b >> 4))
    return {"w": w, "h": h, "lit_frac": lit / max(1, n), "diff_bg_frac": diff / max(1, n), "distinct_colors": len(colors)}


def png_diff(a, b, step=8):
    w, h, bpp, pa = decode_png(a)
    w2, h2, bpp2, pb = decode_png(b)
    if (w, h) != (w2, h2):
        return 1.0
    n = ch = 0
    for y in range(0, h, step):
        row = y * w * bpp
        for x in range(0, w, step):
            i = row + x * bpp
            n += 1
            if abs(pa[i] - pb[i]) + abs(pa[i + 1] - pb[i + 1]) + abs(pa[i + 2] - pb[i + 2]) > 30:
                ch += 1
    return ch / max(1, n)


@pytest.fixture(scope="session")
def base_url():
    port = _free_port()
    srv = _Server(("127.0.0.1", port), functools.partial(_Handler, directory=ROOT))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    time.sleep(0.2)
    yield f"http://127.0.0.1:{port}"
    srv.shutdown()
    srv.server_close()


@pytest.fixture(scope="session")
def browser():
    from playwright.sync_api import sync_playwright
    exe = find_browser()
    with sync_playwright() as p:
        kw = {"headless": True, "args": BROWSER_ARGS}
        if exe:
            kw["executable_path"] = exe
        b = p.chromium.launch(**kw)
        yield b
        b.close()


class GamePage:
    def __init__(self, page, url):
        self.page = page
        self.url = url
        self.console = []
        page.on("console", lambda m: self.console.append((m.type, m.text)))
        page.on("pageerror", lambda e: self.console.append(("pageerror", str(e))))

    def open(self, query=""):
        self.page.goto(self.url + "/index.html" + query, wait_until="load")
        self.page.wait_for_function("() => !!(window.Gearworks && window.Gearworks.version)", timeout=30000)
        self.page.wait_for_timeout(120)
        return self

    def state(self):
        return self.page.evaluate("() => window.Gearworks.getState()")

    def call(self, name, *args):
        return self.page.evaluate("([n, a]) => window.Gearworks[n](...a)", [name, list(args)])

    def shot(self):
        return self.page.locator("#game").screenshot()

    @property
    def errors(self):
        return [m for m in self.console if m[0] in ("error", "pageerror") and "favicon" not in m[1].lower()]


@pytest.fixture
def game(browser, base_url):
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    page = ctx.new_page()
    gp = GamePage(page, base_url)
    yield gp
    ctx.close()
