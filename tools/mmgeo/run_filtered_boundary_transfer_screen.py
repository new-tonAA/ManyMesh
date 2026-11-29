#!/usr/bin/env python3
"""Prepare and score a frozen multi-asset filtered-boundary proxy transfer screen."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr


ANGLES = (0.2, 1.7, 3.4)
NORMAL_FLOOR = 0.20


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def flatten(capture: dict) -> tuple[np.ndarray, np.ndarray, list[dict]]:
    positions: list[np.ndarray] = []
    triangles: list[np.ndarray] = []
    candidates: list[dict] = []
    vertex_offset = face_offset = 0
    for unit in capture["units"]:
        if not unit["triangles"]:
            continue
        p = np.asarray(unit["positions"], dtype=np.float64)
        t = np.asarray(unit["triangles"], dtype=np.int64)
        positions.append(p)
        triangles.append(t + vertex_offset)
        for candidate in unit["candidates"]:
            candidates.append({
                "remove": int(candidate["remove"]) + vertex_offset,
                "keep": int(candidate["keep"]) + vertex_offset,
                "target": np.asarray(candidate["target"], dtype=np.float64),
                "priority": float(candidate["priority"]),
            })
        vertex_offset += len(p)
        face_offset += len(t)
    del face_offset
    return np.concatenate(positions), np.concatenate(triangles), candidates


def topology(triangles: np.ndarray) -> dict:
    edges: dict[tuple[int, int], list[tuple[int, int]]] = {}
    canonical_faces: set[tuple[int, int, int]] = set()
    duplicates = 0
    for a, b, c in triangles.tolist():
        face = tuple(sorted((a, b, c)))
        duplicates += face in canonical_faces
        canonical_faces.add(face)
        for x, y in ((a, b), (b, c), (c, a)):
            edges.setdefault((min(x, y), max(x, y)), []).append((x, y))
    boundary = sorted(uses[0] for uses in edges.values() if len(uses) == 1)
    return {
        "duplicateFaces": duplicates,
        "nonmanifoldEdges": sum(len(uses) > 2 for uses in edges.values()),
        "orientationConflicts": sum(
            len(uses) == 2 and uses[0] == uses[1] for uses in edges.values()),
        "boundary": boundary,
    }


def audit_sample(capture: dict, sample: dict) -> dict:
    positions, triangles, candidates = flatten(capture)
    source_topology = topology(triangles)
    center = (positions.min(axis=0) + positions.max(axis=0)) * 0.5
    radius = max(float(np.linalg.norm(positions - center, axis=1).max()), 1e-12)
    area_floor = 1e-14 * radius * radius
    source_area = np.linalg.norm(np.cross(
        positions[triangles[:, 1]] - positions[triangles[:, 0]],
        positions[triangles[:, 2]] - positions[triangles[:, 0]]), axis=1)
    source_degenerate = int(np.count_nonzero(source_area <= area_floor))
    rows = []
    for candidate_id in sample["selectedCandidateIds"]:
        candidate = candidates[int(candidate_id)]
        changed_positions = positions.copy()
        changed_positions[candidate["keep"]] = candidate["target"]
        remapped = triangles.copy()
        remapped[remapped == candidate["remove"]] = candidate["keep"]
        nondegenerate = ((remapped[:, 0] != remapped[:, 1]) &
                         (remapped[:, 1] != remapped[:, 2]) &
                         (remapped[:, 2] != remapped[:, 0]))
        result_triangles = remapped[nondegenerate]
        result_topology = topology(result_triangles)
        result_area = np.linalg.norm(np.cross(
            changed_positions[result_triangles[:, 1]] - changed_positions[result_triangles[:, 0]],
            changed_positions[result_triangles[:, 2]] - changed_positions[result_triangles[:, 0]]),
            axis=1)
        result_degenerate = int(np.count_nonzero(result_area <= area_floor))
        source_normals = np.cross(
            positions[triangles[:, 1]] - positions[triangles[:, 0]],
            positions[triangles[:, 2]] - positions[triangles[:, 0]])
        result_normals = np.cross(
            changed_positions[result_triangles[:, 1]] - changed_positions[result_triangles[:, 0]],
            changed_positions[result_triangles[:, 2]] - changed_positions[result_triangles[:, 0]])
        normal_ratios = np.sum(source_normals[nondegenerate] * result_normals, axis=1) / np.maximum(
            np.sum(source_normals[nondegenerate] ** 2, axis=1), 1e-30)
        min_normal_ratio = float(normal_ratios.min()) if len(normal_ratios) else 0.0
        boundary_preserved = result_topology["boundary"] == source_topology["boundary"]
        faces_removed = len(triangles) - len(result_triangles)
        eligible = (
            faces_removed == 2 and boundary_preserved and
            result_topology["duplicateFaces"] <= source_topology["duplicateFaces"] and
            result_topology["nonmanifoldEdges"] <= source_topology["nonmanifoldEdges"] and
            result_topology["orientationConflicts"] <= source_topology["orientationConflicts"] and
            result_degenerate <= source_degenerate and min_normal_ratio >= NORMAL_FLOOR)
        rows.append({
            "candidateId": int(candidate_id), "priority": candidate["priority"],
            "facesRemoved": faces_removed, "boundaryPreserved": boundary_preserved,
            "resultTopology": {k: v for k, v in result_topology.items() if k != "boundary"},
            "resultDegenerateAreaFaces": result_degenerate,
            "minimumSignedNormalRatio": min_normal_ratio, "eligible": bool(eligible),
        })
    return {
        "sourceTriangles": int(len(triangles)),
        "sourceTopology": {k: v for k, v in source_topology.items() if k != "boundary"},
        "sourceDegenerateAreaFaces": source_degenerate,
        "candidateEligibility": rows,
        "eligibleCount": sum(row["eligible"] for row in rows),
    }


def prepare(args: argparse.Namespace) -> None:
    manifest_path = args.manifest
    manifest = json.loads(manifest_path.read_text())
    root = args.repo_root.resolve()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    script_dir = Path(__file__).resolve().parent
    selector = script_dir / "select_contour_impact_candidates.py"
    assets = []
    for row in manifest["assets"]:
        source = root / row["source_relative_path"]
        if not source.is_file() or sha256(source) != row["source_sha256"]:
            raise SystemExit(f"source hash mismatch or missing source: {row['asset']}")
        asset_dir = out / row["asset"]
        asset_dir.mkdir(parents=True, exist_ok=True)
        capture_path = asset_dir / "candidates.json"
        capture_command = [str(args.capture_tool), str(source), str(capture_path)]
        started = time.perf_counter()
        completed = subprocess.run(capture_command, check=True, capture_output=True, text=True)
        capture_seconds = time.perf_counter() - started
        capture = json.loads(capture_path.read_text())
        sample_path = asset_dir / "sample.json"
        subprocess.run([sys.executable, str(selector), str(capture_path),
                        "--out", str(sample_path)], check=True, capture_output=True, text=True)
        sample = json.loads(sample_path.read_text())
        audit = audit_sample(capture, sample)
        if audit["sourceTriangles"] != row["source_faces"]:
            raise SystemExit(f"captured face count differs from frozen manifest: {row['asset']}")
        audit.update({
            "asset": row["asset"], "sourceSha256": sha256(source),
            "captureSha256": sha256(capture_path), "sampleSha256": sha256(sample_path),
            "candidateCaptureSeconds": capture_seconds,
            "captureCommand": capture_command,
            "captureStdout": completed.stdout[-2000:],
            "sampleIds": sample["selectedCandidateIds"],
        })
        (asset_dir / "geometry_preflight.json").write_text(json.dumps(audit, indent=2) + "\n")
        assets.append(audit)
        print(f"{row['asset']}: {audit['eligibleCount']}/16 eligible; "
              f"{capture['candidateCount'] if 'candidateCount' in capture else 'captured'} candidates",
              flush=True)

    result = {
        "status": "geometry_preflight_complete",
        "manifestSha256": sha256(manifest_path),
        "captureToolSha256": sha256(args.capture_tool),
        "selectorSha256": sha256(selector),
        "assets": assets,
        "eligibleAssetCount": sum(row["eligibleCount"] >= 12 for row in assets),
        "eligibleAssetMinimum": 12,
        "scoringAuthorized": sum(row["eligibleCount"] >= 12 for row in assets) >= 12,
    }
    (out / "preflight.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"status": result["status"],
                      "eligibleAssetCount": result["eligibleAssetCount"],
                      "scoringAuthorized": result["scoringAuthorized"],
                      "assets": [{"asset": x["asset"], "sourceTriangles": x["sourceTriangles"],
                                  "eligibleCount": x["eligibleCount"]} for x in assets]}, indent=2))


def score(args: argparse.Namespace) -> None:
    manifest = json.loads(args.manifest.read_text())
    out = args.out.resolve()
    preflight_path = out / "preflight.json"
    preflight = json.loads(preflight_path.read_text())
    if preflight["manifestSha256"] != sha256(args.manifest):
        raise SystemExit("manifest changed since geometry-only preflight")
    if not preflight["scoringAuthorized"]:
        raise SystemExit("geometry gate failed; scoring is not authorized")
    scorer = Path(__file__).resolve().parent / "evaluate_boundary_candidates.py"
    asset_results = []
    for entry in preflight["assets"]:
        if entry["eligibleCount"] < 12:
            continue
        asset_dir = out / entry["asset"]
        scores_path = asset_dir / "scores.json"
        subprocess.run([sys.executable, str(scorer), str(asset_dir / "candidates.json"),
                        "--out", str(scores_path), "--size", "128", "--scale", "3",
                        "--candidate-ids-json", str(asset_dir / "sample.json")], check=True)
        scores = json.loads(scores_path.read_text())
        eligible = {r["candidateId"] for r in entry["candidateEligibility"] if r["eligible"]}
        views = []
        for frame in scores["frames"]:
            candidates = [r for r in frame["candidates"] if r["id"] in eligible]
            exact = np.asarray([r["actualError"] for r in candidates], dtype=np.float64)
            unique_errors = int(np.unique(exact).size)
            ids = [r["id"] for r in candidates]
            oracle = int(np.argmin(exact))
            priority = min(range(len(candidates)), key=lambda i: (candidates[i]["priority"], ids[i]))
            predicted = np.asarray([
                next(p["error"] for p in r["predictions"] if p["frequencies"] == 16)
                for r in candidates], dtype=np.float64)
            selected = int(np.argmin(predicted))
            raw_rho = float(spearmanr(predicted, exact).statistic) if unique_errors > 1 else float("nan")
            rho = raw_rho if np.isfinite(raw_rho) else None
            regret = float((exact[selected] - exact[oracle]) / max(float(exact[oracle]), 1e-12))
            views.append({
                "angle": frame["angle"], "eligibleCandidates": len(candidates),
                "uniqueExactErrors": unique_errors, "informative": unique_errors >= 4,
                "spearmanRho": rho, "proxyCandidateId": ids[selected],
                "oracleCandidateId": ids[oracle], "priorityCandidateId": ids[priority],
                "oracleRegretFraction": regret,
                "proxyNoWorseThanPriority": bool(exact[selected] <= exact[priority] + 1e-15),
            })
        asset_results.append({
            "asset": entry["asset"], "sourceTriangles": entry["sourceTriangles"],
            "eligibleCandidates": entry["eligibleCount"], "captureSha256": entry["captureSha256"],
            "scoresSha256": sha256(scores_path), "views": views,
        })

    informative = [view for asset in asset_results for view in asset["views"] if view["informative"]]
    informative_assets = sum(sum(view["informative"] for view in a["views"]) >= 2
                             for a in asset_results)
    passing_views = [v for v in informative
                     if v["spearmanRho"] is not None and v["spearmanRho"] >= 0.60 and
                     v["oracleRegretFraction"] <= 0.05]
    priority_assets = sum(sum(v["proxyNoWorseThanPriority"] for v in a["views"]) >= 2
                          for a in asset_results)
    rank_fraction = len(passing_views) / len(informative) if informative else 0.0
    gate = {
        "assetsWithAtLeastTwoInformativeViews": informative_assets,
        "informativeAssetMinimum": 12,
        "informativeViewCount": len(informative),
        "rankAndRegretPassingViews": len(passing_views),
        "rankAndRegretPassingFraction": rank_fraction,
        "rankAndRegretPassingFractionMinimum": 0.80,
        "assetsProxyNoWorseThanPriorityInAtLeastTwoViews": priority_assets,
        "priorityAssetMinimum": 12,
    }
    gate["passed"] = (informative_assets >= 12 and rank_fraction >= 0.80 and priority_assets >= 12)
    result = {
        "status": "pass_transfer_feasibility_gate" if gate["passed"] else "fail_transfer_feasibility_gate",
        "scope": "18 reused CC0 development assets; sampled one-collapse opaque silhouette proxy only",
        "manifestSha256": sha256(args.manifest), "preflightSha256": sha256(preflight_path),
        "primaryFrequency": 16, "views": list(ANGLES), "gate": gate,
        "assets": asset_results,
    }
    result_path = out / "transfer_result.json"
    result_path.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"status": result["status"], "gate": gate,
                      "assetInformativeViews": {a["asset"]: sum(v["informative"] for v in a["views"])
                                                 for a in asset_results}}, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="stage", required=True)
    prepare_parser = subparsers.add_parser("prepare")
    prepare_parser.add_argument("--repo-root", type=Path, required=True)
    prepare_parser.add_argument("--manifest", type=Path, required=True)
    prepare_parser.add_argument("--capture-tool", type=Path, required=True)
    prepare_parser.add_argument("--out", type=Path, required=True)
    prepare_parser.set_defaults(func=prepare)
    score_parser = subparsers.add_parser("score")
    score_parser.add_argument("--manifest", type=Path, required=True)
    score_parser.add_argument("--out", type=Path, required=True)
    score_parser.set_defaults(func=score)
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
