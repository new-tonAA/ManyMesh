#!/usr/bin/env python3
"""Measure exact static-cut sidecar bytes and codec quality.

The sidecar is the already serialized, normal-parity selected cut.  It is not
an MMB replacement: it drops the hierarchy and therefore only answers the
asset-load/static-cut transfer question.  Codec rows are compared against the
same exact cut, not against the original source mesh.
"""

import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from bench_geometry_codecs import checked_mesh, run_codecs  # noqa: E402
from cluster_decoder_quality import render  # noqa: E402
from compare_qem_meshopt_validation_70pct import image_metrics  # noqa: E402
from make_refinement_pairs import view_basis  # noqa: E402


SIZE = 192
VIEWS = 8
SAMPLES = 2
FLIP_PPD = 67.0


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def read_selected_ply(path):
    payload = path.read_bytes()
    header, binary = payload.split(b"end_header\n", 1)
    lines = header.decode("ascii").splitlines()
    vertex_count = next(int(line.split()[2]) for line in lines
                        if line.startswith("element vertex "))
    face_count = next(int(line.split()[2]) for line in lines
                      if line.startswith("element face "))
    has_attributes = (b"property float nx" in header and b"property float s" in header)
    vertex_stride = 32 if has_attributes else 12
    expected = vertex_count * vertex_stride + face_count * 21
    if b"format binary_little_endian 1.0" not in header or len(binary) != expected:
        raise ValueError(f"unsupported selected-cut PLY: {path}")
    vertices = np.frombuffer(binary, dtype="<f4", count=vertex_count * (vertex_stride // 4))
    records = np.frombuffer(binary, dtype=np.dtype([
        ("count", "u1"), ("index", "<u4", (3,)),
        ("material", "<u4"), ("submesh", "<u4")]),
        offset=vertex_count * vertex_stride, count=face_count)
    if not np.all(records["count"] == 3):
        raise ValueError(f"non-triangular face in {path}")
    positions = np.ascontiguousarray(
        vertices.reshape(vertex_count, vertex_stride // 4)[:, :3], dtype=np.float64)
    triangles = np.ascontiguousarray(records["index"], dtype=np.int64)
    if triangles.size and (triangles.min() < 0 or triangles.max() >= vertex_count):
        raise ValueError(f"invalid indices in {path}")
    return positions, triangles, has_attributes


def quality_against_reference(geometry, captured, bases):
    rows = []
    for basis, (reference, reference_coverage) in zip(bases, captured):
        image, coverage = render(*geometry, basis, SIZE, SAMPLES)
        rows.append(image_metrics(reference, image, reference_coverage, coverage, FLIP_PPD))
    mean = {key: float(np.mean([row[key] for row in rows]))
            for key in ("mse", "ssim", "flip", "coverage_mae",
                        "silhouette_xor_fraction")}
    mean["psnr_db"] = (-10.0 * float(np.log10(mean["mse"]))
                       if mean["mse"] > 0 else None)
    return mean


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", action="append", required=True,
                        help="LABEL=SELECTED_PLY:MMB")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    bases = [view_basis(view, VIEWS) for view in range(VIEWS)]
    report = {
        "status": "static_sparse_sidecar_codec_screen",
        "protocol": {"views": VIEWS, "size": SIZE, "samples_per_pixel": SAMPLES,
                      "flip_ppd": FLIP_PPD, "codec_bits": [8, 11, 14, 20]},
        "cases": [],
        "limitations": [
            "the raw sidecar is a complete selected cut and drops progressive hierarchy metadata",
            "codec rows encode positions and indices only; when present, exact normal/UV/material payload is retained only by the raw sidecar row",
            "CPU render and codec decode are not phone or complete-frame measurements",
        ],
    }
    for spec in args.case:
        label, paths = spec.split("=", 1)
        ply_name, mmb_name = paths.rsplit(":", 1)
        ply_path, mmb_path = Path(ply_name), Path(mmb_name)
        positions, triangles, has_attributes = read_selected_ply(ply_path)
        geometry = (positions, triangles)
        checked_mesh(*geometry)
        captured = [render(*geometry, basis, SIZE, SAMPLES) for basis in bases]
        raw = {
            "label": label,
            "ply": {"path": str(ply_path), "sha256": sha256(ply_path),
                    "bytes": ply_path.stat().st_size,
                    "vertices": len(geometry[0]), "faces": len(geometry[1]),
                    "attribute_layout": ("position_normal_uv" if has_attributes
                                         else "position_only")},
            "mmb": {"path": str(mmb_path), "sha256": sha256(mmb_path),
                    "bytes": mmb_path.stat().st_size},
        }
        raw["byte_reduction_vs_mmb"] = 1.0 - raw["ply"]["bytes"] / raw["mmb"]["bytes"]
        raw["exact_cut_quality"] = {"mean": {"psnr_db": None, "ssim": 1.0,
                                               "flip": 0.0,
                                               "silhouette_xor_fraction": 0.0}}
        codec_rows = []
        for row in run_codecs(*geometry, args.output.parent)["results"]:
            entry = {key: row[key] for key in ("codec", "bits", "bytes", "encodeMs",
                                                "decodeMs", "payloadSha256")
                     if key in row}
            if "error" in row:
                entry["error"] = row["error"]
            else:
                decoded = (np.asarray(row["positions"], dtype=np.float64).reshape(-1, 3),
                           np.asarray(row["indices"], dtype=np.int64).reshape(-1, 3))
                try:
                    checked_mesh(*decoded)
                    entry["topology_eligible"] = True
                    entry["quality_vs_exact_cut"] = quality_against_reference(
                        decoded, captured, bases)
                except ValueError as error:
                    entry["topology_eligible"] = False
                    entry["topology_error"] = str(error)
            codec_rows.append(entry)
        raw["codecs"] = codec_rows
        report["cases"].append(raw)
        print(label, raw["ply"]["bytes"], raw["mmb"]["bytes"],
              f"reduction={100.0 * raw['byte_reduction_vs_mmb']:.2f}%", flush=True)

    report["script_sha256"] = sha256(Path(__file__))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n",
                           encoding="utf-8")

if __name__ == "__main__":
    main()
