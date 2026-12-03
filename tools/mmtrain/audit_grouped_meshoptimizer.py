#!/usr/bin/env python3
"""Recompute the frozen BC-15 comparisons from raw images and group membership."""

import argparse
from pathlib import Path
from statistics import mean

import numpy as np

from audit_base_cut_quota_scores import check_log, psnr, read
from audit_base_cut_scores import ROOT, digest, load
from audit_render_scored_seams import flip
from preflight_base_cut_seams import edge_incidence
from prepare_grouped_meshoptimizer import ARMS, BASE, CAPACITIES, GLOBAL
from run_operator_floor_decomposition_20261201 import group_bootstrap, write_json
from score_grouped_meshoptimizer import SEED

METRICS = ("psnr_db", "ldr_flip")


def audit_membership(row, assignment, ownership, seams):
    slug = row["asset"]
    owner_path, seam_path = ownership / f"{slug}.npz", seams / f"{slug}.npz"
    if digest(owner_path) != assignment["ownership_sha256"] or digest(seam_path) != assignment["seams_sha256"]:
        raise ValueError("Source group ownership archive changed")
    with np.load(owner_path, allow_pickle=False) as data:
        owners, quotas, nodes = (data[k] for k in ("owners", "quotas", "nodes"))
    with np.load(seam_path, allow_pickle=False) as data:
        faces = data["faces"]
    source_counts = np.bincount(owners, minlength=len(nodes))
    if len(faces) != row["source_faces"] or int(quotas.sum()) != row["faces"]:
        raise ValueError("Source or quota count changed")
    shared = [(int(owners[uses[0][0]]), int(owners[uses[1][0]])) for uses in edge_incidence(faces).values()
              if len(uses) == 2 and owners[uses[0][0]] != owners[uses[1][0]]]
    if row["original_seam_edges"] != len(shared) or row["original_nodes"] != len(nodes):
        raise ValueError("Original node or seam counts disagree")
    previous = [(i,) for i in range(len(nodes))]
    for capacity, name in zip(CAPACITIES, ARMS, strict=True):
        arm = row["arms"][name]
        planned = [tuple(r["node_slots"]) for r in arm["groups"]]
        assigned = {i for g in planned for i in g}
        planned.extend((i,) for i in range(len(nodes)) if i not in assigned)
        if sorted(i for g in planned for i in g) != list(range(len(nodes))) or any(len(g) > capacity for g in planned):
            raise ValueError("Group plan overlaps source nodes or exceeds its cap")
        labels = {i: j for j, g in enumerate(planned) for i in g}
        if any(len({labels[i] for i in g}) != 1 for g in previous):
            raise ValueError("Group plan stopped being nested")
        previous = planned
        installed = []
        for record in arm["groups"]:
            g = record["node_slots"]
            if record["source_faces"] != int(source_counts[g].sum()) or record["quota"] != int(quotas[g].sum()):
                raise ValueError("Group does not pool its original node quotas")
            if record["introduced"]:
                installed.append(g)
        grouped = {i for g in installed for i in g}
        effective = [list(g) for g in installed] + [[i] for i in range(len(nodes)) if i not in grouped]
        if sorted([int(nodes[i]) for i in g] for g in effective) != sorted(arm["effective_groups"]):
            raise ValueError("Effective group label disagrees with fallback records")
        labels = {i: j for j, g in enumerate(effective) for i in g}
        if (sum(labels[a] == labels[b] for a, b in shared) != arm["internalized_edges"]
                or int(source_counts[list(grouped)].sum()) != arm["grouped_source_faces"]):
            raise ValueError("Effective seam or source coverage does not reproduce")


