#!/usr/bin/env python3
"""Score the frozen held-out candidates with NVIDIA FLIP in WSL."""

import hashlib
import json
import platform
from pathlib import Path

import flip_evaluator
import importlib.metadata


ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "out/fsr1-multicut-secant-optimizer-20261128-image-probes"
DERIVATIVES = ROOT / "tools/mmtrain/filament_fsr1_multicut_secant_optimizer_20261128_DERIVATIVES.json"
PREFLIGHT = ROOT / "tools/mmtrain/filament_fsr1_multicut_secant_optimizer_20261128_PREFLIGHT_FROZEN_V3.json"
PROTOCOL = ROOT / "tools/mmtrain/FILAMENT_FSR1_RANDOM_FEASIBLE_SEARCH_20261128_HELDOUT_CONTINUATION_PROTOCOL.md"
V3_RESULT = ROOT / "out/fsr1-random-feasible-search-20261128-v3/result.json"
OUT = ROOT / "out/fsr1-random-feasible-search-20261128-v3/heldout_flip_continuation.json"
EXPECTED_DERIVATIVES = "1377d6563e4504e6f9086037ba37ca8852337272145d894b89a12384d3fea71c"
EXPECTED_PREFLIGHT = "eb2f1e5fd64cb47f386fabc6844a23f641c13e013b6fa86f700f5da48c0d3ca3"
EXPECTED_V3_STATUS = "interrupted_heldout_metric_dependency_missing"
EXPECTED_SELECTION = {
    "mmlg_0.25": (16, "minus"),
    "mmlg_0.50": (16, "minus"),
    "mmlg_0.75": (16, "minus"),
    "control_0_2286": (10, "minus"),
    "control_1_5290": (29, "plus"),
    "control_2_7934": (19, "plus"),
}


def digest(path):
    value = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            value.update(block)
    return value.hexdigest()


def from_windows_relative(value):
    return ROOT / Path(value.replace("\\", "/"))


def main():
    if OUT.exists():
        raise FileExistsError(f"refusing to overwrite {OUT}")
    if importlib.metadata.version("flip-evaluator") != "1.7":
        raise ValueError("the isolated NVIDIA FLIP evaluator must be version 1.7")
    result = json.loads(V3_RESULT.read_text(encoding="utf-8"))
    receipt = json.loads(DERIVATIVES.read_text(encoding="utf-8"))
    preflight = json.loads(PREFLIGHT.read_text(encoding="utf-8"))
    if result["status"] != EXPECTED_V3_STATUS:
        raise ValueError("v3 training-selection receipt status changed")
    if digest(DERIVATIVES) != EXPECTED_DERIVATIVES:
        raise ValueError("frozen derivative receipt hash mismatch")
    if digest(PREFLIGHT) != EXPECTED_PREFLIGHT:
        raise ValueError("frozen preflight hash mismatch")
    if result["protocol_sha256"] != digest(
            ROOT / "tools/mmtrain/FILAMENT_FSR1_RANDOM_FEASIBLE_SEARCH_20261128_PROTOCOL_V3.md"):
        raise ValueError("v3 protocol changed after candidate selection")
    if result["source_derivative_receipt_sha256"] != EXPECTED_DERIVATIVES:
        raise ValueError("v3 result is not bound to the frozen derivative receipt")
    if result["source_preflight_sha256"] != EXPECTED_PREFLIGHT:
        raise ValueError("v3 result is not bound to the frozen geometry preflight")
    if not result["all_six_arms_have_training_descent"]:
        raise ValueError("six-arm training gate did not pass")
    if result["runner_sha256"] != digest(
            ROOT / "tools/mmtrain/run_fsr1_random_feasible_search.py"):
        raise ValueError("v3 runner changed after training selection")

    candidate_rows = {}
    for key, expected in EXPECTED_SELECTION.items():
        selected = result["candidate_selection"][key]["selected_on_training"]
        actual = (selected["direction"], selected["sign"])
        if actual != expected:
            raise ValueError(f"locked candidate selection changed for {key}: {actual}")
        row = next(item for item in receipt["directions"][key]
                   if int(item["direction"]) == expected[0])
        frames = row["captures"][expected[1]]["fsr"]["frames"]
        frame_hashes = row["captures"][expected[1]]["fsr"]["frame_sha256"]
        if len(frames) != 12 or len(frame_hashes) != 12:
            raise ValueError(f"expected twelve frozen FSR frames for {key}")
        candidate_rows[key] = (frames, frame_hashes)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    output = {
        "schema": 1,
        "status": "scoring_heldout_flIP",
        "v3_result_sha256": digest(V3_RESULT),
        "v3_protocol_sha256": result["protocol_sha256"],
        "continuation_protocol_sha256": digest(PROTOCOL),
        "runner_sha256": digest(__file__),
        "derivative_receipt_sha256": digest(DERIVATIVES),
        "preflight_sha256": digest(PREFLIGHT),
        "flip_evaluator_version": importlib.metadata.version("flip-evaluator"),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "settings": {"dynamic_range": "LDR", "inputs_rgb": True,
                     "apply_magma": False, "compute_mean_error": True,
                     "pixels_per_degree": 67.0},
        "duplicate_first_attempt_disclosed": True,
        "per_arm": {},
        "reference_sha256": {},
    }
    OUT.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")

    for key, (frames, frame_hashes) in candidate_rows.items():
        rows = []
        for view in range(8, 12):
            relative = frames[view]
            candidate = from_windows_relative(relative)
            if digest(candidate) != frame_hashes[view]:
                raise ValueError(f"candidate FSR frame hash mismatch: {key} v{view:02d}")
            reference = DATA / "source_reference" / f"frame_v{view:02d}.png"
            ref_hash = digest(reference)
            previous = output["reference_sha256"].get(f"v{view:02d}")
            if previous is not None and previous != ref_hash:
                raise ValueError(f"source reference changed during scoring: v{view:02d}")
            output["reference_sha256"][f"v{view:02d}"] = ref_hash
            _, mean_error, _ = flip_evaluator.evaluate(
                str(reference), str(candidate), "LDR", inputsRGB=True,
                applyMagma=False, computeMeanError=True,
                parameters={"ppd": 67.0})
            rows.append({"view": view, "ldr_flip": float(mean_error),
                         "candidate_sha256": frame_hashes[view],
                         "reference_sha256": ref_hash})
            output["per_arm"][key] = {
                "per_view": rows,
                "mean_ldr_flip": sum(row["ldr_flip"] for row in rows) / len(rows),
            }
            OUT.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")

    output["status"] = "completed_flIP_heldout_scoring"
    OUT.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: value["mean_ldr_flip"]
                      for key, value in output["per_arm"].items()}, indent=2))


if __name__ == "__main__":
    main()
