# ManyMesh research status

Updated 2026-12-14. **No SIGGRAPH-ready contribution is established.** The
current cluster cuts lose to matched-face QEM and meshoptimizer controls, and
no tested optimization has passed its strongest-baseline gate. The FSR1
comparison that framed the last phase used a full-resolution reference. On the
same cohort the upscaler's own MSE was 22 to 406 times the LOD residual. The
standard per-asset ranking matched native sampling in five of 21 assets.

**Moving-camera TAAU screen (2026-12-18):** a 48-sample Bronze path with
matched 922-face cuts left ManyMesh 12.35 dB and 0.00353 LDR-FLIP behind
meshoptimizer under native MSAA; under TAAU at 0.75 scale it remained 12.07 dB
and 0.00388 LDR-FLIP behind. This one-asset screen does not pass the
quality-constrained-cost gate. See the [screen and reproduction scripts]
(tools/mmtrain/FILAMENT_TAAU_MOTION_SCREEN_20261218.md).

## One active direction: quality-constrained cost-aware cuts

This is a performance-first research line: the objective is to remove GPU,
vertex, or transfer work while keeping the rendered result inside a declared
quality floor. CUDA and a neural network are not prerequisites for this line;
the current implementation is a renderer-independent selector over an existing
meshoptimizer hierarchy. A phone measurement is still required before any
mobile claim.

The project has one remaining performance hypothesis, not two competing
branches. Keep the official meshoptimizer v1.3 hierarchy and legal group
boundaries fixed, then choose the runtime cut by measured marginal quality per
cost. The controller must meet a held-out LDR-FLIP, silhouette, SSIM, and
topology floor while reducing complete GPU time or vertex/triangle bandwidth
against the unmodified v1.3 cut. CPU/software timing, equal static faces, and
offline quota replays are development diagnostics only; they cannot pass the
gate. A real hardware GPU is required for the performance claim, and a phone
is required before making a mobile claim. If no cost reduction survives the
floor on untouched assets, this candidate closes and the repository remains a
benchmark/negative-result study.

A research-only compact vertex-layout control halved the resident vertex bytes
with 12-byte `u16` position plus octahedral-normal records, but it was 3.91%
slower on the 22,500-instance armchair stress and neutral (-0.09%) on bronze.
Its decoded image stayed close to float32, so the failure is decode cost rather
than quantization quality; it is closed as a standalone performance method.
See the [compact layout screen](tools/mmgeo/COMPACT_VERTEX_LAYOUT_SCREEN_20261205.md).

An isolated sensitivity prepass now derives the source-retention rule instead
of naming an asset after scoring. On a fixed 200-instance dense scene, the
generated policy was 5.36% and 8.18% faster in two long repeats, with 0.0083 dB
lower PSNR and +0.000050 FLIP. This passes the local development gate only;
the pool is reused and complete selection/upload/frame cost plus independent
asset confirmation remain open. See the [policy screen]
(tools/mmgeo/SCALE_SENSITIVITY_MIX_POLICY_SCREEN_20261205.md) and the earlier
[exploratory screen](tools/mmgeo/SCALE_SENSITIVITY_MIX_EXPLORATORY_SCREEN_20261205.md).

The first transfer check on the independent `display-wall` scene did not pass.
The default calibration rule was 5.74% faster in a short run but lost 0.070317
dB PSNR and added 0.0003726 FLIP. A predeclared absolute FLIP floor of 0.000100
recovered the image margins, yet its two long repeats measured -4.7552% and
-5.4837% GPU p50, so the 5% cost gate is inconclusive. This keeps the line in
development: the next run must use a new licensed split and complete
selection/upload/presentation accounting. See the [display-wall transfer
screen](tools/mmgeo/SCALE_SENSITIVITY_DISPLAY_WALL_TRANSFER_20261205.md).

The next controlled extension makes the sensitivity rule scale-aware instead
of retaining an entire asset at source. With a frozen projected-area exponent
of 2 and the same `0.000100` FLIP floor, display-wall improved to 7.41% and
6.86% faster in two long repeats, with -0.010944 dB PSNR and +0.00006450 FLIP.
The identical rule reduced to the failed default on layered-aisles (all caps
were 0.48), where the quality floor failed. This is one positive development
scene, not a generalization or SIGGRAPH pass. See the [area-policy screen]
(tools/mmgeo/SCALE_SENSITIVITY_AREA_POLICY_SCREEN_20261205.md).

The true cross-scene check is negative: a policy derived from mixed-scale and
applied unchanged to display-wall was 6.30% faster in a short run but lost
0.066155 dB PSNR and added 0.00035373 FLIP. The display-wall gain therefore
requires scene-local calibration and is not held-out evidence.

Forcing unseen assets to source restored the cross-scene image margin, but its
two long timing repeats were -7.69% and -3.21%, so the safe fallback is not a
cost pass. Allowing only the small unseen WaterBottle to coarse-render was just
-1.04% faster and added 0.00006192 FLIP; face count is not a reliable fallback.

The geometry-only follow-up uses source/cluster2 triangle-area loss and a
conservative calibration envelope, including for unseen assets. It transfers
the image floor to both scenes, but not the cost floor: display-wall measured
-4.84%/-7.00% and layered-aisles +0.23%/-1.23% in long repeats. See the
[geometry proxy screen](tools/mmgeo/GEOMETRY_PROXY_POLICY_SCREEN_20261205.md).

Adding isolated source-versus-cluster2 GPU p50 as a safety feature did not fix
scene cost: the display-wall short control was -6.91%, while layered-aisles
long repeats were -3.42% and -4.46%. The image floor remained stable, so this
closes isolated-asset cost as an adequate predictor of mixed-scene performance.

A scene-level marginal screen then measured one-asset-at-a-time cluster2 cuts.
Six of seven assets were slower; the only near-neutral asset was ToyCar. A
Cesium exclusion control preserved quality but reached only -3.22%/-4.52% in
two long repeats. The combined cut is non-additive because split draws must be
amortized. See the [scene marginal cost screen]
(tools/mmgeo/SCENE_MARGINAL_COST_SCREEN_20261205.md).

The follow-up enumerated all 128 joint subsets rather than adding those
marginals. A four-asset cut passed the image margins, but its two long Iris Xe
repeats were only -1.49% and -6.18% GPU p50. The 5% gate therefore remains
closed; the short -17.11% screen is not a performance claim. See the [joint
frontier screen](tools/mmgeo/SCENE_JOINT_FRONTIER_SCREEN_20261205.md).

The corrected fair-normal global-chain preflight is now closed as well. On the
cabinet it reached only 13,566/15,668 faces and was 0.27% faster than the
same-face meshoptimizer control in the offscreen GPU pass; on the armchair it
was +0.0019 dB PSNR but slightly worse FLIP and only 0.53% faster; bronze had
no legal simplified level. These are not complete-frame or held-out results,
and none reaches the 5% cost gate. See the [fair-normal chain report]
(tools/mmgeo/GLOBAL_CHAIN_FAIR_NORMAL_PREFLIGHT_20261205.md).

A global-parent representation diagnostic was then validated independently:
the parent reproduced the matched armchair cut but was rejected at the same
50% target on bronze ray and Chinese cabinet because exact boundary/topology
checks failed. Its 0.33% armchair GPU-p50 difference is not a cost win. See the
[validated global-root screen](tools/mmgeo/GLOBAL_ROOT_VALIDATED_HARDWARE_SCREEN_20261205.md).

A follow-up global-context DAG preflight applied whole-mesh context at every
level instead of adding one global root. At the exact 1,337-face armchair
budget it remained 6.3208 dB below meshoptimizer and 2.88% slower in the Iris
Xe GPU pass; a topology-only diagnostic was still 6.1594 dB below and 2.81%
slower. Both variants are closed, so this is not a second active branch. See
the [global-context DAG receipt](tools/mmgeo/GLOBAL_CONTEXT_DAG_PREFLIGHT_20261205.md).

A requested multi-level global-root fallback chain was also screened against
the same armchair control. Only the first 1,337-triangle parent passed the
existing topology/boundary gate; it was byte-identical to the validated
single-parent cut, with identical PSNR/SSIM/FLIP/silhouette and +0.10% GPU p50.
The chain is closed and is not a second active branch. See the [fallback-chain
receipt](tools/mmgeo/GLOBAL_ROOT_CHAIN_PREFLIGHT_20261205.md).

The chart-domain merge preflight then changed hierarchy geometry by joining
same-material chart components within a world-space distance, with a bounded
mutual-nearest control. At the frozen 1,337-face armchair cut, the best
distance closure reached 35.8354 dB PSNR and 0.131589 ms GPU p50 versus the
39.1457 dB / 0.125990 ms meshoptimizer control; the bounded pairing reached
32.7622 dB / 0.129245 ms. A pure-QEM unsplit diagnostic reached 36.2710 dB /
0.130182 ms. All three missed the quality floor and were slower, so chart-domain
merging is closed and no prototype/API change remains. See the [chart-domain
preflight](tools/mmgeo/CHART_DOMAIN_MERGE_PREFLIGHT_20261214.md).

A follow-up combined the closed cross-chart construction with the
`quality-first` simplifier ranking. It reached 37.5014 dB at the frozen
1,337-face armchair cut, still 1.6444 dB below meshoptimizer, with higher FLIP
and silhouette error and 4.53% slower GPU p50. The small +0.17 dB recovery
over unsplit charts does not reopen either mechanism. See the [quality-first
screen](tools/mmgeo/UNSPLIT_QUALITY_FIRST_ARMCHAIR_SCREEN_20261205.md).

The chain CLI also had a concrete option-wiring bug: `--corner-seam` was not
being copied into `SimplifyOptions::cornerSimplify` in chain mode, although the
DAG path already did so. The fix is retained, but the corrected chain-plus-
corner configuration is not a method: it gains 2.058 dB and 0.21% GPU p50 on
the 1,471-face armchair cut, loses 2.079 dB and 0.53% GPU p50 on bronze at 922
faces, and is mixed at the lower armchair budget. See the [wiring screen]
(tools/mmgeo/GLOBAL_CHAIN_CORNER_FIX_SCREEN_20261205.md).

The earlier FSR1 final-image fitting and differentiable fixed-topology/DAG
experiments remain in this document as dated negative controls. They are not
parallel active directions and are not a SIGGRAPH contribution claim.

A new fixed-topology control starts from strong meshoptimizer cuts and fits only
their vertex positions offline with the existing CPU projective-RGB optimizer.
It improves same-face LDR-FLIP on the armchair at 699 and 937 faces, but the
699-face result remains 2.344 dB below the unfit 937-face cut and is 12.3%
worse in mean FLIP. The Iris Xe screen therefore shows no lower-face
quality/cost Pareto win. This is a useful feasibility result, not a second
branch or a SIGGRAPH claim; details and hashes are in the [hardware screen]
(tools/mmtrain/FIXED_LOD_PROJECTIVE_FIT_HARDWARE_SCREEN_20261204.md).

The first exported cut from the quality-floor selector was also checked on the
same development armchair. Its original receipt used zero normals for the
source/control and is therefore not a valid lit-image comparison; it is kept
only as an audit trail. The proxy selector remains closed, and only a future
selector backed by measured per-view quality and complete cost can reopen the
line. See the [superseded selector hardware recheck]
(tools/mmgeo/QUALITY_FLOOR_SELECTOR_HARDWARE_RECHECK_ARMCHAIR_20261204.md)
and the corrected [normal-parity frontier preflight]
(tools/mmgeo/NODE_QUALITY_FRONTIER_PREFLIGHT_20261204.md).

The same proxy was then checked on `bronze_ray_statue`: its 882-face cut was
only 1.55% faster than the 922-face meshoptimizer cut, while losing 25.08 dB
PSNR and increasing FLIP by 20.1x. This closes the proxy across two development
assets, not just armchair. See the [cross-asset recheck]
(tools/mmgeo/QUALITY_FLOOR_SELECTOR_HARDWARE_RECHECK_CROSS_ASSET_20261204.md).

The fixed-topology projective fitter was also screened on bronze ray. Its CPU
proxy improved by +1.47/+1.65 dB, but the Iris Xe raster result regressed by
0.40/1.39 dB and worsened FLIP at both 716- and 744-face cuts. This closes the
current fitting configuration across three development assets; CPU proxy gains
cannot substitute for hardware quality. See the [cross-asset fitting screen]
(tools/mmtrain/FIXED_LOD_PROJECTIVE_FIT_CROSS_ASSET_HARDWARE_20261204.md).

