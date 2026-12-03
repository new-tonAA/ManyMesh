#!/usr/bin/env python3
"""Replay and reverse the historical Rock 09 WASM request batch."""

import argparse
import json
from pathlib import Path
import subprocess

from preflight_base_cut_seams import ROOT, digest
from prepare_partition_meshoptimizer import HELPER
from run_operator_floor_decomposition_20261201 import write_json


def read(path):
    return json.loads(path.read_bytes())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archived", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    receipt = read(ROOT / "tools/mmtrain/base_cut_bc15_geometry_20261203.json")
    record = next(r["worker"] for r in receipt["assets"] if r["asset"] == "rock_09")
    request, response = args.archived / "request.json", args.archived / "response.json"
    if (digest(request), digest(response)) != (record["request_sha256"], record["response_sha256"]):
        raise ValueError("The archived Rock 09 worker input or response changed")
    args.out.mkdir(parents=True, exist_ok=False)
    reversed_request = args.out / "reverse_request.json"
    reversed_request.write_text(json.dumps(read(request)[::-1], separators=(",", ":")),
                                encoding="utf-8", newline="\n")
    forward, reverse = (args.out / f"{label}_response.json" for label in ("forward", "reverse"))
    for source, target in ((request, forward), (reversed_request, reverse)):
        subprocess.run(["node", str(HELPER), str(source), str(target)], check=True, timeout=180)
    before, after = read(forward), read(reverse)[::-1]
    if before != read(response):
        raise ValueError("Forward replay disagrees with the historical fixed batch")
    pairs = list(zip(before, after, strict=True))
    report = {"asset": "rock_09", "patches": len(pairs), "index_changes": sum(a["indices"] != b["indices"] for a, b in pairs),
              "error_changes": sum(a["error"] != b["error"] for a, b in pairs), "request_sha256": digest(request),
              "forward_sha256": digest(forward), "reverse_request_sha256": digest(reversed_request), "reverse_sha256": digest(reverse),
              "worker_sha256": digest(HELPER), "script_sha256": digest(Path(__file__))}
    write_json(args.out / "audit.json", report)
    print(report["patches"], report["index_changes"], report["error_changes"], flush=True)


if __name__ == "__main__":
    main()
