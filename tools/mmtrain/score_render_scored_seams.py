#!/usr/bin/env python3
"""Select seams on measured training losses and score the composed held-out mesh."""

import argparse
import statistics
from pathlib import Path
import time

import numpy as np

from audit_base_cut_quota_scores import check_log, read
from audit_base_cut_scores import load
from cluster_decoder_surface_quality import surface_metrics
from preflight_appearance_meshes import export_appearance_objs
from preflight_base_cut_seams import ROOT, digest, load_obj
from prepare_base_cut_controls import audit
from prepare_base_cut_quotas import audit_patch
from prepare_render_scored_seams import ALTS, ARM, BASE, compact
from run_operator_floor_decomposition_20261201 import (
    EXPECTED_BENCH_SHA256, EXPECTED_BENCH_SOURCE_SHA256, EXPECTED_DEVICE, group_bootstrap, pair_metrics, write_json,
)
from score_base_cut_controls import METRICS, hash_checked_views, verify_obj
from score_paired_face_allocation import capture_with_retry

TRAIN = tuple(range(0, 12, 2))
TEST = tuple(range(1, 12, 2))


def measure_sse(reference, pairs):
    return sum(int(np.square(ref - load(pairs[i])).sum(dtype=np.int64)) for i, ref in reference.items())


def compose(folder, row, selected, path, topology):
    npz = folder / "states.npz"
    if digest(npz) != row["npz_sha256"]:
        raise ValueError("Archived patch storage changed")
    with np.load(npz, allow_pickle=False) as d:
        points, faces, quotas = (d[k] for k in ("points", "faces", "quotas"))
        states = np.zeros(len(quotas), dtype=int)
        for r in selected:
            states[r["pair"]] = (BASE, *ALTS).index(r["chosen"])
        result = []
        for node, (k, quota) in enumerate(zip(states, quotas, strict=True)):
            src, cut = d[f"source_{node}_{k}"], d[f"cut_{node}_{k}"]
            if len(cut) != quota or audit_patch(points, cut) != audit_patch(points, src):
                raise ValueError("Composed patch changed topology or quota")
            result.append(cut)
    mesh = compact(points, np.concatenate(result))
    if audit(points, faces) != topology or audit(*mesh) != topology:
        raise ValueError("Composed mesh failed source topology check")
    return export_appearance_objs(path, {ARM: mesh})