The next implementation uses a worst-view quality floor rather than one
scalar threshold: a candidate cut is admitted only when every frozen
calibration view remains within its LDR-FLIP, silhouette, SSIM, and topology
margins. The selector contract and smoke test are documented in the
[multi-view selector report](tools/mmgeo/MULTIVIEW_QUALITY_FLOOR_SELECTOR_20261204.md).
This is an unvalidated mechanism until it has measured quality and complete
hardware cost on untouched assets.

The first complete per-node measurement plumbing now exists for the saved
armchair DAG: all 159 node targets produced legal whole-asset cuts and were
scored over three Iris Xe/D3D12 views. The stored 1,337-face cut remained far
behind the normal-parity meshoptimizer control (32.82 versus 39.15 dB PSNR,
+0.00523 mean FLIP, and +7.87% p50 GPU time). An older zero-normal receipt is
not comparable and is excluded. This is a negative preflight for the
existing ManyMesh hierarchy, not a test of the still-open official-hierarchy
controller. See the [per-node frontier preflight]
(tools/mmgeo/NODE_QUALITY_FRONTIER_PREFLIGHT_20261204.md).

The pinned upstream ClusterLOD demo has now been instrumented in a research
copy to export its groups, refinement links, clusters, and hierarchy nodes.
Its native level-one cut was 2.995 dB below the normal-parity 1,337-face
meshoptimizer control and 6.77% slower. This supplies the official-hierarchy
input artifact, but not yet a quality-aware mixed-cut result. On this asset the
exported graph is a whole-asset level chain, so it does not yet expose legal
spatial mixed cuts; a spatially partitioned, crack-free hierarchy is a
prerequisite. See the [official ClusterLOD preflight]
(tools/mmgeo/OFFICIAL_CLUSTERLOD_LEVEL_PREFLIGHT_20261204.md).

The first Iris Xe/D3D12 hardware quality-cost curve also closes the tested
threshold/ratio implementation: at 2,756 faces it measured 0.0483 ms with
32.25 dB PSNR for ManyMesh versus 0.0512 ms and 45.25 dB for same-face
meshoptimizer. The small time difference fails the fixed quality floor by a
large margin. The open question therefore requires a different selection
mechanism, not another threshold or ratio sweep. See the
[hardware quality-cost control](tools/mmgeo/HARDWARE_QUALITY_COST_CURVE_20261204.md).

The three-view Iris Xe calibration confirms the same decision under a
worst-view floor: the ratio cut averaged 31.3629 dB versus meshoptimizer's
45.6920 dB at identical 2,756 faces, with effectively equal GPU p50. This is
still one reused development asset and is not held-out evidence. See the
[multi-view hardware calibration](tools/mmgeo/MULTIVIEW_HARDWARE_QUALITY_FLOOR_CALIBRATION_20261204.md).
On a second CC-BY development asset, GlassBrokenWindow, a 487-face ManyMesh
cut scored 38.8077 dB versus 41.2896 dB for same-face meshoptimizer and was
2.15% slower after matched area-weighted normals. This cross-asset screen also
fails the quality floor; it is not held-out confirmation. See the
[cross-asset hardware screen](tools/mmgeo/MULTIVIEW_HARDWARE_CROSS_ASSET_20261204.md).
The historical 491-face CPU exception was rechecked under the same hardware
protocol and also lost by 2.71 dB mean PSNR, closing that narrow exception.
An index-cache reorder of the stock 491-face meshoptimizer cut preserved every
quality metric but was 0.73% slower in the longer Iris Xe screen, so this local
performance control is also closed. See the [reorder screen](tools/mmgeo/INDEX_CACHE_REORDER_SCREEN_20261204.md).

Static batching was then tested on the existing three mixed-scene layouts with
the geometry and transforms held fixed. It reduced seven asset-group draws to
one, but median Iris Xe/D3D12 GPU time increased 3.48% for the source arm and
2.22% for the depth-2 cluster arm; paired PSNR/SSIM/FLIP stayed numerically
unchanged. This closes draw-count-only batching as a method. See the
[static batching screen](tools/mmtrain/STATIC_BATCHING_SCREEN_20261204.md).
A second isolation screen split the same 1,337-face armchair geometry into 33
draws versus one assembled draw; the repeated p50 difference was only 0.26%.
This gives no evidence for a global-root draw-count win. See the
[global-root proxy](tools/mmgeo/MULTIDRAW_GLOBAL_ROOT_PROXY_CHINESE_ARMCHAIR_20261204.md).

The BC-18 global-locked construction was then measured under the same Iris
Xe/D3D12 offscreen harness at 6,204 faces on `rock_09`. Repeated p50 GPU-pass
time was 3.16% to 5.12% slower than the official cluster v1.3 cut, while mean
PSNR was 0.1721 dB lower and mean SSIM was lower. Its small FLIP and silhouette
improvements did not satisfy the all-metric quality floor, so this offline
quality construction is closed as a performance candidate. The harness is not
a complete-frame measurement. See the [BC-18 hardware screen](tools/mmgeo/BC18_GLOBAL_LOCKED_HARDWARE_SCREEN_20261204.md).

A lossless MMB node-order screen also failed as a stable streaming method:
level-major order reduced fetched bytes on some 4 KiB pages, but the median
change was only -4.25% across 10 graphs and 0% at the default 64 KiB page size,
with regressions on smaller graphs. The binary parser and page decoder accepted
the reordered files, but no hardware network gain is claimed. See the [MMB
page-locality screen](tools/mmgeo/MMB_PAGE_LOCALITY_SCREEN_20261204.md).

The next cost proxy also failed to expose a free win: exact unique canonical
vertex counts were added to triangle/binning work for legal accumulated-error
cuts. On three reusable graphs, every threshold remained on the error/triangle/
vertex frontier, so no stored cut was strictly dominated. This closes the
same-tree vertex/binning proxy before hardware timing; it does not prove that
the hierarchy is hardware-optimal. See the [vertex/binning frontier screen](tools/mmgeo/CUT_VERTEX_BIN_FRONTIER_20261204.md).

BC-20 then tested the stronger boundary-locked global solver at lower face
budgets. On `rock_09`, reducing 0.58% of faces lost 0.196 dB mean PSNR and
was 2.78% slower; reducing 2.51% lost 0.375 dB and was 3.51% slower. The
unrestricted whole-mesh meshoptimizer control retained the quality-cost trade,
so this does not advance the locked ManyMesh construction. See the [BC-20 result](tools/mmtrain/BASE_CUT_BC20_RESULT_20261204.md).
The same mechanism across the eight BC-16 development assets passed the full
quality/cost gate on only 1/8 assets; the locked arm averaged −0.562 dB PSNR
while reducing GPU-pass p50 by 4.86%. This closes the tested lower-budget
boundary-locked mechanism as a stable candidate. See the [cross-asset BC-20 screen](tools/mmtrain/BASE_CUT_BC20_CROSS_ASSET_20261204.md).

An exhaustive one-step local-parent screen on the saved Pirate and Monkey DAGs
also found no escape: all 20 legal parent replacements missed the same-face
meshoptimizer quality/cost floor (0/20 passed). This closes local coarsening of
the existing hierarchy; it does not close a new hierarchy construction. See
the [cross-asset parent-coarsening screen](tools/mmgeo/LEGAL_PARENT_COARSENING_CROSS_ASSET_20261204.md).

The first new-asset screen extends the same protocol to the frozen PolyHaven
`bronze_ray_statue` pool entry. After correcting normal parity, the 922-face
ManyMesh cut was 1.66% slower in the offscreen p50 and lost 7.3305 dB mean
PSNR and 0.001585 mean LDR-FLIP to meshoptimizer; the two legal 906-face parent
alternatives also failed the declared gate. This is new-asset development
evidence, not the final held-out confirmation study. See the
[bronze-ray hardware screen](tools/mmgeo/MULTIVIEW_HARDWARE_UNTOUCHED_BRONZE_RAY_20261205.md).

The same screen on a different PolyHaven furniture asset, `chinese_armchair`,
also failed after the same normal-parity correction: at 1,337 matched faces,
ManyMesh was 4.16% slower and lost 5.8709 dB mean PSNR and 0.004368 mean
LDR-FLIP. None of its 22 legal local
parents passed. This is still new-asset development evidence, but it makes a
single-model explanation less plausible. See the
[armchair hardware screen](tools/mmgeo/MULTIVIEW_HARDWARE_UNTOUCHED_CHINESE_ARMCHAIR_20261205.md).

A preregistered multi-budget extension then tested coarser legal cuts on the
same armchair DAG. Ratios 0.55, 0.60, and 0.65 all remained slower than the
1,337-face meshoptimizer control; the best image trade (ratio 0.65) was still
0.3982 dB lower in mean PSNR and 5.63% slower. This closes the tested uniform
ratio extension rather than just the matched 0.55 cut. See the
[multi-budget ratio report](tools/mmgeo/MULTIVIEW_HARDWARE_RATIO_EXTENSION_CHINESE_ARMCHAIR_20261204.md).

An exhaustive single-node neighborhood around that armchair cut then forced
all 150 DAG nodes one at a time and measured each resulting legal whole-scene
cut. None met the quality floor; the fastest was still 2.49% slower than
meshoptimizer and the best PSNR candidate was 1.58 dB behind. This closes
local selection changes around the current hierarchy, without pretending that
whole-scene losses are additive per node. See the
[forced-node neighborhood report](tools/mmgeo/FORCED_NODE_NEIGHBORHOOD_CHINESE_ARMCHAIR_20261205.md).

A genuinely different 64/64 cluster partition also failed on the armchair:
at the same 1,337 faces it scored 32.40 dB mean PSNR and was 4.83% slower than
meshoptimizer, 0.88 dB below the corrected default 128/128 cut. Cluster
size alone is therefore closed as a rescue mechanism. See the
[64/64 cluster control](tools/mmgeo/MULTIVIEW_HARDWARE_CLUSTER64_CHINESE_ARMCHAIR_20261205.md).

The finite cluster-limit check is now complete. A 32/32 partition produced an
exact 1,337-face cut but still scored 32.4005 dB and was 3.39% slower than
meshoptimizer; a 256/256 partition selected 1,335 faces and therefore failed
the matched-face eligibility check. Together with the default 128/128 and
64/64 runs, this closes the tested cluster-size grid rather than merely one
setting. See the [32/32 and 256/256 screen](tools/mmgeo/MULTIVIEW_HARDWARE_CLUSTER32_256_CHINESE_ARMCHAIR_20261205.md).

The stock normal-cone clustering option was also screened at an exact 1,335
faces with matched normals. It remained 5.8005 dB below meshoptimizer and was
1.60% slower, so cone weighting is closed as a baseline rather than a method.
See the [cone-weight control](tools/mmgeo/MULTIVIEW_HARDWARE_CONE_WEIGHT_CHINESE_ARMCHAIR_20261206.md).

A frozen parent-grouping screen on the same armchair then tested
`dag-group=2,4,8,16` with the 128/128 cluster limits unchanged. Every variant
exported the same normalized 1,337-face geometry as the saved `dag-group=8`
cut, so the static quality result is unchanged and the serialized MMB byte
difference is not a GPU or mobile measurement. This closes grouping-only
construction for the asset; see the [grouping screen](tools/mmgeo/DAG_GROUPING_ARMCHAIR_SCREEN_20261205.md).

A contour-aware exact-budget selector was then screened on the same saved DAG.
It improved the weak ManyMesh cut by about 5.22 dB PSNR and lowered FLIP, but
still lost 0.6556 dB to meshoptimizer, worsened silhouette XOR by 0.000392,
and was 5.30–6.88% slower in two offscreen GPU runs. Close this fixed
grazing-normal proxy configuration; it is a signal for future construction
work, not a passed method. See the [contour-aware screen](tools/mmgeo/CONTOUR_AWARE_DAG_ARMCHAIR_SCREEN_20261205.md).

The follow-up exhaustive one-node neighborhood around that contour cut found
150 legal forced outputs, but only 31 were exactly 1,337 faces and all 31 were
the same normalized geometry. The remaining 119 were budget-ineligible; among
the eligible rows, 0/31 passed the full quality floor and 0/31 passed the
5%-lower GPU-cost gate. This closes local selector changes on the fixed DAG;
the next candidate must rebuild hierarchy geometry or introduce a measured
tile-aware cost model. See the [contour neighborhood screen](tools/mmgeo/CONTOUR_AWARE_NEIGHBORHOOD_ARMCHAIR_SCREEN_20261205.md).

