#!/usr/bin/env python3
"""Run the ManyMesh CPU suite with a local HTTP Range fixture."""

import argparse
from functools import partial
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from threading import Thread


class RangeFixture(BaseHTTPRequestHandler):
    def __init__(self, *args, graph, **kwargs):
        self.graph = graph
        super().__init__(*args, **kwargs)

    def do_GET(self):
        match = re.fullmatch(r"bytes=(\d{1,20})-(\d{1,20})", self.headers.get("Range", ""))
        if self.path != "/lod_graph.mmb" or not match:
            self.send_error(400)
            return
        start, end = map(int, match.groups())
        try:
            stream = self.graph.open("rb")
        except FileNotFoundError:
            self.send_error(404)
            return
        with stream:
            total = os.fstat(stream.fileno()).st_size
            if start > end or end >= total:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{total}")
                self.end_headers()
                return
            stream.seek(start)
            payload = stream.read(end - start + 1)
        self.send_response(206)
        self.send_header("Content-Range", f"bytes {start}-{end}/{total}")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, format, *args):
        pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory(prefix="manymesh-http-test-") as temp:
        graph = Path(temp) / "manymesh_http_test_graph.mmb"
        handler = partial(RangeFixture, graph=graph)
        with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
            url = f"http://127.0.0.1:{server.server_port}/lod_graph.mmb"
            env = os.environ | {"MANYMESH_HTTP_RANGE_TEST_URL": url, "TMPDIR": temp}
            worker = Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                # The full suite includes deliberately expensive DAG tests and can
                # exceed three minutes on the WSL CPU path.  Keep the timeout long
                # enough to distinguish a slow valid run from a hung test.
                return subprocess.run([str(args.binary.resolve()), "--gtest_color=no"],
                                      env=env, timeout=600).returncode
            finally:
                server.shutdown()
                worker.join()


if __name__ == "__main__":
    raise SystemExit(main())
