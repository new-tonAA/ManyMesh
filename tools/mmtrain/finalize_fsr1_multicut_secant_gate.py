#!/usr/bin/env python3
"""Record the frozen no-held-out decision from the completed line search."""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "out/fsr1-multicut-secant-optimizer-20261128-image-probes"
OPTIMIZER_OUT = DATA / "optimizer-v4"
PREFLIGHT = ROOT / "tools/mmtrain/filament_fsr1_multicut_secant_optimizer_20261128_PREFLIGHT_FROZEN_V3.json"
DERIVATIVES = ROOT / "tools/mmtrain/filament_fsr1_multicut_secant_optimizer_20261128_DERIVATIVES.json"
PROTOCOL = ROOT / "tools/mmtrain/FILAMENT_FSR1_MULTICUT_SECANT_OPTIMIZER_20261128_PROTOCOL.md"
OPTIMIZER_SOURCE = ROOT / "tools/mmtrain/optimize_fsr1_multicut_secant.py"
PARTIAL = OPTIMIZER_OUT / "line_search.partial.json"
RESULT = ROOT / "tools/mmtrain/filament_fsr1_multicut_secant_optimizer_20261128_RESULT.json"
REPORT = ROOT / "tools/mmtrain/FILAMENT_FSR1_MULTICUT_SECANT_OPTIMIZER_20261128_RESULT.md"