A bounded multi-node oracle then generated 64 distinct, exact-1,337-face
composites from the same DAG. None passed the quality floor; the best PSNR was
33.9426 dB versus meshoptimizer's 39.1457 dB, and the fastest candidate was
1.55% slower. This closes finite single- and multi-node reallocation on the
saved hierarchy. The next experiment must construct different hierarchy
geometry or use a measured tile-aware construction objective. See the
[multi-node composite screen](tools/mmgeo/MULTINODE_COMPOSITE_ARMCHAIR_SCREEN_20261206.md).

A research-only tile-aware grouping policy then organized adjacent children by
projected 16x16 tile footprint over three frozen views. It changed the graph
and MMB hashes but produced the same canonical 1,337-face triangle set and
identical image metrics as the baseline; its Iris Xe p50 was 3.58% slower than
meshoptimizer. This closes grouping-only tile awareness. The next candidate
must change parent geometry or cluster construction itself. See the [tile-aware
grouping screen](tools/mmgeo/TILE_AWARE_GROUPING_ARMCHAIR_SCREEN_20261206.md).

The first construction change after those controls allowed meshoptimizer's
partition to cross UV/normal chart seams (`splitCharts=0`). On the same armchair
it changed the graph from 150 nodes to 81, recovered 4.0525 dB mean PSNR over
the weak ManyMesh cut, and reduced mean LDR-FLIP. It still lost 1.8184 dB to
same-face meshoptimizer and was 4.19% slower on Iris Xe (0/1 quality-plus-cost
passes). Close this configuration; it is evidence that hierarchy geometry
matters, not a validated method. See the [unsplit-chart screen](tools/mmgeo/UNSPLIT_CHARTS_ARMCHAIR_SCREEN_20261206.md).

A separate cache-scan construction then optimized the triangle order for the
vertex cache and grouped consecutive triangles with `buildMeshletsScan`. It
changed the graph again, but the 1,337-face cut lost 5.8751 dB mean PSNR to
meshoptimizer and was 1.55% slower on Iris Xe (0/1 quality-plus-cost passes).
Close scan construction and keep the greedy builder as the default. See the
[cache-scan screen](tools/mmgeo/CACHE_SCAN_CLUSTER_ARMCHAIR_SCREEN_20261207.md).

The frozen `splitCharts=0` construction was then transferred to untouched
`bronze_ray_statue`. It lost 7.8963 dB mean PSNR to meshoptimizer and another
0.5657 dB relative to that asset's default ManyMesh cut; its 0.28% p50 speed
advantage was below the 5% gate. This closes chart crossing as a transferable
method rather than a general performance contribution. See the [bronze-ray
transfer screen](tools/mmgeo/UNSPLIT_CHARTS_BRONZE_RAY_TRANSFER_20261208.md).

The frozen projected-tile parent grouping was also transferred to bronze ray.
It changed the DAG but lost 7.6864 dB mean PSNR to meshoptimizer and was 1.92%
slower on Iris Xe (0/1 quality-plus-cost passes). Close tile-aware grouping as
a transferable method; projected tile unions alone are not a quality-preserving
cost model. See the [tile-aware transfer screen](tools/mmgeo/TILE_AWARE_GROUPING_BRONZE_RAY_TRANSFER_20261208.md).

An overdraw-aware triangle reorder was then tested before greedy meshlet
construction on both assets. It produced byte-identical DAGs and selected PLYs
to the already-closed unsplit-chart construction, so its quality/cost receipts
were unchanged and both gates remained 0/1. Close it as a no-op; the research
flag remains off by default. See the [overdraw screen](tools/mmgeo/OVERDRAW_CLUSTER_TRANSFER_SCREEN_20261209.md).

A frozen multi-budget frontier now compares the default DAG against stock
meshoptimizer at four actual face counts on both development assets. Across
eight matched pairs, ManyMesh is 2.10--11.40 dB lower in mean PSNR; it is never
5% faster, and it is slower in five of eight pairs. The closest point (the
1,737-face armchair cut) is still 2.10 dB lower and 4.65% slower. This closes
the current default construction as a performance-quality candidate rather
than just a single-budget failure. See the [multi-budget hardware frontier](tools/mmgeo/MULTI_BUDGET_HARDWARE_FRONTIER_20261210.md)
and its raw receipts.

The scale check on a larger topology-clean `chinese_cabinet` confirms that the
problem is not limited to the two smaller development assets. At four exact
face matches (5,484--10,184 faces), ManyMesh was 18.34--22.74 dB below
meshoptimizer and had 0.0467--0.0501 higher mean LDR-FLIP, while its offscreen
Iris Xe GPU pass was 8.28--13.46% faster. The speed result is therefore not a
quality-preserving win and does not pass the active floor. This closes the
current construction's scale explanation; the next candidate must preserve
quality while reducing complete cost. See the [Chinese cabinet frontier](tools/mmgeo/MULTI_BUDGET_HARDWARE_FRONTIER_CHINESE_CABINET_20261212.md).

A fixed `attribute-qem=0` cabinet control did not produce an eligible matched
budget: all requested 35--65% cuts collapsed to the same 10,276-face output,
while the default 65% control has 10,184 faces. No quality or performance
ranking is reported from this run. See the [budget screen](tools/mmgeo/ATTRIBUTE_QEM_OFF_CABINET_BUDGET_SCREEN_20261204.md).

The existing cut-local compaction path was then measured as a zero-quality-loss
performance baseline. At the 50% cuts it removes 53.0% of vertex slots on
`bronze_ray_statue` and 49.5% on `chinese_armchair`, equivalent to 17,120 B and
24,480 B at a representative 32-byte position/normal/UV stride. This reduces
resident and transfer bytes only; the interleaved small-buffer Iris Xe probe
found no stable upload or draw speedup. It is standard engineering rather than
a SIGGRAPH contribution. See the
[compaction screen](tools/mmgeo/CUT_LOCAL_VERTEX_COMPACTION_SCREEN_20261211.md).

An offline MMB page audit checked whether that remap already implies a
progressive-streaming win. At the default 64 KiB page size, selected node pages
still cover 74,836 B of bronze's 74,836 B node payload and 130,480 B of the
armchair's 130,480 B payload. The larger cabinet leaves a 4.6% optimistic
whole-blob lower bound after metadata and sparse source positions, before
generated-vertex and transport overhead. Smaller pages expose a locality trade,
but this is not a network measurement or a format change. Keep compaction as a
zero-quality-loss residency baseline and do not call it a streaming or mobile
gain. See the [streaming audit](tools/mmgeo/STREAM_LOCAL_VERTEX_COMPACTION_AUDIT_20261214.md).

A separate static-sidecar screen then serialized the already-selected cuts as
complete sparse meshes. This removed 57.7% of bronze bytes, 62.4% of armchair
bytes, and 71.8% of the larger cabinet bytes with identical selected geometry.
That is an asset-load/residency option, not progressive streaming: it drops the
hierarchy, has no phone or network timing, and Draco/meshopt remain the strong
static compression baselines. The 20-bit Draco diagnostic decoded in 0.10--0.85
ms p50 on the desktop CPU, not on a phone. It is engineering evidence, not a
SIGGRAPH algorithm. See the [sidecar codec screen](tools/mmtrain/STATIC_SPARSE_SIDECAR_CODEC_SCREEN_20261214.md).

A follow-up loopback trace compared the same selected MMB cut (metadata prefix
plus selected 64 KiB pages) with one complete sidecar GET. The MMB path used
3/3/11 requests for bronze/armchair/cabinet versus one each for the sidecar;
sidecar p50 wall time was 69.39--91.11% lower and fetched bytes were 57.70--
68.13% lower. This is a WSL localhost protocol trace only: it is not a phone,
WAN, TLS, radio, power, or startup result, and it does not justify a format or
SIGGRAPH claim. See the [local transfer trace](tools/mmtrain/STATIC_SIDECAR_LOCAL_TRANSFER_TRACE_20261214.md).

The cabinet sidecar was then re-exported with an eight-float position/normal/UV
schema and material/submesh records. Its 7,834 triangle positions match the
old position-only sidecar at `1e-6`, while the schema-only payload is 307,932 B:
60.24% below the full MMB, or 55.06% below the bytes fetched by its selected
pages. A ten-repetition loopback trace measured 1 request and 5.65 ms p50 for
the schema-only sidecar versus 11 requests and 52.45 ms for those MMB pages. This
is still localhost asset-load evidence, not a phone/GPU result; see the
[attribute-upgrade audit](tools/mmtrain/STATIC_SIDECAR_ATTRIBUTE_UPGRADE_20261214.md).
The GPU attribute audit found that all 4,472 sidecar normal vectors are zero;
the file is therefore not attribute-complete for a lit render. Its 44.13 dB
CPU position-driven diagnostic is not a full-render quality result. On Iris
Xe/D3D12 it scored only 14.58 dB / 0.848812 SSIM / 0.219688 FLIP at 0.1473 ms
p50, while the same-face meshoptimizer control scored 48.41 dB / 0.995762 /
0.001036 at 0.1647 ms. See the [corrected sidecar audit](tools/mmtrain/STATIC_SIDECAR_ATTRIBUTE_UPGRADE_20261214.md).
As a bounded repair diagnostic, copying source normals for 4,444 exact-position
matches and area-weighting the remaining 28 vertices raised the sidecar to
28.47 dB / 0.952933 SSIM / 0.049605 FLIP at 0.1484 ms, still far below
meshoptimizer and not equivalent to preserving per-corner attributes. This
closes the quality-preserving sidecar path rather than turning it into a method.
The CPU same-face meshoptimizer control scores 52.63 dB / 0.999145 SSIM /
0.000514 FLIP, so the sidecar cut is 8.50 dB lower and 0.000908 worse in FLIP.
This closes any quality-preserving GPU claim for the sidecar; its remaining
value is only the measured asset-load byte/request reduction. Both this cut and
the same-face meshoptimizer control preserve the source's 1,112 directed
boundary edges and pass the topology audit.

A separate cabinet diagnostic decoded a 20-bit Draco geometry payload and
recomputed normals before the same Iris Xe/D3D12 harness. It reached 0.1354 ms
p50, but only 27.22 dB / 0.936347 SSIM / 0.051278 LDR-FLIP, versus 48.41 dB /
0.995762 / 0.001036 at 0.1651 ms for exact-face meshoptimizer. The 0.8396 ms
CPU decode, missing source attributes, and GPU upload are outside that timer;
this is a codec baseline, not a quality-preserving method or a phone result.
See the [decoded Draco hardware screen](tools/mmtrain/GEOMETRY_CODEC_HARDWARE_QUALITY_CABINET_20261205.md).

The larger cabinet follow-up confirms the boundary: compaction cut the
10,184-face ManyMesh payload by 54.7% and improved the upload proxy by 21.63%,
but changed draw p50 by only 0.31%; the same-face meshoptimizer control changed
draw p50 by 0.55%. Both images were byte-identical. Keep this as a byte and
residency baseline, not as a GPU-ms claim. See the [cabinet compaction
screen](tools/mmgeo/CABINET_COMPACTION_HARDWARE_SCREEN_20261212.md).

A genuinely different global simplification-chain control was then screened on
the same cabinet. At six exact same-face points, the chain was 13.37--26.37 dB
below meshoptimizer and 0.0496--0.0514 higher in mean LDR-FLIP, while only
1.73--4.00% faster in the offscreen Iris Xe pass. Close this global-chain
construction; the next candidate must change the simplification objective or
representation, not only the hierarchy shape. See the [global-chain hardware
screen](tools/mmgeo/GLOBAL_CHAIN_HARDWARE_SCREEN_CHINESE_CABINET_20261213.md).

A distance sweep tested whether a far camera could turn the existing speed
trade into a quality-floor win. At z=11.2, the 7,050-face ManyMesh cut reached
0.00802 mean LDR-FLIP but was still 6.04% slower than same-face meshoptimizer,
which reached 0.00125 FLIP; the 5,484-face pair was 7.96% slower. Close
distance-only relaxation as a mechanism. See the [distance quality-floor
screen](tools/mmgeo/DISTANCE_QUALITY_FLOOR_SCREEN_CHINESE_CABINET_20261213.md).

A pre-registered `partition_size` sweep on the pinned ClusterLOD research copy
then produced the first spatial-group graph. The only budget-eligible arm
(`partition_size=8`, 1,335 faces) still lost 0.4998 dB mean PSNR and was 5.99%
slower than same-face meshoptimizer. Its two coarse groups also share child
groups, so the stock refinement links do not define a legal independent
mixed-cut cover. Close partition-size-only construction; a surviving method
must rebuild disjoint regions with locked interfaces. See the [partition
screen](tools/mmgeo/CLUSTERLOD_PARTITION_SCREEN_20261214.md).

