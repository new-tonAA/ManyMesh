# SIGGRAPH 2027 submission gate (2026-12-04)

## Executive decision

ManyMesh does **not** currently have a SIGGRAPH Technical Papers method.
The only active research line is a quality-constrained, cost-aware cut over a
legal meshoptimizer v1.3 hierarchy. It has not produced a repeatable
quality-preserving complete-cost win on untouched assets. Do not describe the
codec or sidecar experiments as the paper contribution.

The honest deliverables today are:

1. a reproducible benchmark and negative-result analysis of cluster LOD,
   anti-aliasing, codec, and cost-model controls; or
2. a new hierarchy objective that passes the gate below before any production
   integration or mobile claim.

## Gate matrix

| Requirement | Current evidence | Status |
| --- | --- | --- |
| Strong same-budget geometry control | QEM and meshoptimizer controls beat the current ManyMesh cuts on the development cohort | **Fails for current cuts** |
| Legal spatial mixed cuts | Boundary-preserve graph has topology-valid frontiers | **Passes topology only** |
| Quality floor at matched budget | 15/24 boundary frontiers pass the image floor | **Incomplete** |
| Cost floor at matched quality | 0/24 frontiers pass the 5% GPU-pass cost floor; 0/24 pass both | **Fails** |
| Cross-asset transfer | Bronze, armchair, cabinet and GlassBrokenWindow development screens exist | **No held-out win** |
| Attribute-complete codec baseline | Draco position/normal/UV baseline is smaller and faster than the Python sidecar on lit-valid assets | **Sidecar closed** |
| New quality-cost grouping construction | Shared-edge release per projected tile produced 0/2 full gates; armchair matched the prior geometry and bronze regressed | **Closed** |
| Spatial-scan cluster construction | Spatially sorted scan leaves lost 6.4224 dB PSNR and were 5.38% slower at 1,337 faces | **Closed/0 of 1** |
| Contour-risk scan cluster construction | Fixed 32-direction normal-flip traversal lost 6.5410 dB PSNR and was 2.66% slower at 1,339 faces | **Closed/0 of 1** |
| Topology-only quality gate | Armchair/cabinet improved slightly, but bronze lost 8.14 dB at matched faces; no complete-frame timing | **Closed/1 of 3** |
| Fair-normal global simplification chain | Cabinet/armchair were quality-competitive only at shallow legal cuts; bronze had no eligible reduction and GPU deltas were below 1% | **Closed/0 of 3 cost** |
| Global-context DAG at every level | Strict and topology-only 1,337-face armchair cuts remained 6.32 and 6.16 dB below meshoptimizer and 2.88%/2.81% slower | **Closed/0 of 2** |
| Multi-level global-root fallback chain | Only one legal parent; byte-identical 1,337-face armchair cut and +0.10% GPU p50 | **Closed/0 of 1** |
| Chart-domain proximity merge | Best 35.8354 dB at 1,337 faces versus 39.1457 dB meshoptimizer; 0.131589 ms versus 0.125990 ms GPU p50 | **Closed/0 of 3** |
| Unsplit chart + quality-first objective | 37.5014 dB at 1,337 faces versus 39.1457 dB meshoptimizer; 4.53% slower and worse FLIP/silhouette | **Closed/0 of 1** |
| Chain corner-simplifier wiring | Armchair +2.058 dB at 1,471 faces but bronze −2.079 dB at 922 faces; no 5% cost win | **Closed/0 of 2 transfer** |
| Compact 12-byte vertex layout | 50% vertex-byte reduction, but +3.91% GPU p50 on armchair and −0.09% on bronze | **Closed/0 of 2 cost** |
| Scale/sensitivity mixed LOD | Calibration-derived policy: −5.36%/−8.18% p50 in two dense repeats, −0.0083 dB PSNR, +0.000050 FLIP | **Development pass; held-out confirmation and complete cost pending** |
| Scale/sensitivity transfer | Display-wall default rule failed the quality floor; absolute FLIP floor recovered quality but measured −4.7552%/−5.4837% p50 in two long repeats | **Incomplete; no transfer or SIGGRAPH pass** |
| Area-aware sensitivity cap | Display-wall: −7.41%/−6.86% p50 with −0.010944 dB PSNR and +0.00006450 FLIP; layered-aisles failed quality | **Development signal; no generalization pass** |
| Area-cap cross-scene transfer | Mixed-scale-derived policy on display-wall: −6.30% short-run p50, −0.066155 dB PSNR, +0.00035373 FLIP | **Closed/quality transfer failure** |
| Unknown-source safety fallback | Image margin restored, but long p50 deltas were −7.69%/−3.21%; face-count exception only −1.04% | **Incomplete/cost unstable** |
| Geometry-only area-loss proxy | Image floor transferred to two scenes; GPU p50 −4.84%/−7.00% and +0.23%/−1.23% | **Quality baseline; no cost pass** |
| Isolated GPU-saving feature | Positive per-eye cluster2 saving preserved image quality but layered long p50 was −3.42%/−4.46% | **Closed/scene-cost mismatch** |
| Scene-level asset marginals | 6/7 single-asset cuts slower; Cesium-exclusion control −3.22%/−4.52% with quality margins | **Closed/non-additive cost** |
| Scene-level joint subset frontier | 128 subsets; best quality-passing cut was -1.49%/-6.18% in two long repeats | **Closed/unstable cost** |
| Boundary-aware rejected-group retry | Three-axis split enumeration produced identical selected geometry and draw counts on both frozen assets | **Closed/no-op** |
| Boundary-pressure grouping | Bronze was only 2.57--3.23% faster across two captures but lost 0.698 dB PSNR; armchair was 0.08--0.48% slower with identical quality | **Closed/0 of 2** |
| Per-triangle tile-footprint grouping | Armchair was identical and 0.10% slower; bronze was 2.37% slower with a 0.073 dB PSNR loss | **Closed/0 of 2** |
| Submit-and-wait diagnostic | ManyMesh was 6.19--7.15% faster on two development assets, but lost 5.38--6.55 dB PSNR and every image-quality floor | **Closed/0 of 2** |
| Native Filament frame preflight | `mm_bench --headless` reports CPU/GPU frame times, but WSL exposes Mesa llvmpipe; no hardware result | **Plumbing only** |
| Complete-frame hardware timing | Iris Xe/phone windowed frame and presentation cost remain unmeasured | **Unverified** |
| Real mobile timing and power | No adb, SDK, emulator, or physical device on this workstation | **Not measured** |
| Perceptual claim | PSNR/SSIM/LDR-FLIP/silhouette only; no observer study | **Not measured** |
| Public format/API change | None made | **Correctly deferred** |

