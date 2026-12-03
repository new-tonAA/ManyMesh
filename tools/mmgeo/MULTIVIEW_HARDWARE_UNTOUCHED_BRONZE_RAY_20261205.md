# Untouched bronze-ray multi-view hardware screen — 2026-12-05

## Decision question

Does the current ManyMesh DAG cut retain quality against a same-face
meshoptimizer cut on an asset that was frozen in the PolyHaven confirmation
pool but had not been image-scored? This is the first screen after the Pirate,
Monkey, and GlassBrokenWindow development checks. It is evidence about the
current hierarchy implementation, not a claim that the worst-view selector is
validated in general.

## Frozen inputs and protocol

- Asset: PolyHaven `bronze_ray_statue`, catalog category Decor & Art / Animal
  Figures, 1,844 source triangles. The source OBJ and pool selection are
  retained under `out/polyhaven-fresh-asset-pool-20261125/`.
- Source: the exact ManyMesh import-order mesh, exported to PLY before any
  reduction. The source, meshoptimizer, and ManyMesh PLYs all use the same
  area-weighted vertex-normal reconstruction; the earlier zero-normal receipt
  is superseded because it was not a fair lit comparison.
- Candidate budget: 922 triangles for both the current DAG cut and
  meshoptimizer (50.00% of the source). The DAG has 50 nodes and 7 levels.
- Views: the three fixed eyes in
  `bench_multiview_quality_floor_gpu.py`; 256×256 grayscale, MSAA 4×,
  3 batches of 16 timestamped frames.
- Hardware: Intel Iris Xe Graphics, D3D12, driver `31.0.101.4502`.
- Gate: compare mean and worst-view PSNR, SSIM, LDR-FLIP, and silhouette XOR;
  require non-inferior quality and at least 5% lower p50 GPU time. This is an
  offscreen GPU pass, not complete frame time or phone evidence.

## Result

| Mesh | Faces | Mean PSNR | Worst PSNR | Mean SSIM | Worst FLIP | Worst silhouette XOR | GPU p50 (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Source reference | 1,844 | ∞ | ∞ | 1.000000 | 0.000000 | 0.000000 | 0.111042 |
| meshoptimizer | 922 | **45.8849 dB** | **44.2521 dB** | **0.999258** | **0.001585** | **0.0183%** | 0.108021 |
| ManyMesh DAG cut | 922 | 38.5543 dB | 36.7886 dB | 0.997018 | 0.003170 | 0.0565% | **0.109818** |

ManyMesh is 1.66% slower in this offscreen p50, and loses 7.3305 dB mean
PSNR, 0.002240 mean SSIM, and 0.001585 mean LDR-FLIP against the matched-face
meshoptimizer control. It still fails the quality floor and has no Pareto
improvement. These corrected numbers supersede the earlier zero-normal result.

The two legal one-step parent replacements contain 906 faces rather than the
922-face matched budget, so they are not equal-face quality results. They are
kept as a separate eligibility audit. Under the same declared quality/cost
gate, neither passes (`0/2`); see the generated analysis receipt.

## Reproduction

```powershell
wsl -d ManyMesh-Ubuntu-D -u root --exec /bin/bash -lc `
  '/root/ManyMesh-build/tools/mmgeo/mmgeo \
   /mnt/e/ManyMesh/out/polyhaven-fresh-asset-pool-20261125/assets/bronze_ray_statue/geometry.obj \
   --out /mnt/e/ManyMesh/out/selector-bronze-ray-20261205 --mode dag \
   --levels 10 --ratio 0.55 --target-ratio-cut 0.55 --dump-format ply \
   --write-dag 1 --write-json 1 --tier balanced'
```

```powershell
wsl -d ManyMesh-Ubuntu-D -u root --exec /bin/bash -lc `
  'python3 /mnt/e/ManyMesh/tools/mmgeo/probe_legal_parent_coarsening.py \
   --graph /mnt/e/ManyMesh/out/selector-bronze-ray-20261205/lod_graph.json \
   --mmb /mnt/e/ManyMesh/out/selector-bronze-ray-20261205/lod_graph.mmb \
   --source-obj /mnt/e/ManyMesh/out/polyhaven-fresh-asset-pool-20261125/assets/bronze_ray_statue/geometry.obj \
   --source-ply-output /mnt/e/ManyMesh/out/selector-bronze-ray-20261205/source_imported.ply \
   --out /mnt/e/ManyMesh/out/legal-parent-coarsening-bronze-ray-20261205'
```

```powershell
python tools/mmgeo/export_meshopt_ply_from_ply.py `
  out/selector-bronze-ray-20261205/source_imported.ply `
  out/selector-bronze-ray-20261205/meshopt.ply --target-faces 922
python tools/mmgeo/recompute_ply_normals.py `
  out/selector-bronze-ray-20261205/source_imported.ply `
  out/selector-bronze-ray-20261205/source_fair.ply
python tools/mmgeo/recompute_ply_normals.py `
  out/selector-bronze-ray-20261205/meshopt.ply `
  out/selector-bronze-ray-20261205/meshopt_fair.ply
python tools/mmgeo/recompute_ply_normals.py `
  out/selector-bronze-ray-20261205/selected.ply `
  out/selector-bronze-ray-20261205/selected_fair.ply
python tools/mmgeo/bench_multiview_quality_floor_gpu.py `
  --candidate source=out/selector-bronze-ray-20261205/source_fair.ply `
  --candidate meshopt=out/selector-bronze-ray-20261205/meshopt_fair.ply `
  --candidate manymesh=out/selector-bronze-ray-20261205/selected_fair.ply `
  --output out/selector-bronze-ray-20261205/multiview_normalized_audit.json
```

## Hashes and decision

| Artifact | SHA-256 |
|---|---|
| Source OBJ | `7cc46b4acb7b695fbe1e2b2c24d3ce653e83a2a1c6fe0a3fff6dd3f2741f12ec` |
| Imported source PLY | `dce28a4f734c93dbabb31e363b43ff4a9e5d94c1b409c53518e5c0505274076d` |
| Normalized source PLY | `27d066a485d1466a998274dc96ad4ad712018ab6e53d88daf48aeaa8e9931540` |
| DAG JSON | `f0b2bd686d20bf64f5ca70cc0d6844cc220678bcbd4c44758c1e1a1c8c58e5c5` |
| DAG MMB | `e1e5220e2c9509e0d1859336137342c5a0c6bb402a355d9786357aa2e1009454` |
| Meshoptimizer PLY with matched normals | `d403342e7cbcbd273e2c4f35bea087f276382b707d5bad602a916e80706a7af5` |
| ManyMesh PLY with matched normals | `0369e13ae8136b0fff6489c86acb346bce0613ea82e24940662fe43f0888720e` |
| Hardware receipt with normal parity | `93247ab5d1b7c6cc218e91c1a6f9e6d2e8cf8ef4e238354d3f4a650ce2730126` |
| Parent manifest | `ebfc5ea0c7f93add57407043562fc89702e581a8ee53d748716ea1ce853e4035` |
| Parent analysis | `ee1afa4af54fcd10b6d3723c06c014ca6f2e2404117fda9ed6d0b4c034c08e85` |

**Decision:** close the tested current DAG/ratio and one-step local-parent
mechanisms on this new asset. The result strengthens the negative baseline
evidence, but it does not close a newly constructed hierarchy or supply a
held-out study of the future worst-view selector. No mobile or complete-frame
performance claim is made.
