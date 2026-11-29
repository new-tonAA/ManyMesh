# Filament FSR1 legal-cut oracle screen

Status: **frozen before candidate scoring; development-only upper-bound test.**
This asks whether selecting among a small set of equal-face, legal ManyMesh DAG
swaps using the final FSR1 image has enough quality headroom over the existing
geometry-ranked cut to justify another deployable selector study. It is not a
candidate method or a novelty claim.

## Hypothesis and decision

For each frozen camera, rank the same legal one-split/one-merge DAG alternatives
by their rendered image after Filament FSR1 EASU+RCAS. Compare the FSR1 oracle
choice against the existing projected-geometric-score choice at exactly the
same triangle count. The oracle sees the reference image and is intentionally
an unattainable upper bound. If even this bound cannot produce a consistent
whole-image quality gain, stop work on FSR-conditioned cut ranking for this
candidate set.

Advance only to a larger **development** study if all of these hold:

1. Mean per-asset PSNR gain of the FSR1 oracle over the geometric choice is at
   least `+0.25 dB`, with positive mean gain on at least three of four assets.
   The 95% percentile bootstrap interval over four asset means, using seed
   `20261129` and 20,000 resamples, must also have a lower bound above zero.
2. No asset's mean PSNR regresses by more than `0.10 dB`.
3. Mean LDR-FLIP does not regress by more than `0.0001`, and mean SSIM does not
   regress by more than `0.001`.

Otherwise, close this FSR1 local-swap-ranking screen. A pass only establishes
an upper-bound opportunity on reused development assets. A future selector
must still beat exact-face QEM and meshoptimizer, survive held-out assets and
views, and include its runtime cost.

## Frozen assets, cameras, and geometry budget

Use four repository fixtures, all development data:

| Asset | OBJ path | SHA-256 | Source faces |
| --- | --- | --- | ---: |
| Monkey | `assets/models/monkey/monkey.obj` | `7b754119aa286ff618b9ac30038c8aa9a093e2820242913728c8b20d8000ca88` | 15,744 |
| Cloth | `assets/models/cloth/cloth.obj` | `3dbcb96aaf5142ee16922c6138e23fa8dd8471e847c58978fd09df596168c24f` | 41,643 |
| Shapes | `assets/models/shapes/shapes.obj` | `92fe720cb17e3419b381bac9f364697cd0502c101138b308d493dd9a01e2780f` | 36,864 |
| Material sphere | `assets/models/material_sphere/material_sphere.obj` | `5b60f57bfaca60da55c06a195a1b5ed01d9208c80feb2e26c45a5adda440b852` | 9,428 |

For each asset, use eight azimuths from the existing `lod_oracle.py` full-orbit
camera generator, including its fixed elevation and varying distance schedule.
At each camera, build one DAG at target ratio `0.60`, export at most 16
`--oracle-swaps` alternatives, and retain the baseline as a legal no-op. The
camera-specific candidate pool is identical for both ranking arms. Reject any
capture whose serialized candidate face count differs from the baseline.

## Rendering and scoring

- Reference: original source OBJ at 640x360, Vulkan, 4x MSAA, shadows off.
- Baseline and all legal swap candidates: same camera at 640x360 output with
  Filament's fixed half-resolution 4x-MSAA plus FSR1 EASU+RCAS path.
- On the first camera of each asset, render the baseline once more at full
  resolution with 4x MSAA and no FSR. Require its PNG hash to differ from the
  FSR baseline hash as an operator-activation check.
- Use the same untextured `mm_bench` material, exposure, and clear color for all
  renders. Record the exact binary, input, camera, command, and PNG hashes.
- Score each FSR candidate against the same-view full-source reference with
  sRGB PSNR, Gaussian SSIM, LDR-FLIP at 67 pixels/degree, and silhouette XOR at
  an 8/255 RGB foreground threshold. Report each view and asset. Average views
  within each asset before aggregating; four assets are too few for a
  confirmatory generalization claim.
- The oracle minimizes full-frame RGB MSE over the baseline plus the 16 sampled
  swaps. The comparator is the candidate with the largest existing
  `geometric_score`, with ties resolved by CSV order. Do not tune the candidate
  set, camera schedule, assets, metric thresholds, or gate after scoring.

This is an image-quality experiment under Vulkan llvmpipe CPU software
rendering. Do not report GPU time, hardware-GPU evidence, mobile performance,
human preference, or a comparison with QEM/meshoptimizer from this screen.
Keep the reserved 30-model confirmation pool untouched.

## Prior-art boundary

Image-driven simplification and budgeted hierarchical LOD selection are
established. The repository already has a sampled equal-triangle swap oracle
for raw images and a Tiny-network reconstruction experiment. This screen only
changes the final image operator to Filament FSR1 and tests whether the
rank-ordering opportunity survives there. Even a positive result is a
feasibility bound, not evidence that a realizable selector or a novel method
exists.

## Reproduction commands

Run in `ManyMesh-Ubuntu-D`; keep raw images and geometry on the WSL Linux
filesystem and write the compact score receipt back to the repository:

```sh
python3 /mnt/e/ManyMesh/tools/mmtrain/lod_oracle.py capture \
  --mmgeo /root/ManyMesh-build/tools/mmgeo/mmgeo \
  --out /root/ManyMesh-build/fsr1-dag-swap-oracle-20261129 \
  --mesh /root/ManyMesh/assets/models/monkey/monkey.obj \
        /root/ManyMesh/assets/models/cloth/cloth.obj \
        /root/ManyMesh/assets/models/shapes/shapes.obj \
        /root/ManyMesh/assets/models/material_sphere/material_sphere.obj \
  --ratio 0.60 --height 360 --views 8 --swaps 16
/root/manymesh-metrics/bin/python \
  /mnt/e/ManyMesh/tools/mmtrain/run_fsr1_dag_swap_oracle.py render \
  --capture /root/ManyMesh-build/fsr1-dag-swap-oracle-20261129 \
  --bench /root/ManyMesh-build/samples/mm_bench
/root/manymesh-metrics/bin/python \
  /mnt/e/ManyMesh/tools/mmtrain/run_fsr1_dag_swap_oracle.py score \
  --capture /root/ManyMesh-build/fsr1-dag-swap-oracle-20261129 \
  --out /mnt/e/ManyMesh/tools/mmtrain/filament_fsr1_dag_swap_oracle_20261129.json
```
