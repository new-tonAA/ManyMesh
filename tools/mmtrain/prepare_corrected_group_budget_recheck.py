from pathlib import Path
import sys

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / "tools/mmtrain"))

import numpy as np

from audit_base_cut_quota_scores import read
from preflight_appearance_meshes import export_appearance_objs
from preflight_base_cut_seams import digest
from prepare_base_cut_controls import audit
from prepare_clusterlod_exact_faces import corrected_worker, run_corrected
from prepare_grouped_meshoptimizer import assemble
from run_operator_floor_decomposition_20261201 import write_json

ownership = root / "out/base-cut-bc2-ownership-20261202/ownership_receipt.json"
seams = root / "out/base-cut-bc1-seam-preflight-final-20261202/seam_preflight.json"
rows_path = root / "tools/mmtrain/base_cut_bc15_geometry_20261203.json"
assignments = {a["asset"]: a for a in read(ownership)["assets"]}
out = root / "out/base-cut-bc17-corrected-budget-preflight-20261203"
out.mkdir(exist_ok=False)
runner, module_sha = corrected_worker(out)
results = []
for row in read(rows_path)["assets"]:
    slug = row["asset"]
    folder = out / slug
    folder.mkdir()
    owner_file, seam_file = [p.parent / f"{slug}.npz" for p in (ownership, seams)]
    checked = assignments[slug]
    if (digest(owner_file), digest(seam_file)) != (checked["ownership_sha256"], checked["seams_sha256"]):
        raise ValueError("Input NPZ lineage mismatch")
    with np.load(owner_file, allow_pickle=False) as d:
        owners, quotas, nodes = (d[k] for k in ("owners", "quotas", "nodes"))
    with np.load(seam_file, allow_pickle=False) as d:
        points, faces = d["points"], d["faces"]
    slot = {int(n): i for i, n in enumerate(nodes)}
    arms = {"corrected_nodes": [(i,) for i in range(len(nodes))]}
    for cap in (2, 4, 8):
        arms[f"corrected_group_{cap}"] = [tuple(slot[i] for i in group)
                                         for group in row["arms"][f"group_{cap}"]["effective_groups"]]
    groups = sorted({g for layout in arms.values() for g in layout})
    parts = [np.concatenate([faces[owners == i] for i in g]) for g in groups]
    targets = [int(quotas[list(g)].sum()) for g in groups]
    results_for_groups, worker = run_corrected(points, parts, list(enumerate(targets)), folder, runner)
    index = {g: j for j, g in enumerate(groups)}
    topology = audit(points, faces)
    status = {}
    for arm, layout in arms.items():
        items = [index[g] for g in layout]
        misses = [j for j in items if len(results_for_groups[j]) != targets[j]]
        if misses:
            status[arm] = {"status": "quota_miss", "misses": [{"nodes": [int(nodes[i]) for i in groups[j]],
                           "actual_faces": len(results_for_groups[j]), "quota": targets[j]} for j in misses]}
            continue
        try:
            candidate = assemble(points, [parts[j] for j in items], [results_for_groups[j] for j in items], topology, row["faces"])
        except ValueError as e:
            status[arm] = {"status": "topology_exclusion", "reason": str(e)}
        else:
            status[arm] = {"status": "eligible", "obj_sha256": export_appearance_objs(folder, {arm: candidate})[f"{arm}.obj"]}
    results.append({"asset": slug, "group": row["group"], "faces": row["faces"], "arms": status, "worker": worker})
    print(slug, {k: v["status"] for k, v in status.items()}, flush=True)
write_json(out / "geometry_receipt.json", {"status": "complete", "corrected_module_sha256": module_sha,
           "input_sha256": digest(rows_path), "script_sha256": digest(Path(__file__)), "assets": results})