A disjoint-parent research mode then removed the overlapping child links by
keeping each parent region intact. The graph audit passed, but the first
1,332-face mixed frontier contained a duplicate geometric face and 142 boundary
edges; its hardware result was 16.73 dB below the exact-budget stock control.
This closes naive disjoint grouping. A surviving hierarchy must make the
simplifier boundary-compatible, not merely make the graph links disjoint. See
the [disjoint-parent screen]
(tools/mmgeo/CLUSTERLOD_DISJOINT_GROUP_SCREEN_20261214.md).
An enumeration of 392 frontiers found 45 topology-valid choices; the native
1,335-face choice and the two nearest stock-comparable alternatives all failed
the quality/cost gate. The raw frontier receipt is included in that report.

The follow-up boundary-compatible simplifier preserved every triangle touching
an inter-region boundary and simplified only interior triangles. This removed
the duplicate/non-manifold failure: 24 of 150 enumerated frontiers were
topology-valid, including an exact 1,337-face frontier. It still lost 0.7695 dB
mean PSNR, worsened mean LDR-FLIP by 0.000906 and silhouette XOR by 0.000392, and was
8.11% slower than the matched stock control on Iris Xe/D3D12. Close this
mechanism; boundary compatibility is now a verified topology constraint, not a
quality/cost win. See the [boundary-preserve screen]
(tools/mmgeo/CLUSTERLOD_BOUNDARY_PRESERVE_SCREEN_20261214.md).
The frozen cross-asset check on `bronze_ray_statue` reproduced the disjoint
graph but its exact 922-face frontier still had one non-manifold edge; no
topology-valid frontier matched the stock budget. The ineligible diagnostic
was 5.4777 dB below meshoptimizer and 4.85% slower, so this construction is
closed as non-transferable rather than promoted from one armchair result.

The full boundary-preserve level curve also found no hidden operating point:
at near-matched levels it was 1.05--6.98% faster only after losing at least one
image metric, while the one quality-improving level was 1.65% slower. This
closes the whole tested level range, not just the 1,337-face point. See the
[full-level curve](tools/mmgeo/CLUSTERLOD_BOUNDARY_FULL_CURVE_SCREEN_20261214.md).

A lossless meshoptimizer vertex-fetch remap was then checked as a separate
performance control. It removed 28.8% of an uncompact armchair PLY's bytes but
changed Iris Xe p50 by +0.20% and +0.34% on stock and boundary arms; canonical
meshoptimizer output on the cabinet was already compact and changed by +0.095%.
Image metrics were identical. This is export hygiene, not a GPU or SIGGRAPH
method. See the [vertex-fetch layout screen](tools/mmgeo/VERTEX_FETCH_LAYOUT_SCREEN_20261205.md).

All 24 topology-valid mixed frontiers of the boundary-preserve research graph
were then rendered against the 1,336-face stock control. Fifteen met the four
quality floors, but none met the 5% cost margin; the fastest quality-floor row
was still 0.84% slower. This closes mixed selection for that hierarchy, not
just its native level. See the [mixed-frontier hardware screen](tools/mmgeo/CLUSTERLOD_MIXED_FRONTIER_HARDWARE_SCREEN_20261214.md).

## Current verdict

No SIGGRAPH-ready algorithm has been demonstrated. The strongest matched
baseline remains the unmodified meshoptimizer v1.3 cut: the existing ManyMesh
cuts lose quality on the Iris Xe multi-view checks, and the boundary-locked
lower-budget construction passes the full gate on only 1 of 8 development
assets. Compression, batching, cache reorder, fixed group-size scheduling, and
the earlier neural/image-fit controls are reproducible baselines, not active
branches.

The cluster-affine quantized-sidecar screen now uses a little-endian bit-packed
position stream. At 10/12/14 bits it reduces the complete attribute payload by
22.85/21.55/20.24%, while the three-view Iris Xe calibration changes decoded
draw p50 by only -1.47/-0.93/-0.72% relative to the exact selected cut. These
are asset-load and draw-only diagnostics on one development asset, not a phone
or complete-frame result; no formal image-quality tolerance was preregistered.
The source-relative geometry remains behind same-face meshoptimizer, so this
reopens only a representation baseline, not the paper method or a second
branch. See the [quantized sidecar screen](tools/mmgeo/CLUSTER_QUANTIZED_SIDECAR_SCREEN_20261204.md).
The follow-up on bronze ray and cabinet confirms that the byte gate is not
universal: their fixed-metadata reductions are only 10.29--13.27% and
14.74--17.56%, respectively, although their decoded three-view images remain
close to their exact selected cuts. See the [cross-asset screen](tools/mmgeo/CLUSTER_QUANTIZED_SIDECAR_CROSS_ASSET_20261204.md).

A same-line attribute-packed variant then quantized normals and UVs as well as
positions. It reduced the complete selected-cut payload by 33.28--45.98% on
all three development assets; the common 12-bit rows had mean LDR-FLIP of
0.000143/0.001114/0.0000702 for bronze/armchair/cabinet. This is a stronger
asset-load baseline, but Python decode took roughly 3--24 ms and the GPU
receipt still draws expanded float32 PLYs. It does not establish a complete
frame-time or phone win, change `.mmb`, or create a SIGGRAPH method. See the
[attribute-packed screen](tools/mmgeo/CLUSTER_ATTRIBUTE_PACKED_SIDECAR_SCREEN_20261204.md).
The cabinet quality rows are explicitly zero-normal geometry diagnostics; only
bronze and armchair support lit-render quality evidence here.
Against the existing geometry-only Draco receipts plus raw attribute bytes,
the 12-bit sidecar is within 8.27% (bronze), 3.32% smaller (armchair), and
3.74% larger (cabinet), but its Python decode is roughly 27--30x slower than
the geometry-only decode. This is accounting, not a codec win, because Draco's
attribute decode is still missing.

That missing comparison is now implemented as a research-only attribute Draco
baseline. On bronze and armchair, 12-bit Draco is 49.4% and 52.9% of the
attribute-packed sidecar bytes, with 0.70/0.71 ms decode versus 3.11/4.61 ms
for the Python sidecar. Its matched-cut hardware rows remain close in image
quality, so the sidecar is closed as the compression-leading option. Cabinet
is excluded from lit-quality scoring because its source normals are all zero.
See the [attribute Draco baseline](tools/mmtrain/ATTRIBUTE_DRACO_BASELINE_20261204.md).

A rate-adaptive follow-up keeps the same cut and byte budget but assigns
8/10/11/12/14-bit precision per cluster using a fixed three-view projected
error proxy. Against uniform 11-bit streams, the two development assets gained
0.163/3.618 dB PSNR and lower FLIP at essentially identical bytes; the decoded
draw remained within +0.32/+0.72% GPU p50 because both paths expand to float32.
This is a useful rate--distortion preflight, not a GPU, phone, or SIGGRAPH
result. A packed GPU/loader implementation and untouched assets are required
before it can reopen the representation gate. See the [rate-adaptive sidecar
screen](tools/mmgeo/RATE_ADAPTIVE_ATTRIBUTE_SIDECAR_SCREEN_20261205.md).

The first packed GPU decode step now keeps position and normals in `u16`
vertex attributes and reconstructs them in the vertex shader. It cuts vertex
attribute bytes by 33.3% on the same two development cuts, with 68.24/72.10 dB
PSNR against float32 and longer Iris Xe GPU p50 deltas of +1.55%/−0.37%.
The 10,000-instance stress run changed GPU p50 by only +0.0087%/+0.0033%, so
this remains a bandwidth signal with no complete-frame or phone claim. A
production loader, cluster-local bounds, and untouched-asset gate are still
required. A 640×640 long repeat also stayed within ±0.01%; the isolated
short-run Bronze −9.9% value was not reproducible and is excluded. See the
[packed vertex decode screen](tools/mmgeo/GPU_PACKED_VERTEX_DECODE_SCREEN_20261205.md).

A frozen 2x2 follow-up combined that packed vertex path with a lossless
`uint16` index path. On the fair selected meshes, the joint arm changed Iris Xe
GPU p50 by **+0.60%** on armchair and **-1.37%** on bronze, while reducing both
vertex and index payloads. It remains below the 5% gate and is closed as a
desktop engineering interaction, not a second algorithmic branch or a public
format proposal. See the [factor screen](tools/mmgeo/VERTEX_INDEX_FACTOR_GPU_SCREEN_20261205.md).

The first genuinely new quality--cost construction after the hierarchy
controls was also screened. `--quality-cost-grouping` grows a parent by the
number of shared edges it releases per newly touched projected tile. It passed
the build and topology checks but produced **0/2** quality-plus-cost gates:
armchair was the same geometry as the earlier tile-aware grouping screen and
bronze was **7.5164 dB** below meshoptimizer and **2.45%** slower. This closes
the policy; do not tune its ratio or tile size. See the [quality-cost grouping
screen](tools/mmgeo/QUALITY_COST_GROUPING_SCREEN_20261204.md).

A narrower retry control then enumerated all three axis-contiguous cuts for a
rejected parent, minimizing cross-half shared canonical vertices before
triangle imbalance. It preserved the strict topology and boundary gates, but
the frozen armchair and bronze cuts were exactly the existing **1,337-face /
33-draw** and **922-face / 6-draw** outputs. This is a **0/2 no-op** and is
closed; the research switch remains off by default for audit only. See the
[boundary-aware retry screen](tools/mmgeo/BOUNDARY_AWARE_RETRY_SCREEN_20261204.md).

The next boundary-pressure grouping changed the selected geometry on both
assets by prioritizing canonical vertices unlocked inside a group. Armchair's
metrics were identical but **0.08--0.48% slower** across two captures; bronze
was only **2.57--3.23% faster**, but lost **0.698 dB** PSNR, worsened FLIP, and
used 9 rather than 6 draws. It therefore passed
**0/2** complete gates and is closed. See the
[boundary-pressure screen](tools/mmgeo/BOUNDARY_PRESSURE_GROUPING_SCREEN_20261204.md).

A triangle-footprint tile-cost construction then replaced node bounding spheres
with conservative projected triangle bounds. Armchair was byte-identical to
the baseline and **0.10% slower**. Bronze improved FLIP/SSIM slightly, but
lost **0.073 dB** PSNR, was **2.37% slower**, and rose from 6 to 9 draws. This
also passed **0/2** complete gates and is closed; the triangle projection is
retained only as an auditable control. See the [triangle tile screen]
(tools/mmgeo/TRIANGLE_TILE_GROUPING_SCREEN_20261204.md).

The Android hardware preflight found no `adb`, SDK, NDK, emulator, or physical
device path on this workstation. Mobile performance therefore remains **not
measured**; no emulator or software-rendered timing is substituted. See the
[Android preflight](tools/mmtrain/ANDROID_HARDWARE_PREFLIGHT_20261204.md).

The quality harness now retains the offscreen `submitAndWaitMs` diagnostic
instead of reporting only GPU timestamps. On the two development assets this
made ManyMesh 6.19--7.15% faster than same-face meshoptimizer in command
submission/readback, but it lost 5.38--6.55 dB PSNR and every image-quality
floor. This is useful cost accounting, not complete-frame, phone, or SIGGRAPH
evidence. See the [submit-and-wait screen]
(tools/mmgeo/END_TO_END_SUBMIT_WAIT_SCREEN_20261204.md).

The native Filament `mm_bench --headless` loop also runs in WSL and reports
CPU/GPU frame medians. It currently uses Mesa llvmpipe: at 1,471 equal faces,
ManyMesh was 3.65% slower in the software GPU median. This verifies frame
timing plumbing only; Iris Xe and phone frame costs remain unverified. See the
[native frame preflight]
(tools/mmgeo/FILAMENT_HEADLESS_FRAME_PREFLIGHT_20261204.md).

The only remaining experiment that can change this verdict is a genuinely new
hierarchy/cost construction with frozen per-node, worst-view quality receipts
on untouched assets, followed by a complete-cost comparison against
meshoptimizer. The existing DAG/ratio, finite cluster-size grid, parent, and one-node
neighborhood controls have now been screened and closed. If the new
construction does not produce a repeatable Pareto improvement, the defensible
SIGGRAPH output is the benchmark and negative-result analysis rather than a
claimed new decoder.