def audit_model(row, geometry, prior, atlas):
    refs = {r["distance"]: r for r in atlas["runs"] if r["arm"] == "reference_full"}
    baseline = {r["distance"]: r for r in prior["capture_runs"]}
    global_stock = {r["distance"]: r for r in atlas["runs"] if r["arm"] == "meshoptimizer_msaa4"}
    captures = {(r["distance"], r["arm"]): r for r in row["runs"]}
    recorded = {(r["distance"], r["view"]): r["scores"] for r in row["views"]}
    names = [a for a in ARMS if geometry["arms"][a]["status"] == "eligible"]
    coverage = {a: geometry["arms"][a]["grouped_source_faces"] for a in names}
    if coverage != row["successful_coverage"] or len(recorded) != 24 or len(captures) != 2 * len(names):
        raise ValueError("Scored group coverage or camera count disagrees with geometry preflight")
    values = {arm: {m: [] for m in METRICS} for arm in (BASE, GLOBAL, *names)}
    errors = dict.fromkeys(METRICS, 0.0)
    for d, ref in refs.items():
        runs = {BASE: baseline[d], GLOBAL: global_stock[d], **{a: captures[d, a] for a in names}}
        for name, run in runs.items():
            check_log(run, ref)
            if name in ARMS:
                obj = ROOT / run["command"][-1].removeprefix("/mnt/e/ManyMesh/")
                if digest(obj) != geometry["arms"][name]["obj_sha256"]:
                    raise ValueError("Recorded render did not use the frozen group OBJ")
        for i, ref_frame in enumerate(ref["images"]):
            pixels = load(ref_frame)
            for name, run in runs.items():
                frame = run["images"][i]
                for m, score in zip(METRICS, (psnr(pixels, frame), flip(ref_frame, frame)), strict=True):
                    errors[m] = max(errors[m], abs(score - recorded[d, i][name][m]))
                    values[name][m].append(score)
    means = {name: {m: mean(v) for m, v in samples.items()} for name, samples in values.items()}
    return {"asset": row["asset"], "group": row["group"], "means": means, "errors": errors,
            "candidate_frames": 24 * len(names), "archived_control_frames": 48}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("geometry", "scores", "ownership", "seams", "out"):
        parser.add_argument(f"--{name}", required=True, type=Path)
    args = parser.parse_args()
    tools = ROOT / "tools/mmtrain"
    paths = {"atlas": tools / "operator_floor_decomposition_20261201.json",
             "bc7_score": tools / "base_cut_bc7_scores_20261203.json", "geometry": args.geometry,
             "protocol": tools / "BASE_CUT_BC15_PROTOCOL_20261203.md"}
    score, geo, ownership = (read(p) for p in (args.scores, args.geometry, args.ownership))
    if (score["status"] != "complete" or ownership["seam_receipt_sha256"] != digest(args.seams)
            or any(score[f"{k}_sha256"] != digest(p) for k, p in paths.items())):
        raise ValueError("Experiment receipt lineage did not reproduce")
    geometry, prior, atlas, assignments = ({r["asset"]: r for r in d["assets"]} for d in (
        geo, read(paths["bc7_score"]), read(paths["atlas"]), ownership))
    rows = score["assets"]
    if len(rows) != 12 or {r["asset"] for r in rows} != geometry.keys():
        raise ValueError("Scored cohort changed")
    audited = []
    for row in rows:
        slug = row["asset"]
        audit_membership(geometry[slug], assignments[slug], args.ownership.parent, args.seams.parent)
        audited.append(audit_model(row, geometry[slug], prior[slug], atlas[slug]))
        print(slug, audited[-1]["candidate_frames"], flush=True)
    errors = {m: max(r["errors"][m] for r in audited) for m in METRICS}
    if max(errors.values()) > 1e-9:
        raise ValueError(f"Raw metrics disagree with score receipt: {errors}")
    effects = {}
    for arm in ARMS:
        paired = [r for r in audited if arm in r["means"]]
        if not paired:
            continue
        effects[arm] = {}
        for control in (BASE, GLOBAL):
            effects[arm][control] = {}
            for m in METRICS:
                actual = group_bootstrap([{"group": r["group"], "delta": r["means"][arm][m] - r["means"][control][m]}
                                          for r in paired], "delta", seed=SEED)
                expected = score["summary"][arm]["effects"][control][m]
                if (actual["group_count"] != expected["group_count"] or abs(actual["mean"] - expected["mean"]) > 1e-9
                        or not np.allclose(actual["ci95_percentile"], expected["ci95_percentile"], atol=1e-9, rtol=0)):
                    raise ValueError(f"Raw paired interval differs for {arm}/{control}/{m}")
                effects[arm][control][m] = actual
    primary = ARMS[-1]
    coverage = sum(row["successful_coverage"].get(primary, 0) * 2 >= row["source_faces"] for row in rows)
    decision = "insufficient_coverage"
    if coverage >= 10:
        results = effects[primary][BASE]
        passed = results["psnr_db"]["ci95_percentile"][0] > 0.5 and results["ldr_flip"]["ci95_percentile"][1] < 0
        decision = "domain_effect_gate_passed" if passed else "domain_effect_gate_failed"
    if coverage != score["summary"][primary]["coverage_models"] or decision != score["decision"]:
        raise ValueError("Audited outcome disagrees with the frozen gate")
    write_json(args.out, {"status": "pass", "decision": decision, "score_sha256": digest(args.scores),
                         "script_sha256": digest(Path(__file__)), "errors": errors, "effects": effects,
                         "candidate_frames": sum(r["candidate_frames"] for r in audited),
                         "control_frames": sum(r["archived_control_frames"] for r in audited), "assets": audited})


if __name__ == "__main__":
    main()
