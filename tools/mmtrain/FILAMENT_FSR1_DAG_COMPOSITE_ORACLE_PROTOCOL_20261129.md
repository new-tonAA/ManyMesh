# Filament FSR1 joint-swap oracle screen

Status: **frozen before candidate generation and scoring; development-only
upper-bound test.** This tests whether coordinated multi-node cut changes have
meaningful quality headroom after the final FSR1 operator, beyond the
single-split/single-merge candidate set already screened.

## Question and decision

At a fixed triangle count, does an oracle that can choose among legal
composites containing up to two splits and two merges improve final FSR1 image
quality over an oracle restricted to single split/merge swaps? Both oracles
see the full-source reference and are unattainable upper bounds. A positive
result would establish only that the larger candidate family contains useful
choices; it would not establish a deployable selection method.

Advance to a separately frozen development method study only if all gates pass:

1. Geometry preflight exports at least 12 legal composite candidates on at
   least 24 of the 32 views, with at least six qualifying views for each asset.
2. The composite-only oracle improves equal-asset mean PSNR over the
   single-swap-only oracle by at least `+0.25 dB`, has a positive mean on at
   least three of four assets, and its 20,000-resample asset-bootstrap 95%
   interval has a lower bound above zero (seed `20261129`).
3. No asset regresses by more than `0.10 dB`; mean LDR-FLIP does not regress by
   more than `0.0001`; mean SSIM does not regress by more than `0.001`.

If any gate fails, close this joint-swap candidate family under the tested
implementation. Do not train a selector or score the reserved confirmation
pool. If geometry eligibility fails, image quality is unavailable and the
candidate family fails feasibility; do not change the candidate generator or
thresholds on these assets.

## Frozen inputs and resource match

Reuse the four repository fixtures and eight full-orbit views per asset from
the [single-swap protocol](FILAMENT_FSR1_DAG_SWAP_ORACLE_PROTOCOL_20261129.md):
Monkey, Cloth, Shapes, and Material Sphere. Their source paths, SHA-256 values,
and face counts are pinned in that protocol. Keep target ratio `0.60`, output
size `640x360`, Vulkan, 4x MSAA, shadows off, the same camera generator, and
the same untextured material, exposure, clear color, and renderer settings.

For each of the 32 asset/view pairs, generate up to 16 single swaps and up to
16 composites using `lod_oracle.py` and `mmgeo`. A composite replaces the
baseline with two legal split changes and one or two legal ancestor-merge
changes, or the converse, for a net-zero triangle change. It must pass
`assembleLodSelection` validation and have exactly the baseline face count.
The source implementation is pinned by the worktree commit, `main.cpp` hash,
and executable hash recorded in the receipt. Do not use a binary from the
older `/root/ManyMesh` checkout. Build/run from `/root/ManyMesh-current` and
`/root/ManyMesh-current-build`.

Frozen source identity is commit
`825fd6c1dfdf90ae937d0dfafe3e9f308d762d3d`; `tools/mmgeo/src/main.cpp` SHA-256
is `1ca3c71a1f514129778858782b80ddfa24ee65441a59d80d3b4c6b1e44486820`;
the current-source `mmgeo` binary SHA-256 is
`f524503d70f80e0c81e7b327872be51c4b6a18f8bb629ec1b800f061269d2840`.
The current-source `mm_bench` binary SHA-256 is
`23e48b3fb27e2f771ceeae7b9e22dc4ebaeea729afef86f406bac847920ec1a4`, and
`samples/mm_bench.cpp` SHA-256 is
`6089a1857b26e58fa331c73fc90166675e6da3fcb70a4964d60b8e572f980362`.

## Rendering and scoring

- Reference each cut against the original source OBJ at output resolution with
  4x MSAA and no FSR. Render the baseline and all candidates with Filament's
  fixed half-resolution 4x-MSAA plus FSR1 EASU/RCAS path.
- Require the same camera-file hash within each candidate set and an FSR
  activation control whose output differs from full-resolution MSAA.
- Score sRGB PSNR, Gaussian SSIM, LDR-FLIP at 67 pixels/degree, and silhouette
  XOR. The single-swap oracle chooses the lowest full-frame RGB MSE from the
  baseline plus the single-swap candidates. The composite oracle chooses the
  lowest MSE from the baseline plus composites. Compare both selected images
  against the same source reference and aggregate views within each asset
  before computing the four-asset means and bootstrap interval.