def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def main():
    if RESULT.exists() or REPORT.exists():
        raise FileExistsError("refusing to overwrite optimizer gate result")
    preflight = json.loads(PREFLIGHT.read_text(encoding="utf-8"))
    derivative = json.loads(DERIVATIVES.read_text(encoding="utf-8"))
    partial = json.loads(PARTIAL.read_text(encoding="utf-8"))
    if preflight["protocol_sha256"] != sha(PROTOCOL):
        raise ValueError("geometry preflight protocol hash mismatch")
    if derivative["status"] != "directional_gate_pass":
        raise ValueError("directional gate did not pass")
    if partial["protocol_sha256"] != sha(PROTOCOL):
        raise ValueError("line search protocol hash mismatch")
    if partial["derivative_receipt_sha256"] != sha(DERIVATIVES):
        raise ValueError("line search does not match derivative receipt")
    expected_multipliers = [1.0, 0.5, 0.25, 0.125]
    if [row["multiplier"] for row in partial["line_search"]] != expected_multipliers:
        raise ValueError("line search multiplier sequence differs from protocol")
    accepted = partial["accepted"]
    missing = sorted({"mmlg_0.25", "mmlg_0.50", "mmlg_0.75",
                      "control_0_2286", "control_1_5290", "control_2_7934"} - set(accepted))
    if missing != ["control_0_2286", "control_1_5290"]:
        raise ValueError(f"unexpected rejected optimizer entities: {missing}")

    base = derivative["base_results"]
    mmlg_keys = ["mmlg_0.25", "mmlg_0.50", "mmlg_0.75"]
    baseline_mmlg = sum(base[key]["training_loss"] for key in mmlg_keys) / len(mmlg_keys)
    quarter = partial["line_search"][2]
    eighth = partial["line_search"][3]
    controls = {
        "control_0_2286": {
            "baseline_training_loss": base["control_0_2286"]["training_loss"],
            "legal_losses": {"0.25": quarter["control_training_losses"]["control_0_2286"],
                             "0.125": eighth["control_training_losses"]["control_0_2286"]},
            "rejection": "legal candidates did not lower training loss",
        },
        "control_1_5290": {
            "baseline_training_loss": base["control_1_5290"]["training_loss"],
            "legal_losses": {},
            "rejection": "all four steps violated the oriented face-normal floor",
        },
        "control_2_7934": {
            "baseline_training_loss": base["control_2_7934"]["training_loss"],
            "legal_losses": {"0.125": eighth["control_training_losses"]["control_2_7934"]},
            "accepted_multiplier": accepted["control_2_7934"],
        },
    }
    if not (quarter["mmlg_pooled_training_loss"] < baseline_mmlg):
        raise ValueError("shared MMLG candidate was not a strict training-loss improvement")
    if controls["control_0_2286"]["legal_losses"]["0.25"] < controls["control_0_2286"]["baseline_training_loss"]:
        raise ValueError("control 0.25 should have been accepted")
    if controls["control_0_2286"]["legal_losses"]["0.125"] < controls["control_0_2286"]["baseline_training_loss"]:
        raise ValueError("control 0.125 should have been accepted")
    if not (controls["control_2_7934"]["legal_losses"]["0.125"] <
            controls["control_2_7934"]["baseline_training_loss"]):
        raise ValueError("QEM control's accepted line-search loss is not lower")

    receipt = {
        "schema": 1,
        "status": "stopped_before_heldout_quality",
        "decision": "close_this_one_step_shared_dag_secant_configuration",
        "reason": "Two required independently updated exact-face controls had no legal training-loss-decreasing step within the frozen line search.",
        "protocol_sha256": sha(PROTOCOL),
        "preflight_sha256": sha(PREFLIGHT),
        "derivative_receipt_sha256": sha(DERIVATIVES),
        "line_search_receipt_sha256": sha(PARTIAL),
        "optimizer_runner_sha256": sha(OPTIMIZER_SOURCE),
        "directional_runner_sha256": derivative["runner_sha256"],
        "shared_mmlg": {
            "accepted_multiplier": accepted["mmlg_0.25"],
            "pooled_baseline_training_loss": baseline_mmlg,
            "pooled_training_loss_at_quarter_step": quarter["mmlg_pooled_training_loss"],
            "strict_training_loss_reduction": True,
            "all_three_cuts_share_one_position_field": True,
        },
        "controls": controls,
        "line_search": partial["line_search"],
        "heldout_images_read": False,
        "heldout_quality_metrics": None,
        "hardware_gpu_or_mobile_claim": None,
        "limitations": ["single reused Thingi10K train asset 84736",
                        "WSL2 Vulkan software-rendering environment",
                        "training loss is not held-out image quality",
                        "no SIGGRAPH novelty or mobile-performance evidence"],
    }
    RESULT.write_text(json.dumps(receipt, indent=2, allow_nan=False) + "\n",
                      encoding="utf-8", newline="\n")
    (OPTIMIZER_OUT / "result.json").write_text(json.dumps(receipt, indent=2, allow_nan=False) + "\n",
                                                encoding="utf-8", newline="\n")
    report = f"""# Filament FSR1 multi-cut secant optimizer: gate result

Status: **stopped before held-out quality scoring**.

## Decision

The midpoint FSR1 derivative gate passed on all three shared DAG cuts, all
three exact-face controls, and the pooled DAG score. The fixed graph-preconditioned
update found a legal shared MMLG step at multiplier 1/4 and a legal QEM control
step at 1/8. It did not find a legal training-loss-decreasing step for either
meshoptimizer control. The frozen protocol requires stopping in that case, so
no held-out image metrics were computed.

## Training line search

| Entity | Baseline MSE | Result |
|---|---:|---|
| Shared MMLG, pooled 3 cuts | {baseline_mmlg:.9g} | 1/4 step accepted at {quarter['mmlg_pooled_training_loss']:.9g} |
| meshoptimizer, 2,286 faces | {controls['control_0_2286']['baseline_training_loss']:.9g} | Legal 1/4 and 1/8 steps did not lower loss |
| meshoptimizer, 5,290 faces | {controls['control_1_5290']['baseline_training_loss']:.9g} | All four steps violated the normal-ratio floor |
| QEM, 7,934 faces | {controls['control_2_7934']['baseline_training_loss']:.9g} | 1/8 step accepted at {controls['control_2_7934']['legal_losses']['0.125']:.9g} |

The 1 and 1/2 multipliers violated the normal-ratio floor on the shared DAG
and the controls. The 1/4 shared step passed structural checks. Meshoptimizer
at 2,286 faces was structurally legal at 1/4 and 1/8, but neither step improved
its training loss. The 5,290-face meshoptimizer control failed the normal gate
at every multiplier. QEM was legal and improved training loss only at 1/8.

## Directional derivative gate

All gates passed before the update was proposed. Primal CPU FSR1 parity had mean
RMSE {derivative['primal_gate']['mean_rmse']:.6g}, maximum RMSE
{derivative['primal_gate']['max_rmse']:.6g}, and mean RGB correlation
{derivative['primal_gate']['mean_pearson']:.6g}. The renderer was Vulkan under
WSL2 on this workstation; this is not hardware GPU or mobile evidence.

| Group | Spearman ρ | Bootstrap 95% lower | Sign agreement |
|---|---:|---:|---:|
"""
    for key, gate in derivative["directional_gates"].items():
        report += (f"| {key} | {gate['spearman_rho']:.3f} | "
                   f"{gate['bootstrap_95_lower']:.3f} | {gate['sign_agreement']:.1%} |\n")
    report += f"""
## Reproduction artifacts

- Frozen protocol: [protocol](FILAMENT_FSR1_MULTICUT_SECANT_OPTIMIZER_20261128_PROTOCOL.md)
- Geometry preflight: [receipt](filament_fsr1_multicut_secant_optimizer_20261128_PREFLIGHT_FROZEN_V3.json)
- Directional probes and gate: [receipt](filament_fsr1_multicut_secant_optimizer_20261128_DERIVATIVES.json)
- Training line search: [partial receipt](../../out/fsr1-multicut-secant-optimizer-20261128-image-probes/optimizer-v4/line_search.partial.json)
- Final machine-readable result: [receipt](filament_fsr1_multicut_secant_optimizer_20261128_RESULT.json)

No candidate held-out image was scored or inspected. The pooled training decrease
does not establish generalization or a quality improvement. This closes only
the frozen one-step shared-DAG secant configuration.
"""
    REPORT.write_text(report, encoding="utf-8", newline="\n")
    print(json.dumps({"status": receipt["status"], "decision": receipt["decision"],
                      "shared_mmlg": receipt["shared_mmlg"],
                      "control_rejections": {k: v["rejection"] for k, v in controls.items()
                                             if "rejection" in v}}, indent=2))


if __name__ == "__main__":
    main()
