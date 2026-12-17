#!/usr/bin/env python3
"""Independently verify eligibility, per-view aggregates, costs, and frozen decision."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import statistics


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha(path: Path) -> str:
    return digest(path.read_bytes())


def close(a: float, b: float, tolerance: float = 1e-12) -> bool:
    return math.isclose(a, b, rel_tol=tolerance, abs_tol=tolerance)


def host_path(value: str, repo_root: Path) -> Path:
    prefix = "/mnt/e/ManyMesh/"
    if value.startswith(prefix):
        return repo_root / value[len(prefix):]
    path = Path(value)
    return path if path.is_absolute() else repo_root / path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--selection", type=Path, required=True)
    parser.add_argument("--eligibility", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--gpu-dir", type=Path, required=True)
    parser.add_argument("--benchmark", type=Path, required=True)
    parser.add_argument("--repo-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    selection_bytes = args.selection.read_bytes()
    eligibility_bytes = args.eligibility.read_bytes()
    manifest_bytes = args.manifest.read_bytes()
    selection = json.loads(selection_bytes)
    eligibility = json.loads(eligibility_bytes)
    manifest = json.loads(manifest_bytes)
    if eligibility["selection_sha256"] != digest(selection_bytes):
        raise ValueError("eligibility receipt points at a different selection")
    if manifest["selection_sha256"] != digest(selection_bytes):
        raise ValueError("quality inputs point at a different selection")
    if manifest["eligibility_receipt_sha256"] != digest(eligibility_bytes):
        raise ValueError("quality inputs point at a different eligibility receipt")
    if manifest["quality_scored"]:
        raise ValueError("pre-render manifest unexpectedly marked as scored")
    if eligibility["port_revision"] != "3b9195cb75cf32014bf7a0ff0b1e42f94ecc5fe9":
        raise ValueError("unexpected community port revision")

    selected = {str(item["file_id"]): item for item in selection["items"]}
    eligible_rows = [item for item in eligibility["items"] if item["strictly_eligible"]]
    eligible_ids = [int(item["file_id"]) for item in eligible_rows]
    if eligible_ids != [492896, 88566, 102249]:
        raise ValueError(f"unexpected eligible set: {eligible_ids}")
    if eligibility["strictly_eligible_count"] != 3:
        raise ValueError("eligibility total does not match row audit")

    expected_eyes = manifest["eyes"]
    asset_summaries = []
    for eligible in eligible_rows:
        asset_id = int(eligible["file_id"])
        asset = next(a for a in manifest["assets"] if int(a["file_id"]) == asset_id)
        source = selected[str(asset_id)]
        if int(source["faces_metadata"]) != int(eligible["source_faces"]):
            raise ValueError(f"{asset_id}: metadata/source face mismatch")
        if asset["source_sha256"] != eligible["source_sha256"]:
            raise ValueError(f"{asset_id}: source hash mismatch")
        if asset["generated_virtual_edges"] <= 0:
            raise ValueError(f"{asset_id}: no generated virtual edges")
        if int(asset["target_faces"]) != int(eligible["target_faces"]):
            raise ValueError(f"{asset_id}: target face mismatch")
        for label in ("wild_mesh", "meshoptimizer"):
            record = asset["outputs"][label]
            if not record["strict_pair_eligible"]:
                raise ValueError(f"{asset_id}/{label}: failed strict eligibility")
            if int(record["faces"]) != int(eligible["target_faces"]):
                raise ValueError(f"{asset_id}/{label}: non-matching face budget")
            ply_path = host_path(record["ply"], args.repo_root)
            if not ply_path.is_file() or sha(ply_path) != record["ply_sha256"]:
                raise ValueError(f"{asset_id}/{label}: PLY missing or hash mismatch")
            if not record["topology"]["eligible"]:
                raise ValueError(f"{asset_id}/{label}: topology/boundary gate failed")

        report_path = args.gpu_dir / f"{asset_id}.json"
        report_bytes = report_path.read_bytes()
        report = json.loads(report_bytes)
        if report["reference"] != "source" or report["eyes"] != expected_eyes:
            raise ValueError(f"{asset_id}: reference or camera manifest mismatch")
        if len(report["per_view"]) != 3 * len(expected_eyes):
            raise ValueError(f"{asset_id}: unexpected per-view row count")
        if "Iris" not in report["adapter"].get("device", "") or \
                report["adapter"].get("backend_type") != "D3D12":
            raise ValueError(f"{asset_id}: unexpected graphics adapter/backend")
        if sha(args.benchmark) != report["script_sha256"]:
            raise ValueError(f"{asset_id}: benchmark script hash mismatch")

        by_label = {row["label"]: row for row in report["summaries"]}
        if set(by_label) != {"source", "wild_mesh", "meshoptimizer"}:
            raise ValueError(f"{asset_id}: unexpected candidates")
        per_view = {
            label: [row for row in report["per_view"] if row["label"] == label]
            for label in by_label
        }
        for label, summary in by_label.items():
            if len(per_view[label]) != len(expected_eyes):
                raise ValueError(f"{asset_id}/{label}: view count mismatch")
            if any(row["faces"] != summary["faces"] for row in per_view[label]):
                raise ValueError(f"{asset_id}/{label}: per-view face count mismatch")
            for metric in (
                "psnr_db", "ssim", "ldr_flip", "silhouette_xor_fraction",
            ):
                values = [row[metric] for row in per_view[label]]
                aggregate = statistics.mean(values)
                if not close(aggregate, summary[f"mean_{metric}"]):
                    raise ValueError(f"{asset_id}/{label}: {metric} aggregate mismatch")

        wild = by_label["wild_mesh"]
        meshopt = by_label["meshoptimizer"]
        deltas = {
            "mean_psnr_db": wild["mean_psnr_db"] - meshopt["mean_psnr_db"],
            "mean_ssim": wild["mean_ssim"] - meshopt["mean_ssim"],
            "mean_ldr_flip": wild["mean_ldr_flip"] - meshopt["mean_ldr_flip"],
            "mean_silhouette_xor_fraction": (
                wild["mean_silhouette_xor_fraction"]
                - meshopt["mean_silhouette_xor_fraction"]
            ),
            "p50_gpu_ms_ratio": wild["p50_gpu_ms"] / meshopt["p50_gpu_ms"],
        }
        asset_summaries.append({"file_id": asset_id, "deltas": deltas})

    flips_better = sum(x["deltas"]["mean_ldr_flip"] < 0 for x in asset_summaries)
    regression_assets = [
        x["file_id"] for x in asset_summaries
        if x["deltas"]["mean_psnr_db"] < -0.5
        or x["deltas"]["mean_ssim"] < -0.002
        or x["deltas"]["mean_silhouette_xor_fraction"] > 0.001
    ]
    mean_deltas = {
        key: statistics.mean([x["deltas"][key] for x in asset_summaries])
        for key in (
            "mean_psnr_db", "mean_ssim", "mean_ldr_flip",
            "mean_silhouette_xor_fraction",
        )
    }
    gpu_geomean_ratio = math.prod(
        x["deltas"]["p50_gpu_ms_ratio"] for x in asset_summaries
    ) ** (1.0 / len(asset_summaries))
    passed = flips_better >= 2 and not regression_assets
    audited = {
        "status": "audit_passed_gate_failed" if not passed else "audit_passed_gate_passed",
        "selection_sha256": digest(selection_bytes),
        "eligibility_sha256": digest(eligibility_bytes),
        "prepared_manifest_sha256": digest(manifest_bytes),
        "asset_count": len(asset_summaries),
        "per_asset": asset_summaries,
        "mean_asset_deltas_unweighted": mean_deltas,
        "geometric_mean_p50_gpu_ms_ratio": gpu_geomean_ratio,
        "assets_with_lower_flip": flips_better,
        "regression_gate_assets": regression_assets,
        "advancement_gate_passed": passed,
        "confidence_intervals": "not estimated; three development assets only",
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(audited, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(audited, indent=2))


if __name__ == "__main__":
    main()