The active selector is rejected if a new construction does not reduce complete
GPU frame time or vertex/triangle bandwidth while remaining within the frozen
LDR-FLIP, silhouette, SSIM, topology, and boundary margins. A software
renderer, equal static face count, or CPU-only byte result cannot satisfy that
gate.

## Closed branches

- Per-pixel neural reconstruction: lost to MSAA/SMAA controls in the existing
  benchmark and is not the active method.
- Scalar/ratio/tier cuts, contour weighting, parent replacement, cluster-size
  sweeps, spatial-scan construction, contour-risk scan construction,
  topology-only gating, grouping-only, boundary-aware retry, boundary-pressure grouping,
  triangle tile-footprint grouping, fair-normal global-chain construction and
  boundary-preserve construction:
  no full
  quality-cost pass on the tested development assets.
- Position-only and attribute-packed research sidecars: useful byte accounting,
  but the attribute-complete Draco baseline is smaller/faster; no `.mmb` change
  is justified. See the [Draco baseline](tools/mmtrain/ATTRIBUTE_DRACO_BASELINE_20261204.md).

## Required next experiment

Only one of these can reopen the paper method:

1. Build a genuinely new, crack-free hierarchy objective that uses measured
   per-node quality and complete cost, then freeze it before scoring untouched
   assets; or
2. On a real phone, compare the frozen geometry cut against meshoptimizer,
   MSAA/SMAA, and dynamic resolution at equal complete frame time, with a
   held-out asset set and LDR-FLIP/LPIPS or FLIP plus silhouette diagnostics.

If neither produces a repeatable Pareto improvement, stop calling the work a
SIGGRAPH method and package the benchmark/negative-result study for a venue
that accepts analysis and systems measurements. CUDA is not required for this
gate; the current missing evidence is hierarchy construction and device/full-
frame measurement, not neural training.

## Local verification boundary

The configured WSL2 distro builds and runs the native CPU suite: 100/101
ManyMesh tests pass by default, with one intentional HTTP Range skip, and the
utils suite is 336/336. `compute_test` remains 6/7 by default because its
Vulkan-only graphics-consumes-compute-output test is skipped under Mesa
llvmpipe; this is not hardware-GPU evidence. Windows executables remain
unrun under Smart App Control. The D-drive WSL VHDX remains the configured
84.29 GiB file; no CUDA or Android SDK was installed for this gate.

This page is a decision record, not a claim of paper acceptance or completion.
