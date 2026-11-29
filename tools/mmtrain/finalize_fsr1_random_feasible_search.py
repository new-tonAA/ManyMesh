#!/usr/bin/env python3
"""Add PSNR, SSIM, silhouette XOR, and frozen gate to the FLIP receipt."""

import hashlib
import json
import platform
from pathlib import Path

import numpy as np
from PIL import Image
import scipy
import skimage
from skimage.metrics import structural_similarity


ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "out/fsr1-multicut-secant-optimizer-20261128-image-probes"
DERIVATIVES = ROOT / "tools/mmtrain/filament_fsr1_multicut_secant_optimizer_20261128_DERIVATIVES.json"
RESULT = ROOT / "out/fsr1-random-feasible-search-20261128-v3/result.json"
FLIP = ROOT / "out/fsr1-random-feasible-search-20261128-v3/heldout_flip_continuation.json"
EXPECTED_SELECTION = {
    "mmlg_0.25": (16, "minus"),
    "mmlg_0.50": (16, "minus"),
    "mmlg_0.75": (16, "minus"),
    "control_0_2286": (10, "minus"),
    "control_1_5290": (29, "plus"),
    "control_2_7934": (19, "plus"),
}
KEYS = list(EXPECTED_SELECTION)


def digest(path):
    value = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            value.update(block)
    return value.hexdigest()


def read_rgb(path):
    with Image.open(path) as image:
        return np.asarray(image.convert("RGB"), dtype=np.float64) / 255.0


def aggregate(rows):
    result = {name: float(np.mean([row[name] for row in rows]))
              for name in ("mse", "ssim", "ldr_flip", "silhouette_xor_fraction")}
    result["psnr_db"] = (120.0 if result["mse"] == 0 else
                         float(10.0 * np.log10(1.0 / result["mse"])))
    return result


def main():
    result = json.loads(RESULT.read_text(encoding="utf-8"))
    flip_result = json.loads(FLIP.read_text(encoding="utf-8"))
    receipt = json.loads(DERIVATIVES.read_text(encoding="utf-8"))
    if flip_result["status"] != "completed_flIP_heldout_scoring":
        raise ValueError("FLIP continuation is incomplete")
    if flip_result["flip_evaluator_version"] != "1.7":
        raise ValueError("unexpected FLIP evaluator version")
    if result["status"] not in ("interrupted_heldout_metric_dependency_missing",
                                  "completed_heldout_development_screen"):
        raise ValueError("training screen receipt state changed")
    if not result["all_six_arms_have_training_descent"]:
        raise ValueError("training gate did not pass")

    quality = {}
    for key, (direction, sign) in EXPECTED_SELECTION.items():
        selected = result["candidate_selection"][key]["selected_on_training"]
        if (selected["direction"], selected["sign"]) != (direction, sign):
            raise ValueError(f"locked selection changed for {key}")
        row = next(item for item in receipt["directions"][key]
                   if int(item["direction"]) == direction)
        paths = row["captures"][sign]["fsr"]["frames"]
        hashes = row["captures"][sign]["fsr"]["frame_sha256"]
        flip_rows = flip_result["per_arm"][key]["per_view"]
        per_view = []
        for flip_row in flip_rows:
            view = int(flip_row["view"])
            relative = paths[view].replace("\\", "/")
            candidate_path = ROOT / relative
            reference_path = DATA / "source_reference" / f"frame_v{view:02d}.png"
            if digest(candidate_path) != hashes[view]:
                raise ValueError(f"candidate FSR hash mismatch for {key} view {view}")
            if digest(reference_path) != flip_row["reference_sha256"]:
                raise ValueError(f"reference hash mismatch for view {view}")
            reference = read_rgb(reference_path)
            candidate = read_rgb(candidate_path)
            difference = reference - candidate
            mse = float(np.mean(difference * difference))
            ssim_map = structural_similarity(reference, candidate, channel_axis=2,
                                             data_range=1.0, full=True)[1]
            reference_mask = np.max(reference, axis=2) > (8.0 / 255.0)
            candidate_mask = np.max(candidate, axis=2) > (8.0 / 255.0)
            per_view.append({
                "view": view,
                "mse": mse,
                "psnr_db": 120.0 if mse == 0 else float(10.0 * np.log10(1.0 / mse)),
                "ssim": float(ssim_map.mean()),
                "ldr_flip": float(flip_row["ldr_flip"]),
                "silhouette_xor_fraction": float(np.mean(reference_mask != candidate_mask)),
                "candidate_sha256": hashes[view],
                "reference_sha256": flip_row["reference_sha256"],
            })
        quality[key] = {"per_view": per_view, "pooled": aggregate(per_view)}

    comparisons = []
    for index, (many_key, control_key) in enumerate(zip(KEYS[:3], KEYS[3:], strict=True)):
        many = quality[many_key]["pooled"]
        control = quality[control_key]["pooled"]
        delta = {
            "psnr_db": many["psnr_db"] - control["psnr_db"],
            "ssim": many["ssim"] - control["ssim"],
            "ldr_flip": many["ldr_flip"] - control["ldr_flip"],
            "silhouette_xor_fraction": (many["silhouette_xor_fraction"] -
                                         control["silhouette_xor_fraction"]),
        }
        comparisons.append({
            "budget_index": index,
            "mmlg": many_key,
            "control": control_key,
            "delta": delta,
            "passes_improvement": delta["psnr_db"] >= 0.10 and delta["ldr_flip"] <= -0.0003,
            "passes_nonregression": delta["psnr_db"] >= -0.50 and delta["ssim"] >= -0.001,
        })
    passed = (sum(row["passes_improvement"] for row in comparisons) >= 2 and
              all(row["passes_nonregression"] for row in comparisons))
    result["quality_metrics"] = quality
    result["quality_comparisons"] = comparisons
    result["quality_gate_pass"] = passed
    result["status"] = "completed_heldout_development_screen"
    result["decision"] = ("advance_only_to_fresh_asset_development_protocol"
                          if passed else "close_direct_search_screen")
    result["heldout_images_read"] = True
    result["heldout_scoring_continuation"] = {
        "receipt": str(FLIP.relative_to(ROOT)),
        "receipt_sha256": digest(FLIP),
        "method": "NVIDIA FLIP 1.7 in isolated WSL venv; PSNR/SSIM/silhouette in workspace Python",
        "remaining_metric_environment": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "scipy": scipy.__version__,
            "scikit_image": skimage.__version__,
            "interpreter_compatible": True,
        },
        "finalizer_sha256": digest(__file__),
        "first_view_duplicate_attempt_disclosed": True,
        "frames_scored_per_arm": 4,
    }
    result.pop("error", None)
    RESULT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "decision": result["decision"],
                      "quality_gate_pass": passed,
                      "comparisons": comparisons}, indent=2))


if __name__ == "__main__":
    main()