The preregistered `tier=maximum` construction control also failed: only 1/4
matched armchair budgets met the image-quality floor, none met the 5% GPU-pass
cost floor, and none passed both. The highest-budget quality pass was 6.39%
slower than meshoptimizer. This closes tier-only selection; see the [hardware
screen](tools/mmgeo/TIER_MAXIMUM_HARDWARE_SCREEN_20261204.md).

## Verification boundary

The Python selector tests, the Iris Xe/D3D12 hardware screens, and the
prescribed native C++ test all run on this machine. The latest WSL receipt has
**100/101** `test_manymesh` tests passing without a Range URL (one intentional
skip), plus Vulkan
`compute_test` 7/7 and OpenGL 6/7 (the Vulkan-only barrier test is skipped).
An earlier loopback-fixture receipt covered the then-current 98-test suite.
The compute runs use Mesa llvmpipe CPU software rendering,
not hardware-GPU evidence. WSL requires the approved sandbox-external command
path because the ordinary Codex Windows sandbox returns
`Wsl/Service/E_ACCESSDENIED`; the D-drive VHDX remains 90.5 GB. Windows
executables remain intentionally unrun under Smart App Control. See the
[local verification receipt](tools/mmtrain/LOCAL_WORKSTATION_VERIFICATION_20261205.md).

## What the evidence says

- **Face allocation with fixed group interfaces:** on the eight BC-16
  matches, replacing the legacy solver with v1.3 at fixed quotas changed
  PSNR by −0.054 dB [−0.220, +0.051]. Pooling with the interfaces pinned
  gained +1.109 dB. Replaying its quotas with independent solves retained
  +1.043 dB [0.368, 1.868], and left only +0.066 dB [−0.014, +0.123] to
  the global locked solve. The replay was +0.075 dB [−0.258, +0.452]
  against official cluster LOD, with an unresolved FLIP difference. See the
  [boundary controls](tools/mmtrain/BASE_CUT_BC18_RESULT_20261203.md) and
  [quota replay](tools/mmtrain/BASE_CUT_BC19_RESULT_20261203.md).
- **Vendored WASM vertex count:** the old JavaScript wrapper passed the
  float count instead of the vertex count to WASM. The archived grouped
  meshes and scores still reproduce from saved outputs and image bytes.
  Keep results using that worker historical. See the
  [wrapper audit and stock comparison](tools/mmtrain/BASE_CUT_BC16_RESULT_20261203.md).
- **Current clustered LOD control:** correcting the wrapper and matching
  exact stock faces left eight topology-admitted models. Against the
  unmodified meshoptimizer v1.3 demo, grouped minus stock was −0.914 dB
  [−1.452, −0.360] on Iris Xe, with higher FLIP on all eight. Four stock
  cuts failed the original topology contract. The grouped cut failed its
  static quality gate. See the [per-model result](tools/mmtrain/BASE_CUT_BC16_RESULT_20261203.md).
- **Group-size effect after correction:** grouping up to eight nodes
  gained +1.632 dB [1.076, 2.114] over corrected per-node cuts at the
  same face counts on 10 admitted models. FLIP declined. This confirms
  the effect versus per-node simplification under the tested static
  conditions. See the [corrected rerun](tools/mmtrain/BASE_CUT_BC17_RESULT_20261203.md).
- **Simplification domain size:** on 12 reused models, groups of up to
  eight nodes gained +1.903 dB [1.572, 2.258] and reduced LDR-FLIP under
  the same total face budgets as per-node stock. The test recovered 58.7%
  of the dB gap to whole-mesh stock, which still led by 1.341 dB. Larger
  groups change the allowed LOD switches. See the
  [group-size screen and audit](tools/mmtrain/BASE_CUT_BC15_RESULT_20261203.md).
- **Render-scored seam selection:** at equal faces, selection added
  +0.044 dB [+0.017, +0.080] over certified compact on 12 unused views
  per model across 11 reused models. The FLIP interval crossed zero.
  Global meshoptimizer led by 3.241 dB at the same total faces.
  The selector missed the quality gate. See the
  [held-out view result and audit](tools/mmtrain/BASE_CUT_BC14_RESULT_20261203.md).
- **Source occlusion at the same seam count:** the visibility-aware arm
  increased unoccluded contour length by 37.6% across 40 changed pairs.
  On 11 matched models its PSNR difference versus facing-only was
  −0.003 dB [−0.035, +0.032], with the FLIP interval crossing zero.
  Only two models met the frozen coverage threshold. See the
  [visibility result and audits](tools/mmtrain/BASE_CUT_BC13_RESULT_20261203.md).
- **Certified shorter seams:** 11 models passed all output quotas and
  topology checks, removing 180 seam edges from the greedy compact cut.
  The paired difference on Iris Xe was −0.039 dB PSNR [−0.303, +0.164]
  with the FLIP interval crossing zero. One locally feasible model failed
  independent patch composition. See the
  [certified seam result and audit](tools/mmtrain/BASE_CUT_BC12_RESULT_20261203.md).
- **Locked seam placement:** moving balanced patch boundaries before stock
  simplification improved mean PSNR by 0.244 dB [0.039, 0.494] and reduced
  LDR-FLIP with angular weighting versus the original partition. Against
  compact repartitioning the gain was 0.047 dB [−0.021, 0.160], with the
  FLIP interval crossing zero. All 12 reused assets matched every quota.
  Two exact balanced cut probes found shorter feasible interfaces, with
  no new image results for those cuts. See the
  [repartitioning result and audit](tools/mmtrain/BASE_CUT_BC11_RESULT_20261203.md).
- **Collapse ranking at protected vertices:** on 12 matched development
  models, subtracting previously accumulated neighbor-patch error changed
  PSNR by −0.014 dB [−0.035, +0.004]. Ranking by marginal quadric error
  changed PSNR by +0.110 dB [−0.084, +0.262] and lowered LDR-FLIP by
  0.0000236 versus endpoint QEM. Both miss the frozen quality gate.
  Separate patch solves produced different triangles on the Ottoman probe.
  See the [result and independent audit](tools/mmtrain/BASE_CUT_BC10_RESULT_20261203.md).
- **Pair-local face allocation:** on all 12 BC-8 development models, at
  matched total faces, reallocating faces with locked seams added 0.124 dB
  PSNR [0.015, 0.241] with no clear LDR-FLIP gain. With synchronized
  seams it added 0.073 dB [−0.029, 0.198]. Both missed the quality gate.
  Union and compatible stock led the best split by 0.339 and 3.300 dB.
  See the [result and independent audit](tools/mmtrain/BASE_CUT_BC9_RESULT_20261203.md).
- **Synchronized seam collapses at exact quotas:** all 12 admitted
  development models matched the face budgets and passed fixed-block
  topology checks. At 640×360 with 4× MSAA on Iris Xe, the paired result
  against locked endpoint QEM was −0.149 dB PSNR [−0.483, +0.162] and
  +0.000020 LDR-FLIP [−0.000018, +0.000069]. Union and compatible stock
  both scored better. Close this bounded seam prepass.
  See the [result and raw-frame audit](tools/mmtrain/BASE_CUT_BC8_RESULT_20261203.md).
- **Patch compatibility at exact quotas:** the strict BC-6 contract
  admitted no stock meshoptimizer models, although all 683 node quotas
  matched. A separate edge and vertex-link compatibility check admitted
  12/16 on the unchanged inputs. On that subset, stock minus endpoint QEM
  was +0.336 dB PSNR [−0.034, +0.821] with worse LDR-FLIP. Global stock
  still leads by 3.244 dB at the same total faces. See the
  [strict gate](tools/mmtrain/BASE_CUT_BC6_RESULT_20261203.md) and
  [compatibility result](tools/mmtrain/BASE_CUT_BC7_RESULT_20261203.md).
- **Actual hierarchy schedule on Iris Xe:** staged QEM gained 0.543 dB
  on Iceplant and lost 0.562 dB on Ottoman versus direct QEM at matched
  final node quotas. Both trail stock meshoptimizer at the same overall
  face count. Iceplant has one shared native fallback node. Ottoman matched
  every stage and six actual merges. See the
  [BC-5 result](tools/mmtrain/BASE_CUT_BC5_RESULT_20261203.md).
- **Quadric restart on Iris Xe:** a single restart from the halfway mesh
  changed mean PSNR by +0.109 dB [-0.014, +0.261] across the 16 BC-3 models. The
  interval meets the frozen small-effect rule. Both branches met all 683
  final node quotas and the retained arm reproduced the BC-3 OBJ bytes.
  Two complete Linux DAG builds passed the source lineage preflight for
  the next test of actual intermediate cluster constraints.
  See the [BC-4 result](tools/mmtrain/BASE_CUT_BC4_RESULT_20261202.md)
  and [lineage receipt](tools/mmtrain/LINUX_DAG_LINEAGE_PREFLIGHT_20261202.md).
- **Endpoint restriction on Iris Xe:** keeping every output vertex at a source
  position cost quota QEM 0.853 dB PSNR [0.615, 1.100] on all 16 admitted
  models. Every node quota and seam check passed. Endpoint QEM still led
  ManyMesh by 4.636 dB [3.801, 5.540], while trailing meshoptimizer by
  3.226 dB [2.302, 4.167]. See the
  [BC-3 result and audit](tools/mmtrain/BASE_CUT_BC3_RESULT_20261202.md).
- **Node quotas on Iris Xe:** on 16 of the same 21 development models,
  exact per-node quotas cost seam-locked QEM 0.983 dB PSNR [0.549, 1.425].
  The quota-matched QEM output still led ManyMesh by 5.489 dB [4.557, 6.547].
  Two assets lacked unique source ownership evidence and three quota solves
  stalled above target. A post-hoc geometry check found source-vertex
  reuse of 94.74% for ManyMesh and 58.46% for the quota-matched QEM, motivating
  a placement control on the same node quotas.
  See the [BC-2 result and receipts](tools/mmtrain/BASE_CUT_BC2_RESULT_20261202.md).
- **Base cut attribution on Iris Xe:** fixing the archived cluster seams in
  the same global QEM solver cost 1.539 dB PSNR [1.261, 1.849] at equal faces.
  This is an intermediate penalty under the frozen BC-1 gate. The locked
  solver still improved PSNR by 6.159 dB [5.113, 7.228] and reduced LDR-FLIP
  on all 21 reused models relative to the ManyMesh cut. The next control
  needs the original per-node source ownership and face quotas. See the
  [BC-1 result and receipts](tools/mmtrain/BASE_CUT_BC1_RESULT_20261202.md).
- **Static geometry quality:** the frozen 21-model Poly Haven screen used full
  source references, exact 50% face retention, 24 view-distance pairs per
  model, and native/4x-MSAA rendering. ManyMesh trails both QEM and
  meshoptimizer on PSNR, SSIM, LDR-FLIP, and the reported geometry diagnostics.
  The post-hoc LPIPS supplement has the same direction. This is a reused
  development cohort, not confirmation data. See the [protocol and results](tools/mmtrain/POLYHAVEN_QUALITY_SCREEN_20261124.md),
  [LPIPS supplement](tools/mmtrain/POLYHAVEN_LPIPS_SUPPLEMENT_RESULTS_20261125.md),
  and [multiplicity audit](tools/mmtrain/POLYHAVEN_MULTIPLICITY_AUDIT_20261125.md).
- **Antialiasing and moving cuts:** the frozen Filament screen covers eight
  repository assets, 32 frames per asset, and native/TAA/4x-MSAA references.
  TAA improves PSNR/SSIM over native but worsens LDR-FLIP. Across all frames,
  4x MSAA exceeds TAA by 1.019 dB PSNR and improves FLIP by 0.000997, while
  SSIM is 0.000527 lower. Near cut changes, only four assets contribute and the
  MSAA PSNR interval includes zero. This used Vulkan llvmpipe CPU software,
  reused development fixtures, and no equal-time measurement. See the
  [protocol](tools/mmtrain/FILAMENT_MULTI_ASSET_AA_SCREEN_PROTOCOL_20261127.md),
  [per-model report](tools/mmtrain/FILAMENT_MULTI_ASSET_AA_SCREEN_20261127.md),
  [static receipt](tools/mmtrain/FILAMENT_MULTI_ASSET_AA_SCREEN_20261127.json),
  [lossless-video validation](tools/mmtrain/FILAMENT_MULTI_ASSET_AA_VIDEO_VALIDATION_20261127.json),
  and [CGVQM-5 receipt](tools/mmtrain/FILAMENT_MULTI_ASSET_AA_CGVQM_20261127.json).
