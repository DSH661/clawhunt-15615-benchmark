#!/usr/bin/env python3
"""Static file server for Gearworks (no dependencies, no cache).

Usage: python scripts/serve.py [--port 15615] [--root .]
"""
import argparse
import functools
import http.server
import os
import socketserver
import sys

class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, fmt, *args):  # keep stdout clean for test harnesses
        sys.stderr.write("[serve] " + (fmt % args) + "\n")

class ReusableTCPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=15615)
    ap.add_argument("--root", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    args = ap.parse_args(argv)
    handler = functools.partial(QuietHandler, directory=args.root)
    with ReusableTCPServer(("127.0.0.1", args.port), handler) as httpd:
        sys.stderr.write(f"[serve] http://127.0.0.1:{args.port}/ -> {args.root}\n")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
