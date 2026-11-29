#!/usr/bin/env python3
"""Apply the frozen gate to filtered-boundary real-mesh candidate scores."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr


EXPECTED_CAPTURE_SHA256 = "d149b241f52093fc118c3728f0da32b6349f688a577e01f51355cfa269dbab04"
EXPECTED_SOURCE_SHA256 = "c9dbd3d248ae5a4f0b62c056f05f4cccfc0c792f344f1f00cb8b9a0d2efdcd49"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scores", type=Path)
    parser.add_argument("geometry_preflight", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    scores = json.loads(args.scores.read_text())
    eligibility = json.loads(args.geometry_preflight.read_text())
    capture_hash = scores["captureSha256"]
    if capture_hash != EXPECTED_CAPTURE_SHA256:
        raise SystemExit(f"unexpected capture hash: {capture_hash}")
    if eligibility["captureSha256"] != capture_hash:
        raise SystemExit("score and geometry audit candidate captures differ")
    if eligibility["sourceSha256"] != EXPECTED_SOURCE_SHA256:
        raise SystemExit("geometry audit source hash differs from frozen source")

    eligible_ids = {row["candidateId"] for row in eligibility["candidateEligibility"]
                    if row["eligible"]}
    view_results = []
    diagnostic_frequencies = (8, 16, 32, 64)
    for frame in scores["frames"]:
        candidates = [row for row in frame["candidates"]
                      if row["id"] in eligible_ids]
        if len(candidates) < 12:
            raise SystemExit(f"too few eligible candidates at angle {frame['angle']}")
        by_id = {row["id"]: row for row in candidates}
        ids = np.asarray([row["id"] for row in candidates])
        exact = np.asarray([row["actualError"] for row in candidates], dtype=np.float64)
        oracle_index = int(np.argmin(exact))
        priority_index = min(range(len(candidates)),
                             key=lambda i: (candidates[i]["priority"], candidates[i]["id"]))
        per_frequency = {}
        for frequency in diagnostic_frequencies:
            predicted = np.asarray([
                next(item["error"] for item in row["predictions"]
                     if item["frequencies"] == frequency)
                for row in candidates], dtype=np.float64)
            prediction_index = int(np.argmin(predicted))
            regret = ((exact[prediction_index] - exact[oracle_index]) /
                      max(float(exact[oracle_index]), 1e-12))
            rho = float(spearmanr(predicted, exact).statistic)
            per_frequency[str(frequency)] = {
                "spearmanRho": rho if np.isfinite(rho) else None,
                "selectedCandidateId": int(ids[prediction_index]),
                "oracleCandidateId": int(ids[oracle_index]),
                "oracleRegretFraction": float(regret),
            }
        primary = per_frequency["16"]
        priority_error = float(exact[priority_index])
        primary_error = float(by_id[primary["selectedCandidateId"]]["actualError"])
        selected_diagnostics = [row for row in frame["candidates"]]
        timing = {
            "allCandidateExtractionSeconds": float(sum(
                row["extractionSeconds"] for row in selected_diagnostics)),
            "allCandidateExactRasterSeconds": float(sum(
                row["rasterSeconds"] for row in selected_diagnostics)),
            "allCandidateFrequency16FeatureSeconds": float(sum(
                next(item["seconds"] for item in row["predictions"]
                     if item["frequencies"] == 16)
                for row in selected_diagnostics)),
        }
        view_results.append({
            "angle": frame["angle"],
            "eligibleCandidateCount": len(candidates),
            "primaryFrequency16": primary,
            "priorityCandidateId": int(ids[priority_index]),
            "prioritySelectedError": priority_error,
            "primarySelectedError": primary_error,
            "primaryNoWorseThanPriority": primary_error <= priority_error + 1e-15,
            "frequencyDiagnostics": per_frequency,
            "timing": timing,
            "candidateScores": [
                {"candidateId": int(row["id"]), "priority": row["priority"],
                 "actualError": row["actualError"],
                 "predictions": {str(item["frequencies"]): item["error"]
                                for item in row["predictions"]}}
                for row in sorted(candidates, key=lambda item: item["id"])
            ],
        })

    primary = [view["primaryFrequency16"] for view in view_results]
    passed = (
        len(view_results) == 3 and
        all(item["spearmanRho"] is not None and item["spearmanRho"] >= 0.60
            for item in primary) and
        all(item["oracleRegretFraction"] <= 0.05 for item in primary) and
        sum(view["primaryNoWorseThanPriority"] for view in view_results) >= 2
    )
    result = {
        "status": "pass_proxy_fidelity_gate" if passed else "fail_proxy_fidelity_gate",
        "scope": "one reused authored mesh; sampled one-collapse silhouette proxy; no production renderer",
        "captureSha256": capture_hash,
        "sourceSha256": EXPECTED_SOURCE_SHA256,
        "scoresSha256": sha256(args.scores),
        "geometryPreflightSha256": sha256(args.geometry_preflight),
        "eligibleCandidateCount": len(eligible_ids),
        "primaryFrequency": 16,
        "gate": {
            "perViewSpearmanRhoAtLeast": 0.60,
            "perViewOracleRegretAtMost": 0.05,
            "noWorseThanPriorityViewsAtLeast": 2,
            "passed": passed,
        },
        "views": view_results,
    }
    args.out.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({
        "status": result["status"],
        "gate": result["gate"],
        "views": [{key: view[key] for key in (
            "angle", "eligibleCandidateCount", "primaryFrequency16",
            "priorityCandidateId", "prioritySelectedError", "primarySelectedError",
            "primaryNoWorseThanPriority", "timing")}
            for view in view_results],
    }, indent=2))


if __name__ == "__main__":
    main()