- **Geometry versus image reconstruction at equal GPU time:** the earlier
  post-hoc 720p Iris Xe/D3D12 analysis found a 6/7-view edge-cluster2+4x-MSAA
  signal within 5% GPU pass time, but its capture wrapper and renderer-ready
  source PLYs are missing. A new frozen local capture used nine topology-screened
  assets across three scenes and nine views. Cluster2+4x-MSAA ran at a median
  0.2485x the full-source 4x-MSAA GPU time, leaving zero source-AA/upscaler
  pairs in the frozen 5% time tolerance time band. A separately frozen whole-instance mix
  screen then found seven matched views for the 10% target, with five passing
  all image-metric margins in two layouts. Only two views matched full-source
  4x MSAA; both passed PSNR/SSIM non-regression limits but missed the frozen
  FLIP-improvement threshold. Seven views were too fast for equal-time quality
  decisions. All five primary-screen passes were against native or
  half-resolution cubic. A post-hoc check of the same capture found no
  equal-time pairs against QEM or meshoptimizer: the mix took median 2.75x and
  2.72x their GPU-pass time, respectively. Equal-time quality is unavailable,
  so the 10% mix is closed for this setup. The 20% variant matched one layout
  only, and 30% had no matches. These are reused assets, flat-grayscale,
  offscreen Iris Xe GPU-pass results, not a method win or mobile evidence. See
  the [instance-mix result](tools/mmtrain/EQUAL_GPU_TIME_INSTANCE_MIX_VS_AA_RESULT_20261128.md),
  [frozen mix protocol](tools/mmtrain/EQUAL_GPU_TIME_INSTANCE_MIX_VS_AA_PROSPECTIVE_20261128.md),
  [cluster2 result](tools/mmtrain/EQUAL_GPU_TIME_CLUSTER2_VS_AA_RESULT_20261128.md),
  [reconstruction preflight](tools/mmtrain/EQUAL_GPU_BUDGET_GEOMETRY_VS_AA_RECONSTRUCTION_PREFLIGHT_20261128.md),
  [replay audit](tools/mmtrain/EQUAL_GPU_BUDGET_GEOMETRY_VS_AA_REPLAY_PREFLIGHT_20261128.md),
  [original post-hoc report](tools/mmtrain/EQUAL_GPU_BUDGET_GEOMETRY_VS_AA_20261127.md), and
  [per-pair result](tools/mmtrain/EQUAL_GPU_BUDGET_GEOMETRY_VS_AA_20261127_RESULT.json).
- **Silhouette attribution:** across the 21-model development cohort, the
  median native contour XOR covers 0.171% of pixels; its group-mean share of
  squared grayscale error is 31.0%, falling to 16.3% with 4x MSAA. This is a
  geometric diagnostic, not a perceptual metric or evidence that silhouette
  optimization will beat the controls. See the [analysis](tools/mmtrain/POLYHAVEN_SILHOUETTE_ATTRIBUTION_20261125.md)
  and [reference audit](tools/mmtrain/MONKEY_SOURCE_REFERENCE_DIAGNOSTIC_20261125.md).
- **Silhouette attribution after FSR1:** a hash-verified, post-hoc reanalysis of
  the same 21-model Iris Xe cohort found only 0.66% of ManyMesh's FSR1 squared
  linear-luminance error inside binary contour XOR (95% source-group interval
  0.33%–1.18%); QEM and meshoptimizer were similar at 0.57% and 0.56%. The
  thresholded XOR area increased under FSR1 while its error share fell. This
  contradicts contour dominance for this operator/setup and does not establish
  perceptual harmlessness or an optimization gain. See the [protocol and result](tools/mmtrain/FILAMENT_FSR1_SILHOUETTE_ATTRIBUTION_IRIS_XE_RESULT_20261129.md)
  and [per-view receipt](tools/mmtrain/filament_fsr1_silhouette_attribution_iris_xe_20261129.json).
- **Where FSR1 error remains:** a four-region follow-up found 99.34% of
  ManyMesh's FSR1 linear-luminance error on pixels classified as foreground in
  both source and candidate (95% source-group interval 98.81%–99.66%); shared
  background contributed 0.005%. This rules against a background halo as the
  main explanation, but does not distinguish depth/position from normal/shading
  error. See the [protocol and result](tools/mmtrain/FILAMENT_FSR1_ERROR_REGION_ATTRIBUTION_IRIS_XE_RESULT_20261129.md)
  and [per-view receipt](tools/mmtrain/filament_fsr1_error_region_attribution_iris_xe_20261129.json).
- **Depth versus shading-normal cause inside shared foreground:** a hash-verified
  diagnostic paired the same 21-model Iris Xe color residuals with same-camera
  buffers encoding radial view depth and the octahedral shading normal. Under
  full-resolution 4x MSAA the squared linear-luminance residual tracked
  shading-normal error far more than depth error: ManyMesh rho 0.725 versus 0.234
  (95% source-group intervals [0.669, 0.759] and [0.200, 0.273]); QEM and
  meshoptimizer showed the same ordering, and it held in 21 of 21 assets for all
  three geometries. Under half-resolution 4x MSAA plus FSR1 both correlations
  collapsed to near zero or slightly negative (ManyMesh depth -0.104, normal
  -0.081 with an interval spanning zero) while absolute depth and normal errors
  grew, so per-pixel geometry error weakly predicts final image error after the
  operator. This is descriptive correlation on a reused cohort with an unlit
  diagnostic buffer, not causal attribution, a quality metric, or a method. The
  constant-0.5 calibration gate was re-derived and passed. See the
  [protocol and result](tools/mmtrain/FILAMENT_FSR1_GEOMETRY_BUFFER_ATTRIBUTION_IRIS_XE_RESULT_20261129.md),
  [per-view receipt](tools/mmtrain/filament_fsr1_geometry_buffer_attribution_iris_xe_20261129.json),
  and [calibration record](tools/mmtrain/filament_fsr1_geometry_buffer_calibration_20261129.json).
- **The FSR1 comparison metric measures the upscaler, not the LOD:** a frozen
  exact decomposition on the same 21-model cohort separated the operator floor
  (`FSR1(full detail)` against the full-resolution reference) from the
  LOD-induced term (`candidate` against `FSR1(full detail)`). The floor is 22x to
  406x the LOD term (median 113x; 21 of 21 assets above 10x).
  Against an operator-consistent reference the operator keeps
  68%-91% of the native cross-method magnitude, keeps the native sign in 19-21 of
  21 asset-level pair checks, and reproduces the full 3-way order in 18 of 21
  assets, where the standard metric matches that order in only 5 of 21. The
  previously reported +3.989 dB interaction correlates 0.9999 with the negation
  of the native delta, so it is not an operator benefit; the operator removes the
  penalty by removing sensitivity. The apparent LOD term is also anti-aligned
  with the floor, so ~50% of views score a 50%-face mesh above the full-detail
  source itself. This closes the reading that the operator destroys LOD signal,
  and it means the closed FSR-aware optimizers were descending an objective whose
  LOD component is small and negatively signed. It does not establish a method,
  and it does not rescue any closed configuration. See the
  [protocol](tools/mmtrain/OPERATOR_FLOOR_DECOMPOSITION_PROTOCOL_20261201.md),
  [result](tools/mmtrain/OPERATOR_FLOOR_DECOMPOSITION_RESULT_20261201.md), and
  [per-view receipt](tools/mmtrain/operator_floor_decomposition_20261201.json).
- **Contour-priority QEM:** a frozen 18-model validation at exact per-asset
  face budgets passed all topology and boundary checks, but failed its primary
  LDR-FLIP gate. Mean contour-minus-QEM FLIP was +0.00002790 (95% source-family
  interval [-0.00000915, +0.00007072]); PSNR rose +0.079 dB but its interval
  crossed zero. Close this `lambda=1` configuration. The 18 assets were already
  used in the earlier baseline study, so this is development validation, not
  independent confirmation; it also used a CPU flat-shaded proxy without
  hardware MSAA or meshoptimizer. See the [result](tools/mmtrain/CONTOUR_PRIORITY_QEM_POLYHAVEN_18_VALIDATION_RESULT_20261128.md),
  [frozen protocol](tools/mmtrain/CONTOUR_PRIORITY_QEM_POLYHAVEN_18_VALIDATION_PROTOCOL_20261128.md),
  and [machine-readable receipt](tools/mmtrain/contour_priority_qem_polyhaven_18_validation_RESULT_20261128.json).
- **Xe-LP GPU-pass cost predictor:** a hash-checked, 72-observation D3D12
  screen-cell feature screen on three reused layouts failed its predeclared
  gate. Adding 16-pixel projected triangle-AABB cell fan-out did not change
  held-out H4-style relative MAE (17.65%); its fitted coefficient was zero.
  The simpler draw-plus-triangle model was lower at 16.40%. Cell fan-out was
  nearly collinear with triangle count in this cohort, so close this feature on
  this dataset. This is not a physical tile-counter, mobile, full-frame, or
  generalization result. See the [protocol and result](tools/mmtrain/XELP_TILE_COST_MODEL_PREFLIGHT_20261128.md),
  [scoring script](tools/mmtrain/analyze_xelp_tile_cost_model.py), and ignored
  local [raw receipt](out/xelp-tile-cost-model-20261128/result.json).

## Tested method routes

### FSR-conditioned geometry ranking: interaction reproduced, optimizer gate closed

On the reused 21-model cohort, moving exact-face ManyMesh/QEM/meshoptimizer
renders from full-resolution 4x MSAA to half-resolution 4x MSAA plus Filament
FSR1 EASU+RCAS changed the relative ranking. At 640x360, ManyMesh's PSNR
interaction was +4.014 dB against QEM and +6.868 dB against meshoptimizer
(95% source-group intervals exclude zero); its FSR PSNR was near-tied with
both controls and LDR-FLIP was lower, while SSIM and silhouette results were
mixed. **The operator-floor decomposition now shows this interaction is the
negation of the native ranking, not an operator benefit:** the FSR cross-method
delta is 65-131x smaller than the native delta, and at least 97.9% of the
standard MSE is the upscaler's own error (median 99.99%). Read the interaction
below as "the operator removed the native penalty", not as "FSR favours
ManyMesh". This motivated a distinct FSR-aware hierarchy optimization. Its
initial
CPU-gradient probe failed. A later midpoint-secant study reported passing
derivative gates, but a serialized-geometry audit found 45 of 384 signed
perturbations below the required normal-ratio floor; those derivative gates no
longer certify geometry-qualified samples. The one-step optimizer then stopped before
held-out scoring because two exact-face controls had no legal
training-loss-decreasing step in its frozen four-scale search. A geometry-only
step-boundary follow-up found safe scales at which the 5,290-face meshoptimizer
control and 7,934-face QEM control also descend, but the 2,286-face
meshoptimizer control still regressed at all three tested scales. The comparison
therefore remains stopped before held-out scoring. This training-only result is
from the same now-ineligible direction receipt and is retained as an exploratory
trace only; it is not valid comparative evidence. The captures used Vulkan
llvmpipe software rendering and measured image quality only. They establish no
GPU timing, mobile performance, equal-frame-time, or held-out generalization.
See the [feasible-step diagnostic](tools/mmtrain/FILAMENT_FSR1_FEASIBLE_STEP_DIAGNOSTIC_20261128_RESULT.md)
and its [frozen protocol](tools/mmtrain/FILAMENT_FSR1_FEASIBLE_STEP_DIAGNOSTIC_20261128_PROTOCOL.md).
See the [serialized-geometry correction](tools/mmtrain/FSR1_SERIALIZED_GEOMETRY_AUDIT_20261128_RESULT.md).
The replacement equal-budget random-direction screen passed its six-arm
training-loss gate using 16 serialized-valid direction pairs per arm and one
shared MMLG direction. On four held-out views of the same asset, the 5,290- and
7,934-face comparisons improved against their exact-face controls, but the
2,286-face cut regressed by 0.002571 SSIM and missed the all-budget gate. Close
this direct-search configuration; this is one reused asset rendered by
Vulkan llvmpipe, not generalization or hardware/mobile evidence. See the
[frozen protocol](tools/mmtrain/FILAMENT_FSR1_RANDOM_FEASIBLE_SEARCH_20261128_PROTOCOL_V3.md),
[held-out continuation](tools/mmtrain/FILAMENT_FSR1_RANDOM_FEASIBLE_SEARCH_20261128_HELDOUT_CONTINUATION_PROTOCOL.md),
and [result](tools/mmtrain/FILAMENT_FSR1_RANDOM_FEASIBLE_SEARCH_20261128_RESULT.md).
A training-only reanalysis found seven of 32 shared candidates descend on all
three cuts; the frozen choice was already the minimax candidate. This does not
change the held-out failure. See the [diagnostic](tools/mmtrain/FILAMENT_FSR1_SHARED_DIRECTION_FEASIBILITY_20261128_RESULT.md).
DiffSimp (arXiv:2611.31018v1) already establishes differentiable simplification
and deployed-mesh image optimization; any claim must isolate the extra value of
ManyMesh's shared DAG and locked boundaries. See the updated
[prior-art screen](docs/manymesh/siggraph-prior-art-screen-20261123.md).
See the [640x360 result and limits](tools/mmtrain/FILAMENT_FSR1_GEOMETRY_RANKING_640X360_RESULT_20261128.md),
[source-recorded 640x360 replay](tools/mmtrain/FILAMENT_FSR1_GEOMETRY_RANKING_640X360_REPLAY_20261128.md),
[frozen follow-up protocol](tools/mmtrain/FILAMENT_FSR1_GEOMETRY_RANKING_640X360_FOLLOWUP_PROTOCOL_20261128.md),
and [320x180 preflight result](tools/mmtrain/FILAMENT_FSR1_GEOMETRY_RANKING_PREFLIGHT_RESULT_20261128.md).
The local build/test outcome is in the
[latest workstation verification](tools/mmtrain/LOCAL_WORKSTATION_VERIFICATION_20261129.md).