def score(row, base, prior, reference, atlas, folder, out):
    start = time.perf_counter()
    slug = row["asset"]
    source = reference["geometry_inputs"]["reference_full"]
    source_path = Path(source["path"])
    if (digest(source_path) != source["sha256"] or base["faces"] != row["faces"] or prior["faces"] != row["faces"]
            or base["group"] != row["group"] or prior["group"] != row["group"]):
        raise ValueError("Full source mesh or paired comparison changed")
    reference_mesh = load_obj(source_path)
    topology = audit(*reference_mesh)
    refs = {r["distance"]: r for r in reference["runs"] if r["arm"] == "reference_full"}
    near = min(refs)
    for ref in refs.values():
        hash_checked_views(ref)
    train_images = {i: load(refs[near]["images"][i]) for i in TRAIN}
    base_run = next(r for r in base["runs"] if r["distance"] == near)
    check_log(base_run, refs[near])
    base_loss = measure_sse(train_images, base_run["images"])
    seen = {row["replay_sha256"][f"{BASE}.obj"]: (base_loss, None)}
    hashes = row["obj_sha256"]
    if digest(folder / "neutral.mtl") != hashes["neutral.mtl"]:
        raise ValueError("Training material does not match its hash")
    selection = []
    for edit in row["candidates"]:
        ranked = {BASE: {"rgb_sse": base_loss, "capture": None}}
        for arm in ALTS:
            mesh = folder / f"{edit['label']}_{arm}.obj"
            item = hashes[mesh.name]
            verify_obj(mesh, item, row["faces"], topology)
            if item not in seen:
                _, capture = capture_with_retry(atlas, refs[near], mesh, out / "training" / mesh.stem)
                check_log(capture, refs[near])
                seen[item] = (measure_sse(train_images, capture["images"]), capture)
            sse, capture = seen[item]
            ranked[arm] = {"rgb_sse": sse, "obj_sha256": item, "capture": capture}
        chosen = min((BASE, *ALTS), key=lambda arm: ranked[arm]["rgb_sse"])
        selection.append({**edit, "choices": ranked, "chosen": chosen})
        print(slug, edit["label"], chosen, flush=True)
    selection_seconds = time.perf_counter() - start
    chosen_mesh = out / "selected"
    final_hash = compose(folder, row, selection, chosen_mesh, topology)
    final = chosen_mesh / f"{ARM}.obj"
    verify_obj(final, final_hash[final.name], row["faces"], topology)
    base_views = {(r["distance"], r["view"]): r["metrics"] for r in base["views"]}
    proxy_views = {(r["distance"], r["view"]): r["scores"] for r in prior["views"]}
    global_views = {(r["distance"], r["view"]): r["native_meshoptimizer"] for r in reference["per_view"]}
    views, runs = [], []
    for distance, ref in refs.items():
        refs_paths = hash_checked_views(ref)
        paths, run = capture_with_retry(atlas, ref, final, out / "test" / str(distance))
        check_log(run, ref)
        runs.append({"distance": distance, **run})
        for i in TEST:
            key = distance, i
            results = {BASE: base_views[key], **proxy_views[key], "global_meshoptimizer": global_views[key],
                       ARM: pair_metrics(refs_paths[i], paths[i])}
            views.append({"distance": distance, "view": i, "scores": results})
    means = {a: {m: statistics.mean(v["scores"][a][m] for v in views) for m in METRICS} for a in views[0]["scores"]}
    geometry = surface_metrics(reference_mesh, load_obj(final), 100_000, 20261202)
    return {"asset": slug, "group": row["group"], "faces": row["faces"], "selection": selection, "near": near,
            "selection_seconds": selection_seconds, "training_captures": len(seen) - 1, "obj_sha256": final_hash,
            "test_views": views, "test_captures": runs, "means": means,
            "surface": {BASE: base["surface"][BASE], **{a: prior["surface"][a] for a in ALTS}, ARM: geometry}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    args.geometry, args.out = args.geometry.resolve(), args.out.resolve()
    tools = ROOT / "tools/mmtrain"
    atlas_path = tools / "operator_floor_decomposition_20261201.json"
    paths = [tools / f"base_cut_bc{n}_scores_20261203.json" for n in (12, 13)]
    geo, atlas, base, prior = map(read, (args.geometry, atlas_path, *paths))
    if (geo["status"] != "complete" or geo["script_sha256"] != digest(tools / "prepare_render_scored_seams.py")
            or geo["bc12_geometry_sha256"] != base["geometry_sha256"] or geo["bc13_geometry_sha256"] != prior["geometry_sha256"]
            or base["atlas_sha256"] != digest(atlas_path) or prior["atlas_sha256"] != digest(atlas_path)
            or digest(Path(atlas["bench"])) != EXPECTED_BENCH_SHA256
            or digest(Path(atlas["bench_source"])) != EXPECTED_BENCH_SOURCE_SHA256):
        raise ValueError("Archived evidence or renderer differs")
    controls = [{r["asset"]: r for r in doc["assets"] if r["status"] != "ineligible"} for doc in (base, prior, atlas)]
    cohort = geo["assets"]
    if len(cohort) != 11 or sum(len(r["candidates"]) for r in cohort) != 40:
        raise ValueError("Expected the frozen 11-model and 40-pair cohort")
    fields = {"geometry_sha256": digest(args.geometry), "atlas_sha256": digest(atlas_path),
              "bc12_scores_sha256": digest(paths[0]), "bc13_scores_sha256": digest(paths[1]),
              "bench_sha256": EXPECTED_BENCH_SHA256, "device": EXPECTED_DEVICE, "script_sha256": digest(Path(__file__))}
    receipt = args.out / "score_receipt.json"
    if args.resume:
        report = read(receipt)
        if (report["status"] != "running" or any(report[k] != v for k, v in fields.items())
                or [r["asset"] for r in report["assets"]] != [r["asset"] for r in cohort[:len(report["assets"])]]):
            raise ValueError("Partial run does not match the frozen sweep")
    else:
        args.out.mkdir(parents=True, exist_ok=False)
        report = {"status": "running", "assets": [], **fields}
        write_json(receipt, report)
    for row in cohort[len(report["assets"]):]:
        slug = row["asset"]
        candidate = args.out / slug
        if args.resume and candidate.is_dir():
            tail = args.out / "interrupted"
            tail.mkdir(exist_ok=True)
            candidate.rename(tail / f"{slug}-{len(list(tail.glob(slug + '-*')))}")
        report["assets"].append(score(row, *(doc[slug] for doc in controls), atlas, args.geometry.parent / slug, candidate))
        write_json(receipt, report)
        print(slug, "held-out complete", flush=True)
    results = report["assets"]
    effects = {control: {m: group_bootstrap([
        {"group": r["group"], "delta": r["means"][ARM][m] - r["means"][control][m]} for r in results
    ], "delta", seed=20261214) for m in METRICS} for control in (BASE, *ALTS, "global_meshoptimizer")}
    passed = all(effects[a]["psnr_db"]["ci95_percentile"][0] > 0.5 and effects[a]["ldr_flip"]["ci95_percentile"][1] < 0
                 for a in (BASE, *ALTS))
    report.update(status="complete", scored_assets=len(results), effects=effects,
                  decision="quality_gate_passed" if passed else "quality_gate_failed")
    write_json(receipt, report)


if __name__ == "__main__":
    main()
