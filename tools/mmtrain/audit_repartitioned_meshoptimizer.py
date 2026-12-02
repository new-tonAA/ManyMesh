#!/usr/bin/env python3
"""Verify face exchanges, Iris Xe frame hashes, and paired PSNR for BC-11."""

import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path

import numpy as np

from audit_base_cut_quota_scores import check_log, psnr, read
from audit_base_cut_scores import ROOT, digest, load

ARMS = ("compact_partition", "angular_partition")
STOCK = "compatible_meshoptimizer"


def edges(triangles):
    for a, b, c in triangles.tolist():
        yield from (tuple(sorted(e)) for e in ((a, b), (b, c), (c, a)))


def audit_exchanges(record, assignment, ownership_root, seam_root):
    slug = record["asset"]
    owner_path, seam_path = ownership_root / f"{slug}.npz", seam_root / f"{slug}.npz"
    if digest(owner_path) != assignment["ownership_sha256"] or digest(seam_path) != assignment["seams_sha256"]:
        raise ValueError("Frozen source geometry changed")
    with np.load(owner_path, allow_pickle=False) as raw:
        ids, quotas, owners = (raw[k] for k in ("nodes", "quotas", "owners"))
    with np.load(seam_path, allow_pickle=False) as raw:
        faces = raw["faces"]
    if len(faces) != record["source_faces"] or quotas.tolist() != record["node_quotas"]:
        raise ValueError("Quota vector or source count differs")
    slot = {int(node): k for k, node in enumerate(ids)}
    used = set()
    covered = 0
    for pair in record["pairs"]:
        a, b = (slot[node] for node in pair["nodes"])
        if a in used or b in used:
            raise ValueError("Overlapping pair assignment")
        used.update((a, b))
        left, right = faces[owners == a], faces[owners == b]
        pair_source = np.concatenate((left, right))
        sizes = [len(left), len(right)]
        if sizes != pair["source_faces"] or pair["quotas"] != [quotas[a], quotas[b]]:
            raise ValueError("Paired counts do not reflect source ownership")
        if pair["status"] != "admitted":
            continue
        incidence = Counter(edges(pair_source))
        exterior = set(faces[np.logical_and(owners != a, owners != b)].ravel())
        exterior.update(v for e, n in incidence.items() if n == 1 for v in e)
        by_facet = np.repeat((0, 1), sizes)
        movements = []
        for arm in ARMS:
            record_arm = pair["objectives"][arm]
            changes = record_arm["moved_face_indices"]
            if (changes != sorted(set(changes)) or len(changes) > 24
                    or any(i < 0 or i >= len(pair_source) for i in changes)
                    or set(pair_source[changes].ravel()) & exterior):
                raise ValueError("Unbalanced or exterior face change")
            labels = by_facet.copy()
            labels[changes] = 1 - labels[changes]
            if np.bincount(labels, minlength=2).tolist() != sizes:
                raise ValueError("An exchange did not preserve source patch size")
            cut = set(edges(pair_source[labels == 0])) & set(edges(pair_source[labels == 1]))
            if len(cut) != record_arm["cut_edges"]:
                raise ValueError("Cut-edge count disagrees with the label replay")
            movements.append(changes)
        distinct = movements[0] != movements[1]
        if distinct != pair["distinct"]:
            raise ValueError("Recorded distinct-partition flag disagrees with labels")
        if distinct:
            covered += sum(sizes)
    if covered != record["distinct_partition_source_faces"]:
        raise ValueError("Partition coverage differs from replayed input labels")
    return covered


