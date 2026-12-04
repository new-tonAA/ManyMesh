#!/usr/bin/env python3
"""Trace local HTTP request count and bytes for MMB versus static sidecars.

This is a protocol/transport baseline.  It does not model a mobile radio,
latency, TLS, cache, or an attribute decoder.
"""

import argparse
import hashlib
import json
from pathlib import Path
import struct
import time
from urllib.request import Request, urlopen


PAGE_SIZE = 65536


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def selected_mmb_ranges(blob_path, graph_path):
    blob = blob_path.read_bytes()
    graph = json.loads(graph_path.read_text(encoding="utf-8"))
    node_count = int(graph["nodes"])
    roots = len(graph["roots"])
    leaves = len(graph["leaves"])
    cursor = 36 + 4 * (roots + leaves)
    generated, = struct.unpack_from("<I", blob, cursor)
    cursor += 4 + generated * 40
    positions, = struct.unpack_from("<I", blob, cursor)
    cursor += 4 + positions * 4
    offsets = struct.unpack_from(f"<{node_count + 1}Q", blob, cursor)
    if offsets[-1] != len(blob):
        raise ValueError("MMB offset table does not reach the end of the blob")
    selected = {int(node) for node in graph["selectedNodes"]}
    pages = []
    first = 0
    while first < node_count:
        start = offsets[first]
        last = first
        while last + 2 <= node_count and offsets[last + 2] - start <= PAGE_SIZE:
            last += 1
        end = last + 1
        if any(first <= node < end for node in selected):
            pages.append((offsets[first], offsets[end]))
        first = end
    # The prefix contains the file header, generated positions, source
    # positions, and the complete node-offset table needed before page reads.
    return [(0, offsets[0]), *pages]


def fetch(url, byte_range=None):
    request = Request(url)
    if byte_range is not None:
        start, end = byte_range
        request.add_header("Range", f"bytes={start}-{end - 1}")
    started = time.perf_counter()
    with urlopen(request, timeout=30) as response:
        body = response.read()
        status = response.status
        content_range = response.headers.get("Content-Range")
    elapsed_ms = (time.perf_counter() - started) * 1000.0
    if byte_range is not None and status != 206:
        raise RuntimeError(f"range request returned HTTP {status}: {url}")
    if byte_range is None and status != 200:
        raise RuntimeError(f"full request returned HTTP {status}: {url}")
    if byte_range is not None and len(body) != byte_range[1] - byte_range[0]:
        raise RuntimeError(f"short range body for {url}: {len(body)} bytes")
    return elapsed_ms, len(body), content_range


def summarize(values):
    values = sorted(values)
    return {
        "p50_ms": values[len(values) // 2],
        "p95_ms": values[min(len(values) - 1, int(len(values) * 0.95))],
        "samples_ms": values,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--case", action="append", required=True,
                        help="LABEL=MMB_REL:GRAPH_REL:SIDECAR_REL")
    parser.add_argument("--repetitions", type=int, default=10)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.repetitions < 3:
        parser.error("repetitions must be at least 3")
    base_url = args.base_url.rstrip("/")
    report = {
        "status": "static_sidecar_local_transfer_trace",
        "protocol": {"page_size": PAGE_SIZE, "repetitions": args.repetitions,
                      "transport": "HTTP/1.1 loopback with 206 byte ranges"},
        "cases": [],
        "limitations": [
            "loopback WSL transport; no mobile radio, TLS, WAN latency, or power",
            "MMB trace fetches the metadata prefix and selected 64 KiB node pages",
            "sidecar trace is one complete GET and does not exercise progressive refinement",
        ],
    }
    for spec in args.case:
        label, rels = spec.split("=", 1)
        mmb_rel, graph_rel, sidecar_rel = rels.split(":")
        mmb = args.root / mmb_rel
        graph = args.root / graph_rel
        sidecar = args.root / sidecar_rel
        spans = selected_mmb_ranges(mmb, graph)
        mmb_url = f"{base_url}/{mmb_rel.replace(chr(92), '/') }"
        sidecar_url = f"{base_url}/{sidecar_rel.replace(chr(92), '/') }"
        mmb_times, sidecar_times = [], []
        mmb_bytes = []
        sidecar_bytes = []
        for _ in range(args.repetitions):
            elapsed = 0.0
            received = 0
            for span in spans:
                elapsed_one, received_one, _ = fetch(mmb_url, span)
                elapsed += elapsed_one
                received += received_one
            mmb_times.append(elapsed)
            mmb_bytes.append(received)
            elapsed, received, _ = fetch(sidecar_url)
            sidecar_times.append(elapsed)
            sidecar_bytes.append(received)
        if len(set(mmb_bytes)) != 1 or len(set(sidecar_bytes)) != 1:
            raise RuntimeError("received byte count changed across repetitions")
        row = {
            "label": label,
            "mmb": {"path": str(mmb), "sha256": sha256(mmb),
                    "request_count": len(spans), "expected_bytes": mmb_bytes[0],
                    "file_bytes": mmb.stat().st_size, "wall_ms": summarize(mmb_times)},
            "sidecar": {"path": str(sidecar), "sha256": sha256(sidecar),
                        "request_count": 1, "expected_bytes": sidecar_bytes[0],
                        "file_bytes": sidecar.stat().st_size,
                        "wall_ms": summarize(sidecar_times)},
        }
        row["received_byte_reduction"] = 1.0 - row["sidecar"]["expected_bytes"] / row["mmb"]["expected_bytes"]
        report["cases"].append(row)
        print(label, row["mmb"]["request_count"], row["mmb"]["expected_bytes"],
              row["sidecar"]["expected_bytes"], flush=True)
    report["script_sha256"] = sha256(Path(__file__))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