The preregistered 640x360 operator-interaction screen has now also been
replicated on the local Iris Xe through OpenGL/D3D12, using the same 21 reused
models, source references, and view schedule. Its PSNR interaction was +3.989
dB against QEM and +6.849 dB against meshoptimizer, with both 95% source-group
intervals above zero. Under FSR, PSNR remained near-tied; FLIP favored ManyMesh,
SSIM was lower, and silhouette XOR was mixed. This is desktop image-quality
evidence only; it does not show that an optimizer can exploit the interaction.
The operator-floor decomposition later showed that interaction is the negation
of the native delta, not an operator advantage: 97.9%-99.99% of the standard
post-FSR MSE is the upscaler's own error, and the native cross-method gap is
retained at 68%-91% only against an operator-consistent reference. So the
reversal is real but carries no usable geometry signal under this metric.
See the [frozen protocol](tools/mmtrain/FILAMENT_FSR1_IRIS_XE_REPLICATION_PROTOCOL_20261129.md),
[result](tools/mmtrain/FILAMENT_FSR1_IRIS_XE_REPLICATION_RESULT_20261129.md),
[score receipt](tools/mmtrain/filament_fsr1_iris_xe_20261129.json), and
[independent PSNR/hash audit](tools/mmtrain/filament_fsr1_iris_xe_20261129_AUDIT.json).

The current-workspace Debug renderer also screened one smaller cluster
partition on Monkey at an exact 7,872-face budget. Across eight fixed views,
64/64 clusters lost 0.0731 dB mean PSNR and worsened mean LDR-FLIP by 0.0001126
against the default 128/128 partition. Close this cluster-size-only setting;
this single reused asset does not test or reject a different FSR-aware
construction objective. Vulkan selected llvmpipe CPU software rendering. See
the [frozen protocol](tools/mmtrain/FILAMENT_FSR1_CLUSTER_PARTITION_SCREEN_20261129_PROTOCOL.md),
[result](tools/mmtrain/FILAMENT_FSR1_CLUSTER_PARTITION_SCREEN_20261129_RESULT.md),
[capture manifest](tools/mmtrain/filament_fsr1_cluster_partition_screen_capture_20261129.json),
and [per-view score receipt](tools/mmtrain/filament_fsr1_cluster_partition_screen_20261129.json).

A separate frozen upper-bound screen selected among equal-face legal DAG swaps
using their actual FSR1 outputs on four reused assets and 32 views. The
per-view oracle improved PSNR over the geometry-ranked choice by only +0.00304
dB on average (four-asset bootstrap 95% CI [+0.00062, +0.00613]), far below
the preregistered +0.25 dB margin. FLIP improved by 0.00001431, but the
practical PSNR gate failed; close this local-swap-ranking configuration. It is
not a deployable method, strong-baseline comparison, or independent result.
Candidate construction took about 31 minutes and CPU-software image capture
11 minutes. See the [frozen protocol](tools/mmtrain/FILAMENT_FSR1_DAG_SWAP_ORACLE_PROTOCOL_20261129.md)
and [result with per-asset metrics](tools/mmtrain/FILAMENT_FSR1_DAG_SWAP_ORACLE_RESULT_20261129.md).

The CPU transcription of Filament's mobile EASU+RCAS forward operator passed
its 12-view primal replay (mean RMSE 0.002195, mean correlation 0.995009).
However, a 32-direction screen chaining its image gradient with actual
renderer input finite differences failed: rho 0.059, bootstrap lower bound
-0.356, and sign agreement 46.9%. No geometry optimizer was scored. The screen
used Vulkan llvmpipe and 8-bit standalone input captures; see the
[protocol](tools/mmtrain/FILAMENT_FSR1_MOBILE_CPU_FORWARD_PREFLIGHT_20261128_PROTOCOL.md),
[forward result](tools/mmtrain/FILAMENT_FSR1_MOBILE_CPU_FORWARD_POSTPROCESSED_20261128.md),
[derivative report](tools/mmtrain/FILAMENT_FSR1_GEOMETRY_DIRECTION_GRADIENT_20261128.md),
and [score receipt](tools/mmtrain/filament_fsr1_geometry_direction_gradient_20261128_v2_corrected.json).

A post-hoc midpoint-gradient diagnostic on those same 32 directions raised
Spearman rho to 0.738 and sign agreement to 65.6%. A fresh preregistered
32-direction confirmation passed (rho 0.788, bootstrap lower bound 0.548, sign
agreement 78.1%); all 1,536 captured images and camera poses passed the hash
audit. This validates only directional derivative prediction on one
software-rendered asset. No geometry was optimized and no image-quality gain
was measured. See the [exploratory report](tools/mmtrain/FILAMENT_FSR1_SECANT_ADJOINT_DIAGNOSTIC_20261128.md),
[confirmation result](tools/mmtrain/FILAMENT_FSR1_SECANT_ADJOINT_CONFIRMATION_20261128_RESULT.md),
and [machine-readable audit](tools/mmtrain/filament_fsr1_secant_adjoint_confirmation_20261128_IMAGES.json).

The estimator also passed on a legal 5,290-face MMLG cut with all 1,109
inter-cluster boundary vertices fixed: rho 0.995, bootstrap lower bound 0.975,
and 32/32 signs. The independent audit verified 1,572 images and camera
manifests plus all 64 perturbed OBJ files, including exact boundary positions
and face indices. This still validates only directional derivatives; no DAG
positions were optimized. See the
[DAG-cut protocol](tools/mmtrain/FILAMENT_FSR1_DAG_INTERIOR_ADJOINT_PROTOCOL_20261128.md),
[result](tools/mmtrain/FILAMENT_FSR1_DAG_INTERIOR_ADJOINT_20261128_RESULT.md),
and [audit](tools/mmtrain/filament_fsr1_dag_interior_adjoint_20261128_IMAGES.json).

The original midpoint-estimator transfer screen on reused `crystalline_iceplant`
data reported rho 0.805, bootstrap lower bound 0.517, and 31/32 sign agreement.
A later audit found that its signed OBJ variants dropped the base mesh's
per-face normals, UVs, and material reference, so those original statistics are
invalid for the actual base rendering input. A corrected five-arm gate has
since passed four arms and failed the Poly Haven QEM control, stopping before
optimizer updates. See the
[result](tools/mmtrain/FILAMENT_FSR1_CROSS_ASSET_ADJOINT_20261128_RESULT.md),
[corrected gate](tools/mmtrain/FILAMENT_FSR1_ATTRIBUTE_PRESERVING_DIRECTION_GATE_RESULT_20261129.md),
[protocol](tools/mmtrain/FILAMENT_FSR1_CROSS_ASSET_ADJOINT_20261128_PROTOCOL.md),
the [attribute audit](tools/mmtrain/FILAMENT_FSR1_OBJ_ATTRIBUTE_PRESERVATION_AUDIT_20261128.md),
and [receipt](tools/mmtrain/filament_fsr1_cross_asset_adjoint_20261128.json).

The five-arm geometry preflight passed after reserializing the original OBJ
attributes and recomputing per-face normals. Fresh source/base FSR1 parity then
passed for all five arms. The corrected 32-direction derivative gate passed
four arms, but failed the Poly Haven QEM control (rho 0.295, bootstrap lower
bound -0.109, sign agreement 50%). The frozen all-arm rule therefore stops
before constructing an optimizer update. This is not an image-quality result;
no candidate PSNR, SSIM, FLIP, silhouette, or held-out scores were measured.
See the [corrected gate result](tools/mmtrain/FILAMENT_FSR1_ATTRIBUTE_PRESERVING_DIRECTION_GATE_RESULT_20261129.md),
[protocol](tools/mmtrain/FILAMENT_FSR1_ATTRIBUTE_PRESERVING_DIRECTION_GATE_PROTOCOL_20261129.md),
[independent audit](tools/mmtrain/filament_fsr1_attribute_preserving_direction_gate_AUDIT_20261129.json),
[fresh base parity](tools/mmtrain/filament_fsr1_attribute_preserving_base_capture_20261129.json),
and [geometry receipt](tools/mmtrain/filament_fsr1_attribute_preserving_preflight_20261128_V2.json).
The earlier optimizer training table remains historical; its Poly Haven losses
used the attribute-dropping writer and are invalid for geometry conclusions.

A frozen sub-LSB dither diagnostic on the failed Poly Haven QEM arm is complete.
Across 32 directions and training views 0-7, mean dithered gradients raised
Spearman rho only from 0.295 to 0.341; the direction-bootstrap 95% lower bound
was -0.032, sign agreement stayed at 50%, and the paired rho-difference lower
bound was -0.054. The eight-gradient cost ratio was 6.58x and passed its cost
limit, but all fidelity and improvement conditions failed. Close this dither
configuration; do not proceed to an optimizer update or quality scoring. This
is derivative-only CPU evidence on one reused asset, not a geometry-quality
result. See the [frozen protocol](tools/mmtrain/FILAMENT_FSR1_QEM_DITHERED_GRADIENT_DIAGNOSTIC_20261129_PROTOCOL.md),
[result](tools/mmtrain/FILAMENT_FSR1_QEM_DITHERED_GRADIENT_DIAGNOSTIC_20261129_RESULT.md),
[machine receipt](tools/mmtrain/filament_fsr1_qem_dithered_gradient_diagnostic_20261129.json),
and [independent audit](tools/mmtrain/filament_fsr1_qem_dithered_gradient_diagnostic_AUDIT_20261129.json).

A frozen three-cut secant-optimizer screen then reported passing directional
gates on the 2,286-, 5,290-, and 7,934-face DAG cuts, each exact-face control,
and the pooled DAG score. A later serialized-geometry audit found 45 of the
384 signed probes below the required face-normal floor; treat those gates as
exploratory, not geometry-qualified. The optimizer also stopped before held-
out scoring because the 2,286-face meshoptimizer control had no
training-loss decrease at its legal steps, and the 5,290-face control violated
the normal-ratio floor at all four steps. The shared DAG found a legal 1/4
training step, but the pre-registered rule therefore stopped before held-out
quality scoring. An independent structural audit confirmed unchanged face
lists/boundaries and exactly fixed union-locked positions. This is an
incomplete comparative result and no quality win. A follow-up expanded the
geometry-only line search to each arm's maximum normal-safe scalar, then tested
that scalar and its half and quarter on the same eight training views. Shared
MMLG and two controls reduced training loss, but the 2,286-face meshoptimizer
control did not. This separate diagnostic still does not authorize held-out
scoring. See the [diagnostic result](tools/mmtrain/FILAMENT_FSR1_FEASIBLE_STEP_DIAGNOSTIC_20261128_RESULT.md),
[frozen protocol](tools/mmtrain/FILAMENT_FSR1_FEASIBLE_STEP_DIAGNOSTIC_20261128_PROTOCOL.md),
and raw local receipt under `out/fsr1-feasible-step-diagnostic-20261128/`.
See the
[protocol](tools/mmtrain/FILAMENT_FSR1_MULTICUT_SECANT_OPTIMIZER_20261128_PROTOCOL.md),
[result](tools/mmtrain/FILAMENT_FSR1_MULTICUT_SECANT_OPTIMIZER_20261128_RESULT.md),
[derivative receipt](tools/mmtrain/filament_fsr1_multicut_secant_optimizer_20261128_DERIVATIVES.json),
and [candidate audit](tools/mmtrain/filament_fsr1_multicut_secant_optimizer_20261128_CANDIDATE_AUDIT_FINAL.json).

