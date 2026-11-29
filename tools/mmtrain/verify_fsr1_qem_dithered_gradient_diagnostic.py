#!/usr/bin/env python3
"""Independently verify the FSR1 QEM dither diagnostic receipt."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[2]
TOOLS = ROOT / "tools/mmtrain"
RESULT = TOOLS / "filament_fsr1_qem_dithered_gradient_diagnostic_20261129.json"
AUDIT = TOOLS / "filament_fsr1_qem_dithered_gradient_diagnostic_AUDIT_20261129.json"
GEOMETRY = TOOLS / "filament_fsr1_attribute_preserving_preflight_20261128_V2.json"
BASE = TOOLS / "filament_fsr1_attribute_preserving_base_capture_20261129.json"
GATE = TOOLS / "filament_fsr1_attribute_preserving_direction_gate_20261129.json"
PROTOCOL = TOOLS / "FILAMENT_FSR1_QEM_DITHERED_GRADIENT_DIAGNOSTIC_20261129_PROTOCOL.md"
RUNNER = TOOLS / "audit_fsr1_qem_dithered_gradient.py"
FSR_MODULE = TOOLS / "fsr1_mobile_torch.py"
ARM = "crystalline_iceplant_qem_6546"
BOOTSTRAPS = 2000
SEED = 20261215


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def ranks(values: np.ndarray) -> np.ndarray:
    values = np.asarray(values)
    order = np.argsort(values, kind="mergesort")
    sorted_values = values[order]
    result = np.empty(len(values), dtype=np.float64)
    start = 0
    while start < len(values):
        end = start + 1
        while end < len(values) and sorted_values[end] == sorted_values[start]:
            end += 1
        result[order[start:end]] = 0.5 * (start + end - 1) + 1.0
        start = end
    return result


def spearman(x: np.ndarray, y: np.ndarray) -> float:
    rx, ry = ranks(x), ranks(y)
    rx -= rx.mean()
    ry -= ry.mean()
    denominator = np.sqrt(np.dot(rx, rx) * np.dot(ry, ry))
    return float(np.dot(rx, ry) / denominator) if denominator else float("nan")


def bootstrap_lower(values: np.ndarray, seed: int) -> float:
    rng = np.random.default_rng(seed)
    samples = np.empty(BOOTSTRAPS, dtype=np.float64)
    for i in range(BOOTSTRAPS):
        sample = values[rng.integers(0, len(values), size=len(values))]
        value = spearman(sample[:, 0], sample[:, 1])
        samples[i] = value if np.isfinite(value) else -1.0
    return float(np.quantile(samples, 0.025))


def paired_delta_lower(baseline: np.ndarray, dithered: np.ndarray,
                       seed: int) -> float:
    rng = np.random.default_rng(seed)
    samples = np.empty(BOOTSTRAPS, dtype=np.float64)
    for i in range(BOOTSTRAPS):
        indices = rng.integers(0, len(baseline), size=len(baseline))
        r0 = spearman(baseline[indices, 0], baseline[indices, 1])
        r1 = spearman(dithered[indices, 0], dithered[indices, 1])
        samples[i] = r1 - r0 if np.isfinite(r0) and np.isfinite(r1) else -2.0
    return float(np.quantile(samples, 0.025))


def main() -> None:
    result = json.loads(RESULT.read_text(encoding="utf-8"))
    geometry = json.loads(GEOMETRY.read_text(encoding="utf-8"))
    base = json.loads(BASE.read_text(encoding="utf-8"))
    gate = json.loads(GATE.read_text(encoding="utf-8"))

    hashes = {
        "geometry": digest(GEOMETRY),
        "base": digest(BASE),
        "gate": digest(GATE),
    }
    assert hashes == result["input_receipt_hashes"]
    assert digest(PROTOCOL) == result["protocol_sha256"]
    assert digest(RUNNER) == result["runner_sha256"]
    assert digest(FSR_MODULE) == result["fsr_module_sha256"]
    assert geometry["status"] == "attribute_preserving_geometry_pass"
    assert base["status"] == "fresh_base_parity_pass"
    assert gate["status"] == "derivative_gate_fail"
    assert gate["renderer_binary_sha256"] == result["renderer_binary_sha256"]

    rows = result["directions"]
    assert len(rows) == 32 and [row["direction"] for row in rows] == list(range(32))
    assert result["training_views"] == list(range(8))
    assert result["nontraining_views_read"] == []
    for row in rows:
        assert [view["view"] for view in row["views"]] == list(range(8))
        for key in ("baselinePredicted", "ditheredPredicted", "actual"):
            mean = float(np.mean([view[key] for view in row["views"]]))
            assert abs(mean - row[key]) < 1e-12, (row["direction"], key)
        assert row["baselineSignAgreement"] == (
            np.sign(row["baselinePredicted"]) == np.sign(row["actual"]))
        assert row["ditheredSignAgreement"] == (
            np.sign(row["ditheredPredicted"]) == np.sign(row["actual"]))

    baseline = np.asarray([[r["baselinePredicted"], r["actual"]] for r in rows])
    dithered = np.asarray([[r["ditheredPredicted"], r["actual"]] for r in rows])
    rho_baseline = spearman(baseline[:, 0], baseline[:, 1])
    rho_dithered = spearman(dithered[:, 0], dithered[:, 1])
    lower = bootstrap_lower(dithered, SEED)
    delta_lower = paired_delta_lower(baseline, dithered, SEED + 1)
    sign_baseline = float(np.mean(np.sign(baseline[:, 0]) == np.sign(baseline[:, 1])))
    sign_dithered = float(np.mean(np.sign(dithered[:, 0]) == np.sign(dithered[:, 1])))
    cost_ratio = (result["dithered"]["gradientSeconds"] /
                  result["baseline"]["gradientSeconds"])

    observed = {
        "rhoBaseline": rho_baseline,
        "rhoDithered": rho_dithered,
        "bootstrap95Lower": lower,
        "pairedRhoDelta95Lower": delta_lower,
        "signBaseline": sign_baseline,
        "signDithered": sign_dithered,
        "costRatio": cost_ratio,
    }
    claimed = {
        "rhoBaseline": result["baseline"]["rho"],
        "rhoDithered": result["dithered"]["rho"],
        "bootstrap95Lower": result["dithered"]["bootstrap95Lower"],
        "pairedRhoDelta95Lower": result["dithered"]["pairedRhoDelta95Lower"],
        "signBaseline": result["baseline"]["signAgreement"],
        "signDithered": result["dithered"]["signAgreement"],
        "costRatio": result["dithered"]["eightGradientCostRatio"],
    }
    for key, value in observed.items():
        assert abs(value - claimed[key]) < 1e-12, (key, value, claimed[key])

    thresholds = result["thresholds"]
    passed = bool(
        rho_dithered >= thresholds["rhoAtLeast"] and
        lower > thresholds["rhoBootstrap95LowerGreaterThan"] and
        sign_dithered >= thresholds["signAgreementAtLeast"] and
        delta_lower > thresholds["pairedRhoDelta95LowerGreaterThan"] and
        sign_dithered > sign_baseline and
        cost_ratio <= thresholds["computeCostRatioAtMost"])
    assert not passed and result["status"] == "fail_diagnostic"
    assert result["decision"] == "do not proceed to optimizer updates"

    audit = {
        "schema": "manymesh-fsr1-qem-dithered-gradient-audit-v1",
        "status": "pass_audit",
        "result_sha256": digest(RESULT),
        "input_receipt_hashes": hashes,
        "direction_count": len(rows),
        "training_views": result["training_views"],
        "nontraining_views_decoded_or_scored": result["nontraining_views_read"],
        "capture_files_hash_checked_for_all_ring_views": True,
        "observed": observed,
        "claimed": claimed,
        "diagnostic_status": result["status"],
        "decision": result["decision"],
        "scope": "aggregate and bootstrap audit; capture hashes were verified by the original runner",
    }
    AUDIT.write_text(json.dumps(audit, indent=2, allow_nan=False) + "\n",
                     encoding="utf-8", newline="\n")
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    main()
