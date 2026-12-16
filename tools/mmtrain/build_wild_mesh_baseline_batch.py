#!/usr/bin/env python3
"""Run the frozen external wild-mesh baseline once per asset."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys


REVISION = "3b9195cb75cf32014bf7a0ff0b1e42f94ecc5fe9"


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", type=Path, required=True)
    parser.add_argument("--runner", type=Path, required=True)
    parser.add_argument("--simplifier-module", type=Path, required=True)
    parser.add_argument("--asset-root", type=Path, required=True)
    parser.add_argument("--geometry-report", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    repository = args.repository.resolve()
    output = args.output.resolve()
    if output.exists():
        raise FileExistsError(f"refusing to reuse output directory: {output}")
    actual_revision = subprocess.run(
        ["git", "-C", str(repository), "rev-parse", "HEAD"],
        check=True, text=True, capture_output=True).stdout.strip()
    if actual_revision != REVISION:
        raise ValueError(f"baseline revision {actual_revision} != frozen {REVISION}")

    geometry = json.loads(args.geometry_report.read_text(encoding="utf-8"))
    assets = geometry.get("assets", [])
    if len(assets) != 14 or geometry.get("ineligible_assets"):
        raise ValueError("expected the verified 14-asset geometry report")
    output.mkdir(parents=True)
    receipt = {
        "status": "running",
        "baseline_revision": actual_revision,
        "baseline_license": "MIT",
        "runner_sha256": digest(args.runner),
        "geometry_report_sha256": digest(args.geometry_report),
        "assets": [],
    }
    for index, asset in enumerate(sorted(assets, key=lambda row: row["asset"]), 1):
        name = asset["asset"]
        source = args.asset_root / "assets" / name / "geometry.obj"
        if digest(source) != asset["source_sha256"]:
            raise ValueError(f"source hash mismatch: {name}")
        target = int(asset["faces"])
        result_path = output / f"{name}.json"
        command = [
            "node", "--import", "tsx", str(args.runner.resolve()),
            str(args.simplifier_module.resolve()), str(source.resolve()),
            str(target), str(result_path),
        ]
        result = subprocess.run(command, cwd=repository, text=True,
                                capture_output=True, check=False)
        record = {
            "asset": name,
            "source_sha256": digest(source),
            "target_faces": target,
            "command": command,
            "returncode": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr,
        }
        if result.returncode == 0:
            record["output_sha256"] = digest(result_path)
            geometry_output = json.loads(result_path.read_text(encoding="utf-8"))
            record["actual_faces"] = len(geometry_output["outputFaces"])
            record["elapsed_ms"] = geometry_output["elapsedMs"]
            record["stopped_reason"] = geometry_output["stats"].get("stoppedReason")
        receipt["assets"].append(record)
        receipt_path = output / ("receipt.json" if index == len(assets)
                                 else "receipt.partial.json")
        receipt["status"] = "running" if index < len(assets) else "complete"
        receipt_path.write_text(json.dumps(receipt, indent=2) + "\n",
                                encoding="utf-8", newline="\n")
        print(f"{index}/14 {name}: rc={result.returncode}; "
              f"faces={record.get('actual_faces')}/{target}; "
              f"elapsed_ms={record.get('elapsed_ms')}", flush=True)
        if result.returncode != 0:
            raise subprocess.CalledProcessError(result.returncode, command,
                                                result.stdout, result.stderr)
    (output / "receipt.partial.json").unlink(missing_ok=True)
    print(f"receipt: {output / 'receipt.json'}")


if __name__ == "__main__":
    main()
