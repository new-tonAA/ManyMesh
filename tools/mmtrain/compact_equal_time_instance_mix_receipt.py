"""Export a compact, re-analyzable receipt from the full local capture."""

import argparse
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EXPECTED_RAW_SHA256 = "4a1ba34dce4a3a54cb9a730e64770f00c2feda3bdb4d7a397057e65cd2a4aba1"
MODE_FIELDS = ("gpu_ms", "image_sha256", "quality", "silhouette_xor_fraction")
TOP_FIELDS = (
    "scope", "reference", "size", "reference_size", "adapter", "wgpu",
    "python", "numpy", "fast_simplification", "frames_per_batch", "batches",
    "asset_receipt_sha256", "stock_cut_receipt_sha256",
    "stock_manifest_sha256_recorded", "scripts", "screen_kind",
    "candidate_eligibility", "modes", "limitations", "timestamp_retries",
)


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT /
                        "out/equal-gpu-reconstructed-20261128/instance-mix-result.json")
    parser.add_argument("--output", type=Path, default=ROOT /
                        "tools/mmtrain/equal_gpu_time_instance_mix_capture_20261128.json")
    args = parser.parse_args()
    raw_hash = sha256(args.input)
    if raw_hash != EXPECTED_RAW_SHA256:
        raise ValueError(f"Unexpected raw capture receipt: {raw_hash}")
    raw = json.loads(args.input.read_text(encoding="utf-8"))
    compact = {key: raw[key] for key in TOP_FIELDS}
    compact["source_raw_capture_sha256"] = raw_hash
    compact["assets"] = {
        name: {key: value[key] for key in (
            "license", "input_obj_sha256", "source_vertex_count",
            "source_face_count", "cluster1_face_count", "cluster2_face_count",
            "qem_face_count", "meshopt_face_count", "cluster1_topology_recomputed",
            "cluster1_topology_eligible") if key in value}
        for name, value in raw["assets"].items()
    }
    compact["scenes"] = {}
    for scene_name, scene in raw["scenes"].items():
        compact_scene = {
            "asset_order": scene["asset_order"],
            "lod_mix_selection": scene["lod_mix_selection"],
            "views": [],
        }
        for view in scene["views"]:
            compact_view = {"modes": {}}
            for mode_name, mode in view["modes"].items():
                compact_view["modes"][mode_name] = {
                    key: mode[key] for key in MODE_FIELDS if key in mode}
            compact_scene["views"].append(compact_view)
        compact["scenes"][scene_name] = compact_scene
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(compact, indent=2, allow_nan=False) + "\n",
                           encoding="utf-8", newline="\n")
    print(json.dumps({"raw_sha256": raw_hash,
                      "compact_sha256": sha256(args.output),
                      "compact_bytes": args.output.stat().st_size},
                     separators=(",", ":")))


if __name__ == "__main__":
    main()
