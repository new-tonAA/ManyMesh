"""Parallelize independent assets in the frozen contour-priority screen."""

from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime, timezone
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/mmtrain"))


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def init_worker(manifest_path):
    import run_contour_priority_validation as runner
    runner.MANIFEST_PATH = Path(manifest_path).resolve()


def run_one(payload):
    import run_contour_priority_validation as runner
    asset, manifest, manifest_path, out_dir, runner_sha = payload
    runner.MANIFEST_PATH = Path(manifest_path).resolve()
    return runner.run_asset(asset, manifest, Path(out_dir), runner_sha)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    if not 1 <= args.workers <= 6:
        parser.error("workers must be between 1 and 6")
    manifest_path = args.manifest.resolve()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if (manifest.get("status") != "frozen before contour-priority validation scoring"
            or len(manifest.get("assets", [])) != 18):
        raise ValueError("The expected frozen 18-asset manifest is required")
    args.out_dir.mkdir(parents=True, exist_ok=True)
    runner_path = Path(__file__).with_name("run_contour_priority_validation.py")
    runner_sha = digest(runner_path)
    wrapper_sha = digest(Path(__file__))
    manifest_sha = digest(manifest_path)
    preexisting = sorted(path.name for path in args.out_dir.glob("*.json"))
    execution = {
        "schema": 1,
        "status": "running",
        "started_utc": datetime.now(timezone.utc).isoformat(),
        "manifest_sha256": manifest_sha,
        "runner_sha256": runner_sha,
        "parallel_wrapper_sha256": wrapper_sha,
        "workers": args.workers,
        "preexisting_asset_receipts": preexisting,
        "assets": [row["asset"] for row in manifest["assets"]],
    }
    execution_path = args.out_dir / "execution.json"
    execution_path.write_text(json.dumps(execution, indent=2) + "\n",
                              encoding="utf-8", newline="\n")
    payloads = [
        (asset, manifest, str(manifest_path), str(args.out_dir), runner_sha)
        for asset in manifest["assets"]
    ]
    start = time.perf_counter()
    completed = []
    failures = []
    with ProcessPoolExecutor(max_workers=args.workers,
                             initializer=init_worker,
                             initargs=(str(manifest_path),)) as pool:
        futures = {pool.submit(run_one, payload): payload[0]["asset"]
                   for payload in payloads}
        for future in as_completed(futures):
            name = futures[future]
            try:
                receipt = future.result()
                completed.append(name)
                print(f"completed {name}: eligible={receipt['eligible']} "
                      f"views={len(receipt['views'])}", flush=True)
            except Exception as error:  # preserve all task-level failure reasons
                failures.append({"asset": name, "error": repr(error)})
                print(f"failed {name}: {error!r}", flush=True)
    execution.update({
        "status": "complete" if not failures else "partial_failure",
        "completed_utc": datetime.now(timezone.utc).isoformat(),
        "wall_seconds": time.perf_counter() - start,
        "completed_assets": sorted(completed),
        "failures": failures,
    })
    execution_path.write_text(json.dumps(execution, indent=2) + "\n",
                              encoding="utf-8", newline="\n")
    if failures:
        raise RuntimeError(f"{len(failures)} asset tasks failed; see {execution_path}")
    print(f"complete: {len(completed)} assets, {args.workers} workers, "
          f"{execution['wall_seconds']:.1f}s", flush=True)


if __name__ == "__main__":
    main()