- Also report the union oracle over baseline, singles, and composites, but do
  not use this nested-set score for the primary gate. Record candidate counts,
  geometry-generation time, renderer wall time, and full per-view/per-candidate
  metrics. Do not interpret llvmpipe time as GPU performance.

This is a reused-fixture upper-bound screen rendered by Vulkan llvmpipe CPU
software. It does not compare against QEM or meshoptimizer, establish
asset-generalization, validate a practical selector, or support a mobile,
hardware-GPU, temporal, or human-preference claim. The 30-model confirmation
pool remains untouched.

## Prior-art boundary

View-dependent mesh refinement, image-driven simplification, and budgeted LOD
selection have long prior art. Hoppe's SIGGRAPH 1997 progressive-mesh method
already selects view-dependent refinements under screen-space criteria and
supports smooth transitions ([paper record](https://doi.org/10.1145/258734.258843)).
The current test makes no novelty claim for image-based or view-dependent
selection. It asks only whether a larger set of coordinated, already-legal
ManyMesh cut edits contains enough FSR1-specific upper-bound quality headroom
to justify a practical method study. The result remains a feasibility bound,
not a contribution claim.

## Reproduction

The protocol is frozen before `mmgeo` candidate generation. Keep geometry and
images on the WSL Linux filesystem and copy only compact JSON receipts back to
the repository. Use `/root/manymesh-metrics/bin/python` for the pinned metric
environment. The run directory is
`/root/ManyMesh-current-build/fsr1-dag-composite-oracle-20261129/`.

```sh
/root/manymesh-metrics/bin/python \
  /mnt/e/ManyMesh/tools/mmtrain/lod_oracle.py capture \
  --mmgeo /root/ManyMesh-current-build/tools/mmgeo/mmgeo \
  --out /root/ManyMesh-current-build/fsr1-dag-composite-oracle-20261129 \
  --mesh /root/ManyMesh-current/assets/models/monkey/monkey.obj \
        /root/ManyMesh-current/assets/models/cloth/cloth.obj \
        /root/ManyMesh-current/assets/models/shapes/shapes.obj \
        /root/ManyMesh-current/assets/models/material_sphere/material_sphere.obj \
  --ratio 0.60 --height 360 --views 8 --swaps 16 --composites 16
```

Run the geometry-eligibility preflight and verify its gate before invoking the
frozen renderer/scorer:

```sh
/root/manymesh-metrics/bin/python \
  /mnt/e/ManyMesh/tools/mmtrain/run_fsr1_dag_composite_oracle.py preflight \
  --capture /root/ManyMesh-current-build/fsr1-dag-composite-oracle-20261129 \
  --source-root /root/ManyMesh-current \
  --mmgeo /root/ManyMesh-current-build/tools/mmgeo/mmgeo \
  --out /mnt/e/ManyMesh/tools/mmtrain/filament_fsr1_dag_composite_oracle_PREFLIGHT_20261129.json
/root/manymesh-metrics/bin/python \
  /mnt/e/ManyMesh/tools/mmtrain/run_fsr1_dag_composite_oracle.py render \
  --capture /root/ManyMesh-current-build/fsr1-dag-composite-oracle-20261129 \
  --preflight /mnt/e/ManyMesh/tools/mmtrain/filament_fsr1_dag_composite_oracle_PREFLIGHT_20261129.json \
  --source-root /root/ManyMesh-current \
  --mm-bench /root/ManyMesh-current-build/samples/mm_bench
/root/manymesh-metrics/bin/python \
  /mnt/e/ManyMesh/tools/mmtrain/run_fsr1_dag_composite_oracle.py score \
  --capture /root/ManyMesh-current-build/fsr1-dag-composite-oracle-20261129 \
  --preflight /mnt/e/ManyMesh/tools/mmtrain/filament_fsr1_dag_composite_oracle_PREFLIGHT_20261129.json \
  --out /mnt/e/ManyMesh/tools/mmtrain/filament_fsr1_dag_composite_oracle_20261129.json
```

The preflight receipt binds every legal candidate OBJ and checks exact face
counts before rendering. The score receipt records the protocol, source, binary,
camera, candidate OBJ, rendered PNG, and runner hashes, raw per-view metrics,
the candidate counts, and the frozen decision.
