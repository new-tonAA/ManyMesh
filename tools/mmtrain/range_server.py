#!/usr/bin/env python3
"""Small standard-library HTTP server that honors single byte ranges.

This is a test fixture for ManyMesh's HttpByteRangeFetcher, not a production
web server.  It serves files from one explicitly supplied directory.
"""

import argparse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import re


RANGE = re.compile(r"bytes=(\d*)-(\d*)$")


class RangeHandler(SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def send_head(self):
        path = Path(self.translate_path(self.path))
        if not path.is_file():
            self.send_error(404, "File not found")
            return None
        try:
            size = path.stat().st_size
            stream = path.open("rb")
        except OSError:
            self.send_error(404, "File not found")
            return None

        start, end = 0, size - 1
        header = self.headers.get("Range")
        if header:
            match = RANGE.fullmatch(header.strip())
            if not match:
                stream.close()
                self.send_error(416, "Unsupported byte range")
                return None
            first, last = match.groups()
            if not first and not last:
                stream.close()
                self.send_error(416, "Empty byte range")
                return None
            if first:
                start = int(first)
                end = int(last) if last else size - 1
            else:
                count = int(last)
                start = max(size - count, 0)
            if start >= size or start > end:
                stream.close()
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return None
            end = min(end, size - 1)

        length = end - start + 1
        stream.seek(start)
        self.send_response(206 if header else 200)
        self.send_header("Content-Type", self.guess_type(str(path)))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(length))
        if header:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        self._range_length = length
        return stream

    def do_GET(self):
        stream = self.send_head()
        if stream is None:
            return
        try:
            remaining = self._range_length
            while remaining:
                chunk = stream.read(min(64 * 1024, remaining))
                if not chunk:
                    break
                self.wfile.write(chunk)
                remaining -= len(chunk)
        finally:
            stream.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    root = args.directory.resolve()
    if not root.is_dir():
        parser.error(f"directory does not exist: {root}")

    class BoundRangeHandler(RangeHandler):
        def __init__(self, *handler_args, **handler_kwargs):
            super().__init__(*handler_args, directory=str(root), **handler_kwargs)

    server = ThreadingHTTPServer(("127.0.0.1", args.port), BoundRangeHandler)
    print(f"serving {root} on http://127.0.0.1:{args.port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