def audit_images(record, source):
    frames = defaultdict(list)
    worst = 0.0
    refs = {r["distance"]: r for r in source["runs"] if r["arm"] == "reference_full"}
    runs = {(r["arm"], r["distance"]): r for r in record["runs"]}
    views = {(r["distance"], r["view"]): r["scores"] for r in record["views"]}
    if len(views) != 24 or len(record["runs"]) != 4 or set(runs) != {(a, d) for a in ARMS for d in refs}:
        raise ValueError("Expected 24 paired views for each candidate")
    for d, reference in refs.items():
        images = [load(r) for r in reference["images"]]
        for arm in ARMS:
            run = runs[arm, d]
            check_log(run, reference)
            for i, (src, img) in enumerate(zip(images, run["images"], strict=True)):
                if Path(img["path"]).name != f"frame_v{i:02d}.png":
                    raise ValueError("Frame order and camera identity differ")
                value = psnr(src, img)
                worst = max(worst, abs(value - views[d, i][arm]["psnr_db"]))
                frames[arm].append(value)
    if not all(len(frames[arm]) == 24 for arm in ARMS):
        raise ValueError("Incomplete frame set")
    means = {arm: math.fsum(v) / len(v) for arm, v in frames.items()}
    worst = max(worst, *(abs(ps - record["means"][arm]["psnr_db"]) for arm, ps in means.items()))
    return means, worst


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("score", type=Path)
    for name in ("geometry", "ownership", "seams", "out"):
        parser.add_argument(f"--{name}", required=True, type=Path)
    args = parser.parse_args()
    tools = ROOT / "tools/mmtrain"
    atlas_path = tools / "operator_floor_decomposition_20261201.json"
    bc7_path = tools / "base_cut_bc7_scores_20261203.json"
    bc3_geo = tools / "base_cut_bc3_geometry_20261202.json"
    receipts = (args.score, args.geometry, args.ownership, atlas_path, bc7_path)
    score, geometry, ownership, atlas, bc7 = map(read, receipts)
    if (score["status"] != "complete" or score["geometry_sha256"] != digest(args.geometry)
            or score["reference_sha256"] != digest(atlas_path) or score["bc7_scores_sha256"] != digest(bc7_path)
            or read(bc3_geo)["bc2_ownership_sha256"] != digest(args.ownership)
            or ownership["seam_receipt_sha256"] != digest(args.seams)):
        raise ValueError("Archived source and run receipts do not match")
    geometry_rows = {r["asset"]: r for r in geometry["assets"]}
    assignments = {r["asset"]: r for r in ownership["assets"]}
    refs = {r["asset"]: r for r in atlas["assets"]}
    stock = {r["asset"]: r for r in bc7["assets"] if r["status"] == "scored"}
    if len(score["assets"]) != 12 or {r["asset"] for r in score["assets"]} != geometry_rows.keys():
        raise ValueError("Scores omit frozen cohort members")
    groups = defaultdict(lambda: defaultdict(list))
    total, coverage = 0, 0
    max_error = 0.0
    for row in score["assets"]:
        slug = row["asset"]
        geo = geometry_rows[slug]
        if row["status"] != "scored":
            if geo["status"] == "eligible" or row["status"] != geo["status"]:
                raise ValueError("Geometry-admitted model lacks a score")
            continue
        if (geo["status"] != "eligible" or row["faces"] != stock[slug]["faces"]
                or row["faces"] != geo["target_faces"] or row["group"] != stock[slug]["group"]):
            raise ValueError("Scored output is not paired at the archived budget")
        changed = audit_exchanges(geo, assignments[slug], args.ownership.parent, args.seams.parent)
        if changed != row["distinct_partition_source_faces"]:
            raise ValueError("Geometry coverage differs from scores")
        coverage += 4 * changed >= geo["source_faces"]
        values, error = audit_images(row, refs[slug])
        total += 48
        max_error = max(max_error, error)
        values[STOCK] = stock[slug]["means"][STOCK]["psnr_db"]
        for arm, base in ((ARMS[1], ARMS[0]), (ARMS[1], STOCK), (ARMS[0], STOCK)):
            groups[arm, base][row["group"]].append(values[arm] - values[base])
    if total != score["scored_assets"] * 48 or max_error > 1e-9 or coverage != score["models_with_distinct_coverage"]:
        raise ValueError("Coverage and raw PSNR audit failed")
    results = {}
    for (arm, base), grouped in groups.items():
        values = [math.fsum(v) / len(v) for v in grouped.values()]
        draws = np.random.default_rng(20261211).integers(len(values), size=(20_000, len(values)))
        interval = np.quantile(np.asarray(values)[draws].mean(axis=1), [0.025, 0.975])
        mean = math.fsum(values) / len(values)
        prior = score["effects"][arm][base]["psnr_db"]
        if abs(prior["mean"] - mean) > 1e-9 or not np.allclose(interval, prior["ci95_percentile"], rtol=0, atol=1e-9):
            raise ValueError("Paired source-group estimate disagrees with raw data")
        results.setdefault(arm, {})[base] = {"mean": mean, "ci95_db": interval.tolist()}
    report = {"status": "pass", "frames": total, "models_with_distinct_coverage": coverage,
              "max_psnr_error_db": max_error, "effects_psnr_db": results,
              "score_sha256": digest(args.score), "script_sha256": digest(Path(__file__))}
    with args.out.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, indent=2, allow_nan=False)
        f.write("\n")
    print(f"Verified {total} frame scores and {coverage} covered models", flush=True)


if __name__ == "__main__":
    main()
