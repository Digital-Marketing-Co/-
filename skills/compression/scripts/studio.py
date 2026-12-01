#!/usr/bin/env python3
"""Serve the CMPRSS interface on the loopback address."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from urllib.parse import parse_qs, quote, urlsplit

from quality import compress


class Studio(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/":
            self.send_error(404)
            return
        page = Path(__file__).resolve().parents[1] / "assets" / "studio.html"
        content = page.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_POST(self):
        target = urlsplit(self.path)
        if target.path != "/compress":
            self.send_error(404)
            return
        host = f"127.0.0.1:{self.server.server_port}"
        if (self.headers.get("Host") != host or
                self.headers.get("Origin") not in (None, f"http://{host}") or
                self.headers.get_content_type() != "application/octet-stream"):
            self.send_error(403)
            return
        options = parse_qs(target.query)
        mode = options.get("mode", ["quality"])[0]
        name = Path(options.get("name", [""])[0].replace("\\", "/")).name
        try:
            length = int(self.headers.get("Content-Length", ""))
        except ValueError:
            length = -1
        if mode not in {"quality", "exact", "compact"} or name in {"", ".", ".."} or length < 0:
            self.send_error(400)
            return
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "input"
            source.mkdir()
            source = source / name
            try:
                with source.open("wb") as file:
                    while length:
                        chunk = self.rfile.read(min(length, 1024 * 1024))
                        if not chunk:
                            raise ValueError("Incomplete upload")
                        file.write(chunk)
                        length -= len(chunk)
                output, report = compress(source, root / "output", mode)
            except (OSError, ValueError, subprocess.SubprocessError):
                self.send_error(422, "The file could not be processed.")
                return
            self.send_response(200)
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Disposition", "attachment; filename*=UTF-8''" + quote(output.name))
            self.send_header("Content-Length", str(report["bytes"]))
            self.send_header("X-Compression-Report", json.dumps(report, separators=(",", ":")))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            with output.open("rb") as file:
                shutil.copyfileobj(file, self.wfile)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Studio) as server:
        print(f"http://127.0.0.1:{server.server_port}", flush=True)
        server.serve_forever()
