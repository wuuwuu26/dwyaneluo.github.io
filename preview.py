#!/usr/bin/env python3
"""Tiny static server for local preview of dwyaneluo.github.io:  python preview.py [port]"""
import http.server, socketserver, sys, os

port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
os.chdir(os.path.dirname(os.path.abspath(__file__)))
socketserver.TCPServer.allow_reuse_address = True
with socketserver.TCPServer(("127.0.0.1", port), http.server.SimpleHTTPRequestHandler) as httpd:
    print(f"preview: http://127.0.0.1:{port}/  (Ctrl+C to stop)")
    httpd.serve_forever()
