#!/usr/bin/env python3
"""Adjudicate whether directional scores are interpretable after parity audit."""

import argparse
import hashlib
import json
from pathlib import Path


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gradient-score", type=Path, required=True)
    parser.add_argument("--parity-score", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    gradient = json.loads(args.gradient_score.read_text(encoding="utf-8"))
    parity = json.loads(args.parity_score.read_text(encoding="utf-8"))
    if gradient["status"] != "scored" or parity["status"] != "scored":
        raise ValueError("Both the directional and parity receipts must be scored")
    parity_ok = bool(parity["all_pairs_pass"])
    if parity_ok:
        decision = gradient["decision"]
        interpretation = "Directional gate may be interpreted for this one-asset feasibility screen."
    else:
        decision = "ineligible_for_surrogate_conclusion_renderer_parity_failed"
        interpretation = (
            "The directional statistic is retained as exploratory data, but the CPU and D3D12 "
            "images did not meet the parity protocol. Do not conclude that CPU differentiable "
            "rendering generally fails or succeeds as a surrogate."
        )
    output = {
        "status": "posthoc_interpretation_audit",
        "decision": decision,
        "interpretation": interpretation,
        "posthoc_parity_audit": True,
        "parity_protocol_was_frozen_before_parity_captures": True,
        "parity_protocol_was_added_after_directional_score_was_seen": True,
        "gradient_score_sha256": sha(args.gradient_score),
        "parity_score_sha256": sha(args.parity_score),
        "gradient_decision_before_audit": gradient["decision"],
        "gradient_metrics": {key: gradient[key] for key in (
            "spearman_rho", "spearman_bootstrap_95_percentile_interval",
            "derivative_sign_agreement", "directions_n")},
        "parity_decision": parity["decision"],
        "parity_all_pairs_pass": parity_ok,
        "parity_pairs": parity["comparison_count"],
        "script_sha256": sha(Path(__file__)),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": output["status"], "decision": decision,
                      "parity_pairs": parity["comparison_count"]}))


if __name__ == "__main__":
    main()