The CPU and local Iris Xe experiments have tested fixed-topology image fitting,
cluster-boundary fitting, silhouette weighting, learned residual decoders,
budgeted refinement, and temporal-AA controls. Their detailed protocols,
negative outcomes, and remaining questions are indexed in the
[experiment gate](MANYMESH_NEXT_EXPERIMENT_GATE.md) and
[dated history](MANYMESH_HISTORY.md). These failures close their tested
configurations; they do not establish that every constrained hierarchy
objective is impossible. The 30-model confirmation pool remains unscored
because no current candidate clears a development gate. A contiguous
region-blocked camera split with a 15-degree guard band is now frozen, but it
does not enable scoring by itself. See the [camera manifest](tools/mmtrain/POLYHAVEN_REGION_BLOCKED_VIEWS_20261128.md)
and [reserved-pool protocol](tools/mmtrain/POLYHAVEN_CONFIRMATION_PROTOCOL_20261125.md).

The shader-matched differentiable path passed its primal and 32-direction
gradient development gates. The follow-up shared-DAG screen then passed 144
raw CPU-to-Iris-Xe image-parity pairs, but failed held-out image quality at
every tested face budget against equally fitted controls: −2.13 to −5.31 dB
pooled sRGB PSNR, lower SSIM, and worse FLIP. All geometry constraints passed;
the quality gate did not. Close this single-asset fitting configuration and
do not send it to the confirmation pool. This is not evidence that all
hierarchy-aware objectives fail. See the [DAG screen report](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_DAG_20261127.md),
[per-view result](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_DAG_RESULT_20261127.json),
[gradient report](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_GRADIENT_20261127.md),
and [earlier renderer diagnostics](tools/mmtrain/CPU_MSAA_SURROGATE_FIDELITY_20261127.md).

A pre-registered follow-up fit the same shared DAG and exact-face controls at
640×640 with the source-matched MSAA target to diagnose the earlier 96×96
training scale. Parity and geometry constraints passed, but all three DAG
budgets again lost to equally fitted controls: −6.60, −5.04, and −1.70 dB PSNR;
LDR-FLIP worsened at every budget. Close this full-resolution configuration.
This does not establish a general failure of image-driven mesh fitting. See
the [report](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_DAG_FULLRES_20261127.md),
[frozen protocol](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_DAG_FULLRES_PROTOCOL_20261127.md),
and [per-view result](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_DAG_FULLRES_RESULT_20261127.json).

A separate upper-bound diagnostic gave each cut its own fitted positions to
test whether cross-level sharing caused the gap. It improved raw DAG PSNR by
0.44–2.12 dB, but still lost to same-face fitted controls by 1.76–7.00 dB and
worsened FLIP at all budgets. Shared MMLG vertex positions diverged by up to
0.00622, so the result is not a consistent DAG. Close this fit family on the
tested geometry. See the [report](tools/mmtrain/CPU_MSAA_SURROGATE_DAG_INDEPENDENT_CUT_20261127.md),
[protocol](tools/mmtrain/CPU_MSAA_SURROGATE_DAG_INDEPENDENT_CUT_PROTOCOL_20261127.md),
and [per-view result](tools/mmtrain/CPU_MSAA_SURROGATE_DAG_INDEPENDENT_CUT_RESULT_20261127.json).

The follow-up fixed-topology optimizer pilot accepted eight constrained updates
and reduced D3D12 training-view MSE by 15.1%, but mean held-out MSE regressed by
0.531%; one held-out view regressed by 6.188%. It failed the frozen gate and
does not advance. This is one meshoptimizer control, one reused asset, a flat
grayscale shader, and two correlated held-out views—not a ManyMesh hierarchy
or full-color perceptual result. See the
[protocol and per-view report](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_OPTIMIZER_20261127.md),
[score receipt](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_OPTIMIZER_SCORE_20261127.json),
and [D3D12 measurements](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_OPTIMIZER_D3D12_20261127.json).

The previously unexecuted filtered-boundary dynamic prototype now runs in WSL
on four procedural strips. Cumulative spectral residual scoring lowered
synthetic filtered SSE by 7.74% versus cumulative displacement scoring and
6.86% versus a local-only spectral score, but its CPU update p95 was 24.74 ms.
This does not use real mesh topology, strong simplification controls, or a
production renderer, so it is only a bookkeeping/feasibility signal. See the
[diagnostic and limits](tools/mmgeo/FILTERED_BOUNDARY_DYNAMIC_DIAGNOSTIC_20261129.md)
and [raw receipt](tools/mmgeo/filtered_boundary_dynamic_diagnostic_20261129.json).

A frozen one-asset follow-up captured 21,314 initially legal Corner collapses
on the reused `crystalline_iceplant` mesh. All 16 sampled candidates passed
face-count, topology, and boundary checks, but the proxy-fidelity gate did not
pass: two of three views had zero silhouette-error variation, while the third
showed only three unique error values. The spectral proxy and ordinary
Corner-priority choice both matched the zero-SSE sampled oracle. This does not
establish useful general-mesh ranking or a quality gain. See the [protocol](tools/mmgeo/FILTERED_BOUNDARY_REAL_CANDIDATE_SCREEN_PROTOCOL_20261129.md),
[result](tools/mmgeo/FILTERED_BOUNDARY_REAL_CANDIDATE_SCREEN_RESULT_20261129.md),
and [raw per-candidate metrics](out/filtered-boundary-real-pool-preflight-20261129/analysis.json).

An additional pre-frozen geometry-only contour-impact sample was selected
from the same 21,314-candidate pool to address the previous sample's lack of
silhouette variation. Fourteen of 16 candidates passed topology/boundary
checks, but the exact filtered silhouette SSE remained constant in two of
three views; the third had only three unique values. The proxy and ordinary
Corner priority both reached zero sampled SSE, so the per-view ranking gate
failed. Close this proxy configuration on this mesh and view set; no full-image
quality or simplification benefit was demonstrated. See the [frozen protocol](tools/mmgeo/FILTERED_BOUNDARY_CONTOUR_IMPACT_SCREEN_PROTOCOL_20261129.md),
[result](tools/mmgeo/FILTERED_BOUNDARY_CONTOUR_IMPACT_SCREEN_RESULT_20261129.md),
and local raw receipts under `out/filtered-boundary-real-pool-preflight-20261129/`.

A frozen transfer screen then applied the same geometry-only contour-impact
sampler to 18 pinned CC0 development models. All 18 retained at least 12/16
topology-eligible collapses. Only four models had two or more informative
views (10 of 54 views total); on those 10 views the 16-frequency proxy exactly
matched the sampled silhouette-error oracle (rho 1.0, regret 0%). The overall
gate failed because it required at least 12 informative models. This is not a
full-image quality result and shows the current sampler lacks broad useful
signal. Close this proxy/sampler configuration; do not score the confirmation
pool or generate further sampler variants on these 18 models. See the
[protocol](tools/mmgeo/FILTERED_BOUNDARY_TRANSFER_SCREEN_PROTOCOL_20261129.md),
[result](tools/mmgeo/FILTERED_BOUNDARY_TRANSFER_SCREEN_RESULT_20261129.md),
and local [preflight](out/filtered-boundary-transfer-20261129/preflight.json)
and [score receipt](out/filtered-boundary-transfer-20261129/transfer_result.json).
The compact receipts omit explicit Python version fields; those versions were
verified after scoring in the [execution amendment](tools/mmgeo/FILTERED_BOUNDARY_TRANSFER_SCREEN_EXECUTION_AMENDMENT_20261129.md).

A frozen final-AA comparison replaced one Shapes group-2 parent with an
already-audited same-child group-8 alternative, preserving the 40,550-face
budget and cut boundary. Against the original 73,728-face source reference,
the two variants produced byte-identical FSR1 EASU+RCAS images at all eight
views; all paired PSNR, SSIM, LDR-FLIP, and silhouette-XOR deltas were zero.
The +0.25 dB / 6-of-8-view gate failed. Full-resolution 4x-MSAA images matched
in seven of eight views, with a -0.001008 dB difference in the remaining view.
This closes this parent pair only; it is one reused asset rendered by Vulkan
llvmpipe software and supplies no hardware, mobile, or generalization evidence.
See the [frozen protocol](tools/mmgeo/FSR1_SHARED_PARENT_ALTERNATIVE_SCREEN_PROTOCOL_20261129.md)
and [result](tools/mmgeo/FSR1_SHARED_PARENT_ALTERNATIVE_SCREEN_RESULT_20261129.md),
including its [execution provenance amendment](tools/mmgeo/FSR1_SHARED_PARENT_ALTERNATIVE_SCREEN_EXECUTION_AMENDMENT_20261129.md).

The four-asset FSR1 single-swap oracle found only +0.003041 dB mean PSNR over
the geometry-ranked choice, far below its +0.25 dB practical gate. A frozen
joint-swap follow-up then used an image-reference oracle over 16 legal
composites per view, with up to two DAG splits and merges. It added only
0.003066 dB over the single-swap oracle (95% asset-bootstrap interval
[-0.002763, +0.011443] dB); the union oracle added +0.004551 dB. Close both
sampled candidate families. These are unattainable upper bounds, not a selector
or novelty claim. See the [joint-swap protocol](tools/mmtrain/FILAMENT_FSR1_DAG_COMPOSITE_ORACLE_PROTOCOL_20261129.md),
[result](tools/mmtrain/FILAMENT_FSR1_DAG_COMPOSITE_ORACLE_RESULT_20261129.md),
and [independent audit](tools/mmtrain/filament_fsr1_dag_composite_oracle_AUDIT_20261129.json).

The CPU full-RGB image-fit route has also been audited against stronger
same-face QEM and meshoptimizer fits on its two reused Khronos assets. The
QEM-only results were mixed across assets, and the QEM-initialized fit lost to
the meshoptimizer-initialized fit on the shoe by 5.421 dB PSNR. Close these
tested fit configurations; the reserved confirmation pool remains unscored.
See the [four-arm result](tools/mmtrain/PROJECTIVE_RGB_QEM_INITIALIZED_FIT_DEV_20261127.md).

## Local verification

On this laptop, the current D-drive WSL2 command run passed **100/101**
`test_manymesh` tests without a Range URL; the optional transport case is
intentionally skipped. An earlier local-fixture receipt passed 98/98 for the
then-current 98-test suite. The fixture result is transport/cache verification only, not a network
performance or mobile result.
Earlier runs passed `test_utils` 336/336, Vulkan `compute_test` 7/7, and
OpenGL `compute_test` 6/7 (the Vulkan-only graphics interop case skipped).
Both compute runs used CPU llvmpipe, so they are not hardware GPU evidence.
The full desktop Debug build completed at parallelism 2. The Iris Xe OpenGL
route still skips all seven compute tests because it exposes only Filament
feature level 1. Hardware GPU compute and mobile performance are unverified.
Native Windows launch of unsigned tests remains blocked by Smart App Control.
See the [latest CPU suite record](tools/mmtrain/LOCAL_WORKSTATION_VERIFICATION_20261205.md),
[previous loopback record](tools/mmtrain/LOCAL_WORKSTATION_VERIFICATION_20261203.md),
[compute record](tools/mmtrain/LOCAL_WORKSTATION_VERIFICATION_20261126.md),
and [desktop build record](tools/mmtrain/LOCAL_WORKSTATION_VERIFICATION_20261129.md).

## Next evidence gate

Do not change the public renderer API or `.mmb` format for a research candidate
until it beats matched-face QEM and meshoptimizer under PSNR, SSIM, and
LDR-FLIP, while passing topology and boundary checks. Any surviving method
must then be frozen and tested on independently licensed, category-balanced
assets, with views held together by asset and uncertainty resampled by asset
or source family. A mobile or cost claim also needs measured equal-complete-
frame-time baselines on real graphics hardware. Metric-only gains do not
establish user preference.

## Research index

[SIGGRAPH 2027 direction](SIGGRAPH_2027_DIRECTION.md) ·
[experiment gate](MANYMESH_NEXT_EXPERIMENT_GATE.md) ·
[research roadmap](MANYMESH_RESEARCH_ROADMAP.md) ·
[prior-art screen](docs/manymesh/siggraph-prior-art-screen-20261123.md) ·
[learned-LOD notes](MANYMESH_LEARNED_LOD_RESEARCH.md) ·
[Filament documentation](filament/README.md)
