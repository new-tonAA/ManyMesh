# ManyMesh: SIGGRAPH Research Roadmap

Some older references are listed as repository paths. Their supporting files
were retained in development archives.

Updated 2026-12-14. The SIGGRAPH-level goal is **not achieved**: no candidate
has shown both a defensible novelty boundary and repeatable gains over strong
baselines. SIGGRAPH 2027 lists the submissions form/conflicts deadline as 21
January 2027 at 22:00 UTC and the paper deadline as 28 January at 22:00 UTC.
The English Review Service recommends completing Technical Papers submissions
by 5 January. See the [official dates](https://s2027.siggraph.org/program/technical-papers/),
[English Review Service](https://s2027.siggraph.org/english-review-service-for-submissions/),
[research direction](SIGGRAPH_2027_DIRECTION.md), and [next experiment gate](MANYMESH_NEXT_EXPERIMENT_GATE.md).
This page indexes the research; dated reports preserve protocols, numbers,
failures, and limitations.

The repository now keeps one active algorithmic line: a quality-floor controller
that chooses a legal cut from a fixed meshoptimizer hierarchy using measured
marginal quality per complete cost. The first threshold/ratio implementation
was falsified on the Iris Xe control: at 2,756 faces it measured 0.0483 ms and
32.25 dB PSNR versus meshoptimizer's 0.0512 ms and 45.25 dB at the same face
count. That closes the tested implementation, not the broader controller
hypothesis; the next implementation must use a different selection mechanism
and must be tested on untouched assets before it can be called a contribution.
The current WSL CPU/software verification is recorded separately and does not
change this algorithmic decision. See the [active direction](SIGGRAPH_2027_DIRECTION.md),
[next gate](MANYMESH_NEXT_EXPERIMENT_GATE.md), and [hardware control](tools/mmgeo/HARDWARE_QUALITY_COST_CURVE_20261204.md).

A compact 12-byte vertex-layout control was also screened under the existing
22,500-instance Iris Xe stress. It halved vertex bytes but was 3.91% slower on
armchair and neutral on bronze, so the extra octahedral-normal decode is not a
cost win. Close this engineering control and keep the single quality-floor
controller as the only active line. See the [compact layout screen]
(tools/mmgeo/COMPACT_VERTEX_LAYOUT_SCREEN_20261205.md).

The active line now has a calibration-derived positive development result from
a dense mixed scene. An isolated source-versus-cluster2 sensitivity prepass
automatically retained `StainedGlassLamp`; the resulting scale `<= 0.48`
policy was 5.36% and 8.18% faster in two long Iris Xe repeats while losing
0.0083 dB PSNR and adding 0.000050 FLIP. This is a local development pass, not
held-out confirmation: the next gate must apply the frozen prepass to a new
licensed asset split and include complete selection/upload/frame cost. See the
[policy screen](tools/mmgeo/SCALE_SENSITIVITY_MIX_POLICY_SCREEN_20261205.md).

The first transfer check exposed why that gate is still open. On the independent
`display-wall` scene, the default calibration rule failed the quality floor;
an absolute FLIP floor of `0.000100` restored image metrics but produced only
`-4.7552%` and `-5.4837%` GPU-p50 in two long repeats. This is not a transfer
pass or a SIGGRAPH claim. See the [display-wall transfer screen]
(tools/mmgeo/SCALE_SENSITIVITY_DISPLAY_WALL_TRANSFER_20261205.md).

An area-aware extension now converts the isolated sensitivity into a per-asset
coarse-scale cap using a frozen exponent of 2. It passed two display-wall long
repeats at -7.41%/-6.86% GPU p50 with -0.010944 dB PSNR and +0.00006450 FLIP,
but the same rule collapsed to the failed default on layered-aisles and lost
the quality floor. Keep this as a conditional development result; it is not a
SIGGRAPH or cross-asset claim. See the [area-policy screen]
(tools/mmgeo/SCALE_SENSITIVITY_AREA_POLICY_SCREEN_20261205.md).

The actual cross-scene transfer was then falsified: mixed-scale-derived caps
applied unchanged to display-wall lost 0.066155 dB PSNR and added 0.00035373
FLIP despite a 6.30% short-run speedup. The positive display-wall result is
therefore scene-calibrated development evidence only.

The conservative unseen-asset fallback restored image quality but straddled the
cost gate (-7.69%/-3.21% in two long repeats). A face-count-only exception also
failed to recover cost, so the active line still lacks a transferable quality
model.

The geometry-only area-loss proxy is the first quality model that transfers to
both development scenes without a scene-local asset list. It still fails the
performance gate: display-wall long repeats were -4.84%/-7.00%, while
layered-aisles were +0.23%/-1.23%. Keep it as a quality-transfer baseline, not
the paper method. See the [geometry proxy screen]
(tools/mmgeo/GEOMETRY_PROXY_POLICY_SCREEN_20261205.md).

An isolated GPU-saving feature was then added to the proxy. It preserved image
quality but left layered-aisles at -3.42%/-4.46% in long repeats, below the
cost gate. Mixed-scene draw/batching cost must be measured directly; isolated
asset timing is insufficient.

A scene-level marginal screen confirms the mismatch: six of seven single-asset
coarsenings were slower, and excluding the worst Cesium candidate still gave
only -3.22%/-4.52% in long repeats. Combined cuts must be scored jointly with
draw and batching features. See the [scene marginal cost screen]
(tools/mmgeo/SCENE_MARGINAL_COST_SCREEN_20261205.md).

A frozen quality-first tie-break was also screened on the two pinned PolyHaven
development assets. It improved armchair PSNR by only 0.1229 dB while worsening
FLIP and silhouette error, and improved bronze-ray PSNR by 0.7162 dB while still
remaining 6.6610 dB behind same-face meshoptimizer. Neither asset met the
quality-and-cost gate, so candidate ranking is closed as a local control; the
next method must change hierarchy construction or representation. See the
[quality-first candidate screen](tools/mmgeo/QUALITY_FIRST_CANDIDATE_SCREEN_20261205.md).

The current-source regroup diagnostic removed the earlier local repair signal:
Monkey and Torus had no eligible trials, while Shapes had 37 strict trials and
zero that reduced assembled triangles without increasing error. This closes
witness/regroup repair under the current graph and leaves representation or
objective changes as the next gate. See the [current-source regroup screen](tools/mmgeo/REGROUP_CURRENT_SOURCE_SCREEN_20261205.md).

A matched hardware toggle then checked whether the quality deficit came from an
overly strict rejection switch. Using the same `mmgeo` import for every arm on
Chinese armchair, quality-gate-on was 4.34 dB below the exact-face
meshoptimizer control, while quality-gate-off fell another 7.23 dB with no
meaningful GPU-time improvement. Both outputs passed the native topology
counters, so gate relaxation is closed and the next candidate must change
hierarchy construction or objective. See the [corrected quality-gate toggle
screen](tools/mmgeo/QUALITY_GATE_TOGGLE_HARDWARE_SCREEN_20261205.md).

A research-only global parent was then added as a representation diagnostic.
Independent topology and exact-boundary checks admitted it on armchair, where
it reproduced the matched meshoptimizer cut at 0.33% lower offscreen GPU p50;
the same 50% target was rejected on bronze ray and Chinese cabinet. With no 5%
cost pass and no cross-asset quality result, this is closed as a contribution
candidate. See the [validated global-root screen](tools/mmgeo/GLOBAL_ROOT_VALIDATED_HARDWARE_SCREEN_20261205.md).

A follow-up global-context DAG used a very large parent-group budget at every
level rather than adding one global root. Its strict 1,337-face armchair cut
was 6.3208 dB below meshoptimizer and 2.88% slower; a topology-only diagnostic
was 6.1594 dB below and 2.81% slower. This closes global context as another
representation toggle rather than a new hierarchy objective. See the
[global-context DAG preflight](tools/mmgeo/GLOBAL_CONTEXT_DAG_PREFLIGHT_20261205.md).

The multi-level global-root fallback-chain follow-up was also closed. On the
same armchair screen only the first parent was legal; it reproduced the
single-parent geometry exactly and changed GPU p50 by +0.10% with no quality
change. See the [fallback-chain preflight](tools/mmgeo/GLOBAL_ROOT_CHAIN_PREFLIGHT_20261205.md).

A chart-domain merge preflight next changed hierarchy geometry by joining
nearby same-material chart components. At the frozen 1,337-face armchair cut,
the best distance closure was 3.3103 dB below meshoptimizer and measured
0.131589 ms versus 0.125990 ms GPU p50; a bounded mutual-nearest pairing was
6.3835 dB below, and a pure-QEM unsplit diagnostic was 2.8748 dB below. None
passed the declared quality floor or reduced GPU cost. Close this mechanism;
the repository still has one active line. See the [chart-domain preflight]
(tools/mmgeo/CHART_DOMAIN_MERGE_PREFLIGHT_20261214.md).

Combining cross-chart clustering with the research-only `quality-first`
candidate ranking produced 37.5014 dB at 1,337 armchair faces, 1.6444 dB
below meshoptimizer, and was 4.53% slower. It also worsened FLIP and
silhouette error, so this objective/geometry combination is closed rather than
treated as a second branch. See the [quality-first screen]
(tools/mmgeo/UNSPLIT_QUALITY_FIRST_ARMCHAIR_SCREEN_20261205.md).

The chain CLI was then corrected so `--corner-seam` reaches
`SimplifyOptions::cornerSimplify`, matching the DAG path. This is an option
correctness fix, not a new branch. The corrected chain won +2.058 dB at 1,471
armchair faces with a 0.21% GPU-p50 reduction, but lost 2.079 dB and was 0.53%
slower on bronze at 922 faces; the 809-face armchair result was mixed. Close
the chain-plus-corner configuration under the transfer gate and retain only
the wiring fix. See the [wiring screen]
(tools/mmgeo/GLOBAL_CHAIN_CORNER_FIX_SCREEN_20261205.md).

The pre-registered `tier=maximum` construction control was then screened on the
same armchair protocol. It had 1/4 image-quality passes, 0/4 cost passes, and
0/4 full-gate passes; its only quality pass was 6.39% slower than meshoptimizer.
This closes tier-only selection and leaves a genuinely new hierarchy objective
or representation as the next experiment. See the [tier hardware screen](tools/mmgeo/TIER_MAXIMUM_HARDWARE_SCREEN_20261204.md).

The fixed-topology fitting control was rechecked against the stronger baseline:
offline CPU projective-RGB fitting improved same-face FLIP on the armchair, but
the 699-face fit remained 2.344 dB below the unfit 937-face meshoptimizer cut
and had 12.3% higher mean FLIP on the Iris Xe screen. Cabinet renders were
effectively unchanged. This is a feasibility receipt, not a lower-face Pareto
win, and it does not create a second research branch. See the [dated hardware
screen](tools/mmtrain/FIXED_LOD_PROJECTIVE_FIT_HARDWARE_SCREEN_20261204.md).

The first materialized quality-floor selector cut provides the next negative
control: its projected-error proxy selected 1,333 armchair faces, but hardware
was 5.92% slower than the 1,337-face meshoptimizer cut and mean PSNR was 11.34
dB lower. This closes proxy quality/cost selection, not the broader measured-
receipt hypothesis. See the [selector hardware recheck]
(tools/mmgeo/QUALITY_FLOOR_SELECTOR_HARDWARE_RECHECK_ARMCHAIR_20261204.md).

The same proxy failed on `bronze_ray_statue`: 882 faces were only 1.55% faster
than the 922-face meshoptimizer cut, while PSNR was 25.08 dB lower and FLIP
was 20.1x higher. Close the proxy across both development assets; reopening
requires measured per-view quality and complete-cost receipts. See the
[cross-asset selector recheck]
(tools/mmgeo/QUALITY_FLOOR_SELECTOR_HARDWARE_RECHECK_CROSS_ASSET_20261204.md).

The fixed-topology projective fitter then failed the same hardware check on
bronze ray: CPU proxy gains of +1.47/+1.65 dB became hardware losses of
0.40/1.39 dB with worse FLIP at both cuts. Close this configuration across
three development assets; the CPU objective is not a valid hardware-quality
proxy. See the [cross-asset fitting screen]
(tools/mmtrain/FIXED_LOD_PROJECTIVE_FIT_CROSS_ASSET_HARDWARE_20261204.md).

The corrected December hardware screens now use identical area-weighted
normals for source, meshoptimizer, and ManyMesh. On the untouched
`bronze_ray_statue` and `chinese_armchair` assets, the current cuts remain
5.87–7.33 dB below meshoptimizer and 1.66–4.16% slower. The finite 32/64/128/256
cluster-limit grid, the stock normal-cone clustering option, and the armchair
150-node local neighborhood all fail the quality/cost gate. These corrected
receipts supersede the earlier zero-normal comparisons; the remaining active
question must change the hierarchy construction objective or geometry, not
another existing cluster switch. See the [normal-parity reports](tools/mmgeo/MULTIVIEW_HARDWARE_UNTOUCHED_BRONZE_RAY_20261205.md),
[armchair screen](tools/mmgeo/MULTIVIEW_HARDWARE_UNTOUCHED_CHINESE_ARMCHAIR_20261205.md),
and [cone-weight control](tools/mmgeo/MULTIVIEW_HARDWARE_CONE_WEIGHT_CHINESE_ARMCHAIR_20261206.md).

A preregistered armchair multi-budget extension also failed: uniform ratios
0.55, 0.60, and 0.65 were all slower than the 1,337-face meshoptimizer cut;
ratio 0.65, the best image trade, remained 0.3982 dB lower in mean PSNR and
5.63% slower. This closes the tested uniform-ratio extension and leaves a
different hierarchy construction or measured cost model as the only open
performance mechanism. See the [multi-budget ratio report](tools/mmgeo/MULTIVIEW_HARDWARE_RATIO_EXTENSION_CHINESE_ARMCHAIR_20261204.md).

The next conventional performance control also failed: static batching reduced
seven mixed-scene asset draws to one but raised median Iris Xe/D3D12 time by
3.48% for source geometry and 2.22% for the depth-2 cut, with no meaningful
quality change. This closes draw-count-only batching and leaves hierarchy
construction or a measured tile-aware cost model as the only credible next
mechanisms. See the [batching screen](tools/mmtrain/STATIC_BATCHING_SCREEN_20261204.md).
A 33-draw versus one-draw armchair isolation, using identical 1,337-face
geometry, changed p50 by only 0.26% in a repeated Iris Xe screen. This also
fails the 5% draw-count gate and does not justify a global-root format change;
see the [global-root proxy](tools/mmgeo/MULTIDRAW_GLOBAL_ROOT_PROXY_CHINESE_ARMCHAIR_20261204.md).

Two construction-level controls then changed the hierarchy geometry rather
than only the cut. Allowing clusters to cross UV/normal chart seams recovered
4.0525 dB over the weak ManyMesh armchair cut but still lost 1.8184 dB to
meshoptimizer and was 4.19% slower. A vertex-cache-optimized scan construction
was worse: it lost 5.8751 dB and was 1.55% slower. Both strict gates were 0/1,
so these settings are closed and no SIGGRAPH method has been validated. See
the [unsplit-chart screen](tools/mmgeo/UNSPLIT_CHARTS_ARMCHAIR_SCREEN_20261206.md)
and [cache-scan screen](tools/mmgeo/CACHE_SCAN_CLUSTER_ARMCHAIR_SCREEN_20261207.md).
The frozen chart-crossing construction was then transferred to `bronze_ray_statue`
without retuning: it lost 7.8963 dB to meshoptimizer and 0.5657 dB to the
asset's default ManyMesh cut, while its 0.28% p50 speed advantage missed the
5% gate. This closes chart crossing as a general method; see the [transfer
screen](tools/mmgeo/UNSPLIT_CHARTS_BRONZE_RAY_TRANSFER_20261208.md).
The frozen projected-tile parent grouping also transferred poorly: it lost
7.6864 dB and was 1.92% slower at 922 faces. Close this standalone tile-cost
proxy; a surviving candidate must jointly certify quality and complete cost.
See the [tile transfer screen](tools/mmgeo/TILE_AWARE_GROUPING_BRONZE_RAY_TRANSFER_20261208.md).
An overdraw-aware reorder before greedy meshlet construction was byte-identical
to the unsplit-chart result on both assets and therefore supplied no new cost
or quality point. Close it as a no-op; see the [overdraw transfer screen]
(tools/mmgeo/OVERDRAW_CLUSTER_TRANSFER_SCREEN_20261209.md).

The next frozen test made the comparison explicitly multi-budget instead of
single-cut: four actual face counts on both development assets, with the
original mesh as reference and stock meshoptimizer at the same faces. ManyMesh
was 2.10--11.40 dB lower in mean PSNR at all eight pairs, never 5% faster, and
slower in five pairs. The nearest point was still 2.10 dB lower and 4.65%
slower. This closes the default construction as a performance-quality
candidate; see the [multi-budget hardware frontier](tools/mmgeo/MULTI_BUDGET_HARDWARE_FRONTIER_20261210.md).

A larger, topology-clean `chinese_cabinet` scale check then used the original
15,668-triangle source as reference and exact same-face meshoptimizer controls.
ManyMesh was 18.34--22.74 dB lower in mean PSNR and 0.0467--0.0501 higher in
mean LDR-FLIP at all four budgets, despite an 8.28--13.46% faster offscreen
Iris Xe GPU pass. The speed does not meet the quality floor, so this closes the
small-asset-scale explanation for the current construction. It remains
development desktop evidence, not held-out or phone evidence. See the
[Chinese cabinet frontier](tools/mmgeo/MULTI_BUDGET_HARDWARE_FRONTIER_CHINESE_CABINET_20261212.md).

A fixed attribute-QEM-off control on the same cabinet was budget-ineligible:
all four requested ratios exported the same 10,276-face cut instead of the
10,184-face 65% control. It is recorded as an eligibility failure, not a
quality result, and does not reopen the construction. See the [screen]
(tools/mmgeo/ATTRIBUTE_QEM_OFF_CABINET_BUDGET_SCREEN_20261204.md).

The existing `compactLodSelection` path supplies a strict zero-quality-loss
engineering baseline: the tested 50% cuts remove 53.0% and 49.5% of vertex
slots on bronze ray and armchair, respectively. Treat this as transfer/resident
byte accounting only; the interleaved small-buffer probe found no stable upload
or draw speedup, so it is not a frame-time result or a novelty claim. See the
[cut-local compaction screen](tools/mmgeo/CUT_LOCAL_VERTEX_COMPACTION_SCREEN_20261211.md).

The larger cabinet follow-up removed 54.7% of the 10,184-face payload and
improved the upload proxy by 21.63%, but changed draw p50 by only 0.31%; the
same-face meshoptimizer control changed it by 0.55%. The paired images were
byte-identical. This confirms the engineering byte baseline without supplying
a complete-cost or mobile performance result. See the [cabinet compaction
screen](tools/mmgeo/CABINET_COMPACTION_HARDWARE_SCREEN_20261212.md).

A different global simplification-chain construction then failed on the same
asset: six exact same-face points were 13.37--26.37 dB lower in mean PSNR and
0.0496--0.0514 higher in mean LDR-FLIP than meshoptimizer, while only
1.73--4.00% faster in the offscreen Iris Xe pass. Close this hierarchy-shape
control; the open candidate must change the simplification objective or
representation. See the [global-chain screen](tools/mmgeo/GLOBAL_CHAIN_HARDWARE_SCREEN_CHINESE_CABINET_20261213.md).

A distance-aware diagnostic then checked whether far views could admit the
existing cut under a quality floor. At z=11.2, ManyMesh was still 6.04% slower
than meshoptimizer at 7,050 faces and 7.96% slower at 5,484 faces, despite
reaching 0.00802 and 0.00878 mean LDR-FLIP respectively. Close distance-only
relaxation; the active candidate still requires a new quality-preserving
construction. See the [distance screen](tools/mmgeo/DISTANCE_QUALITY_FLOOR_SCREEN_CHINESE_CABINET_20261213.md).

A pre-registered upstream ClusterLOD `partition_size` sweep then generated a
spatial-group graph for the first time. The only matched 1,335-face arm
(`partition_size=8`) lost 0.4998 dB and was 5.99% slower than meshoptimizer;
its coarse groups share child groups, so the stock refinement links do not
form a legal independent mixed-cut cover. Close partition-size-only tuning;
the remaining construction question is disjoint, boundary-locked regions.
See the [partition screen](tools/mmgeo/CLUSTERLOD_PARTITION_SCREEN_20261214.md).

A disjoint-parent research mode removed overlapping refinement links by keeping
each parent region intact. The graph audit passed, but its first 1,332-face
mixed frontier had one duplicate geometric face and 142 boundary edges and was
16.73 dB below the exact-budget stock control. Close naive disjoint grouping;
the remaining construction question is boundary-compatible simplification.
See the [disjoint-parent screen](tools/mmgeo/CLUSTERLOD_DISJOINT_GROUP_SCREEN_20261214.md).
The screen enumerated 392 one-group-per-region frontiers and found 45 with
valid face topology; the native level and two nearest stock-comparable choices
still failed the quality/cost gate. Boundary-compatible simplification remains
unvalidated rather than silently closed.

The boundary-preserve follow-up then kept all triangles touching a locked
inter-region vertex and simplified only interiors. It produced 24 topology-valid
frontiers out of 150, including an exact 1,337-face choice, but lost 0.7695 dB
mean PSNR and was 8.11% slower than the matched stock control; mean LDR-FLIP
and silhouette XOR also worsened. Close this mechanism and keep the result as
the topology-versus-quality negative control. See the [boundary-preserve
screen](tools/mmgeo/CLUSTERLOD_BOUNDARY_PRESERVE_SCREEN_20261214.md).
The frozen transfer check on `bronze_ray_statue` reproduced the disjoint graph,
but its exact 922-face frontier retained one non-manifold edge and no
topology-valid frontier matched the stock budget. Its ineligible raster
diagnostic was 5.4777 dB below meshoptimizer and 4.85% slower. Boundary
preservation is therefore closed across both development assets.

The cut-local compaction baseline was also checked at the serialized-page
level. It still removes source-vertex residency without changing geometry. The
two small development cuts cover essentially their entire node payload at the
default 64 KiB page size; the larger cabinet leaves only a 4.6% optimistic
whole-blob lower bound after metadata and sparse source positions. The 16 KiB
figures are only an offline locality trade with more range requests, not a
streaming or mobile result. Keep this as an engineering baseline; a future
byte claim requires an explicit format experiment and a real range-transfer
trace. See the [streaming audit](tools/mmgeo/STREAM_LOCAL_VERTEX_COMPACTION_AUDIT_20261214.md).

A static-sidecar diagnostic serialized the same selected cuts without their
progressive hierarchy. Raw bytes fell 57.7% on bronze, 62.4% on armchair, and
71.8% on cabinet with the selected geometry unchanged. This is a useful
asset-load/residency option, but Draco/meshopt are the stronger static codec
baselines and no network or phone timing was measured. Keep it as engineering
evidence, not a second algorithmic branch; see the [sidecar codec screen]
(tools/mmtrain/STATIC_SPARSE_SIDECAR_CODEC_SCREEN_20261214.md).

The corresponding local transport trace used the repository Range fixture in
WSL and ten fresh loopback repetitions. Selected MMB pages required 3/3/11
requests for bronze/armchair/cabinet versus one sidecar GET; sidecar
p50 wall time was 69.39--91.11% lower and fetched bytes were 57.70--68.13%
lower. This is protocol evidence for an asset-load trade only, with no phone,
WAN, TLS, radio, power, or progressive-refinement claim. See the [local
transfer trace](tools/mmtrain/STATIC_SIDECAR_LOCAL_TRANSFER_TRACE_20261214.md).

The cabinet sidecar re-export corrected the earlier position-only byte
accounting but failed the attribute-complete gate: its eight-float schema has
zero normals in all 4,472 vertices. Geometry matches the old artifact at
`1e-6`; the 307,932 B payload is 60.24% below full MMB and 55.06% below
selected-page bytes, but one complete GET is not a lit-render replacement.
Iris Xe/D3D12 measured 14.58 dB / 0.848812 SSIM / 0.219688 FLIP at 0.1473 ms
p50 versus meshoptimizer's 48.41 dB / 0.995762 / 0.001036 at 0.1647 ms.
Keep only the byte/request accounting; see the [corrected attribute audit]
(tools/mmtrain/STATIC_SIDECAR_ATTRIBUTE_UPGRADE_20261214.md).
The diagnostic normal repair (4,444 source matches plus 28 area-weighted
generated normals) reached only 28.47 dB / 0.952933 SSIM / 0.049605 FLIP at
0.1484 ms. It is useful for isolating the zero-normal failure, but it is not a
valid per-corner attribute export and does not reopen the quality method.
The complete cabinet sidecar's source-relative diagnostic is 44.13 dB mean
PSNR, 0.99514 SSIM, and 0.001422 LDR-FLIP at 7,834 versus 15,668 faces; the
worst of eight CPU views is 39.46 dB PSNR. Keep this as a quality-floor
baseline only: it does not beat meshoptimizer at equal faces and is not a
hardware/mobile measurement.
The same receipt's exact-face meshoptimizer control is 8.50 dB better and has
0.000908 lower mean FLIP, so this sidecar line is closed as a quality method;
retain only its byte/request accounting. Both cuts preserve all 1,112 source
directed boundary edges.

A lossless MMB node-order control was screened against the same streaming goal.
Level-major order reduced 4 KiB fetched bytes by only 4.25% at the median over
10 existing graphs and changed the default 64 KiB median by 0%; several small
graphs regressed. The production parser accepted the remapped files, but no
network measurement was made. This closes node-order-only layout as a research
method. See the [page-locality screen](tools/mmgeo/MMB_PAGE_LOCALITY_SCREEN_20261204.md).

No optimized fitting candidate has passed a development gate. The 21-model
Filament FSR1 screen and its 640x360 follow-up did pass a preregistered
operator-interaction gate: the relative geometry ranking changes between
full-resolution MSAA and half-resolution MSAA plus EASU/RCAS. This is reused
development data rendered on Vulkan llvmpipe, not an optimization result or
hardware-performance claim. A new source-recorded replay reproduced the
preregistered operator-interaction estimates on the current local benchmark
binary; see the [replay report](tools/mmtrain/FILAMENT_FSR1_GEOMETRY_RANKING_640X360_REPLAY_20261128.md).
No fitted FSR-aware hierarchy optimizer has passed its development gate. A CPU
transcription of Filament's mobile EASU/RCAS operator passed its 12-view primal
replay against Vulkan llvmpipe (mean RMSE 0.002195, mean correlation 0.995009),
but its 32-direction derivative screen failed (rho 0.059, sign agreement
46.9%). A same-operator diagnostic also found only moderate agreement between
autograd and finite-step differences (rho 0.389–0.440). This single-asset
screen is not evidence that all FSR-aware fitting fails. The base-gradient
variant is closed; midpoint sampling passed a fresh directional-estimator
confirmation, but no optimizer has been validated. See the
[forward replay report](tools/mmtrain/FILAMENT_FSR1_MOBILE_CPU_FORWARD_POSTPROCESSED_20261128.md),
[derivative report](tools/mmtrain/FILAMENT_FSR1_GEOMETRY_DIRECTION_GRADIENT_20261128.md),
[original interaction result](tools/mmtrain/FILAMENT_FSR1_GEOMETRY_RANKING_640X360_RESULT_20261128.md),
[next gate](MANYMESH_NEXT_EXPERIMENT_GATE.md), and
[latest local verification record](tools/mmtrain/LOCAL_WORKSTATION_VERIFICATION_20261129.md).

A separate post-hoc analysis of the already-scored 21-model Iris Xe captures
found that binary contour XOR contains less than 0.7% of squared linear-
luminance error for all three geometry arms under half-resolution MSAA plus
FSR1, despite a larger thresholded XOR area. This contradicts contour dominance
for the FSR1 operator and does not establish a replacement method. The frozen
[protocol and result](tools/mmtrain/FILAMENT_FSR1_SILHOUETTE_ATTRIBUTION_IRIS_XE_RESULT_20261129.md)
and hash-checked [per-view receipt](tools/mmtrain/filament_fsr1_silhouette_attribution_iris_xe_20261129.json)
preserve the paired image analysis.

The follow-up four-region decomposition places 99.3% of FSR1 luminance error
inside coverage shared by source and candidate and only 0.005% in shared
background, consistently across ManyMesh, QEM, and meshoptimizer. It does not
resolve whether that error is due to surface position/depth or shading normals.
See the [region protocol and result](tools/mmtrain/FILAMENT_FSR1_ERROR_REGION_ATTRIBUTION_IRIS_XE_RESULT_20261129.md)
and its [hash-checked receipt](tools/mmtrain/filament_fsr1_error_region_attribution_iris_xe_20261129.json).

A separate frozen upper-bound test scored 16 legal equal-face swaps per view
after actual FSR1 on four reused repository fixtures (32 views). The PSNR oracle
gain over the geometry-ranked choice was only +0.00304 dB mean (four-asset
bootstrap 95% CI [+0.00062, +0.00613]); LDR-FLIP improved by 0.00001431 and
SSIM by 0.00002055. It missed the frozen +0.25 dB practical-effect gate and is
closed for this candidate set. Geometry construction took about 31 minutes;
CPU llvmpipe image capture took 11 minutes. This is an oracle upper bound, not a
deployable method or a QEM/meshoptimizer comparison. Keep the confirmation pool
unscored. See the [protocol](tools/mmtrain/FILAMENT_FSR1_DAG_SWAP_ORACLE_PROTOCOL_20261129.md)
and [result](tools/mmtrain/FILAMENT_FSR1_DAG_SWAP_ORACLE_RESULT_20261129.md).

The separate filtered-boundary local-simplification route has also failed its
frozen 18-asset proxy-transfer gate. All 18 reused CC0 assets had enough
geometry-eligible collapses, but only four had two informative views. On the
10 informative views, the 16-frequency proxy matched exact silhouette ranking
with rho 1.0 and zero oracle regret; the broad asset-coverage requirement still
failed. This supplies no full-image quality or cost gain. Close this exact
proxy/sampler configuration and do not score confirmation data. See the
[protocol](tools/mmgeo/FILTERED_BOUNDARY_TRANSFER_SCREEN_PROTOCOL_20261129.md)
and [result](tools/mmgeo/FILTERED_BOUNDARY_TRANSFER_SCREEN_RESULT_20261129.md).

A corrected five-arm FSR1 directional gate has now been run with attribute-
preserving OBJ serialization and fresh source/base captures. Geometry and base
parity passed on all arms; four directional estimators passed, while the
Poly Haven QEM control failed (rho 0.295, bootstrap lower bound -0.109, sign
agreement 50%). The frozen all-arm rule stops before any optimizer update or
image-quality scoring. The older Poly Haven training-loss values used the
attribute-dropping writer and remain invalid for geometry conclusions. See the
[corrected result](tools/mmtrain/FILAMENT_FSR1_ATTRIBUTE_PRESERVING_DIRECTION_GATE_RESULT_20261129.md),
[protocol](tools/mmtrain/FILAMENT_FSR1_ATTRIBUTE_PRESERVING_DIRECTION_GATE_PROTOCOL_20261129.md),
[independent audit](tools/mmtrain/filament_fsr1_attribute_preserving_direction_gate_AUDIT_20261129.json),
[fresh parity receipt](tools/mmtrain/filament_fsr1_attribute_preserving_base_capture_20261129.json),
and [historical training result](tools/mmtrain/FILAMENT_FSR1_TWO_ASSET_OPTIMIZER_TRAINING_GATE_RESULT_20261128.md).

A preregistered follow-up tested whether antithetic sub-LSB input dithering
could repair the failed QEM estimator. It did not: rho changed from 0.2947 to
0.3405, the bootstrap lower bound was -0.0325, the paired rho-change lower
bound was -0.0537, and sign agreement stayed at 50%. The 6.58x compute ratio
passed its cap, but the estimator gate failed. Close this dither configuration
and do not run its proposed fresh five-arm gate or create optimizer updates.
This is a CPU derivative diagnostic, not an image-quality result. See the
[protocol](tools/mmtrain/FILAMENT_FSR1_QEM_DITHERED_GRADIENT_DIAGNOSTIC_20261129_PROTOCOL.md),
[result](tools/mmtrain/FILAMENT_FSR1_QEM_DITHERED_GRADIENT_DIAGNOSTIC_20261129_RESULT.md),
and [independent audit](tools/mmtrain/filament_fsr1_qem_dithered_gradient_diagnostic_AUDIT_20261129.json).

A post-hoc midpoint-gradient diagnostic on the same 32 directions raised
Spearman rho from 0.059 to 0.738 and sign agreement from 46.9% to 65.6%. A
fresh preregistered 32-direction confirmation passed (rho 0.788, bootstrap
lower bound 0.548, sign agreement 78.1%). This validates only directional
derivative prediction on one software-rendered asset. The corrected five-arm
attribute-preserving directional gate passed four arms but failed equal-face
Poly Haven QEM; it stopped before constructing updates or scoring image
quality. No optimizer has passed its development gate. Any successor must
retain equal-face QEM and meshoptimizer controls and pass the estimator gate
for every arm. The midpoint estimator has also
passed on one legal 5,290-face MMLG cut with all 1,109 cluster-boundary
vertices fixed (rho 0.995, bootstrap lower bound 0.975, 32/32 signs). The
independent audit verified 1,572 images and all 64 perturbed OBJ invariants.
This remains a derivative result, not a quality gain. See the
[exploratory report](tools/mmtrain/FILAMENT_FSR1_SECANT_ADJOINT_DIAGNOSTIC_20261128.md),
[confirmation result](tools/mmtrain/FILAMENT_FSR1_SECANT_ADJOINT_CONFIRMATION_20261128_RESULT.md),
and [DAG-cut result](tools/mmtrain/FILAMENT_FSR1_DAG_INTERIOR_ADJOINT_20261128_RESULT.md).

The frozen multi-cut secant update then stopped before held-out scoring because
the 2,286-face meshoptimizer control had no training descent and the 5,290-face
control violated the normal floor in its fixed scale schedule. A follow-up
geometry-only step-boundary search found safe training-loss decreases for the
shared MMLG cuts, the 5,290-face meshoptimizer control, and QEM, but not for the
2,286-face meshoptimizer control at any of three tested scales. The all-controls
gate therefore remains closed; do not score held-out or confirmation views.
See the [diagnostic result](tools/mmtrain/FILAMENT_FSR1_FEASIBLE_STEP_DIAGNOSTIC_20261128_RESULT.md)
and [frozen protocol](tools/mmtrain/FILAMENT_FSR1_FEASIBLE_STEP_DIAGNOSTIC_20261128_PROTOCOL.md).
A later geometry-only audit found that 45/384 signed perturbations in the
multi-cut derivative set fell below the 0.20 normal floor after OBJ
serialization. The derivative and step-size gates therefore do not certify
geometry-qualified inputs and remain exploratory. A later matched-budget
direct-search screen used 16 serialized-valid pairs per arm and found strict
actual-FSR1 training descent in all six MMLG/control arms. It selected one
shared MMLG direction. Held-out scoring improved PSNR and FLIP at 5,290 and
7,934 faces, but the 2,286-face cut regressed by 0.002571 SSIM and missed the
all-budget gate, so close this direct-search configuration. This is a
four-view, single-asset development screen rendered by Vulkan llvmpipe, not
generalization or hardware/mobile evidence. See the
[serialized-geometry audit](tools/mmtrain/FSR1_SERIALIZED_GEOMETRY_AUDIT_20261128_RESULT.md),
[frozen screen protocol](tools/mmtrain/FILAMENT_FSR1_RANDOM_FEASIBLE_SEARCH_20261128_PROTOCOL_V3.md),
[held-out continuation protocol](tools/mmtrain/FILAMENT_FSR1_RANDOM_FEASIBLE_SEARCH_20261128_HELDOUT_CONTINUATION_PROTOCOL.md),
and [result](tools/mmtrain/FILAMENT_FSR1_RANDOM_FEASIBLE_SEARCH_20261128_RESULT.md).

DiffSimp (Oh, arXiv:2611.31018v1) closes broad claims around differentiating
through simplification and optimizing deployed simplified meshes. Hasselgren's
differentiable mesh fitting, LTM's post-decimation vertex deformation, and
image-guided adaptive subdivision are also direct prior art. The only testable
distinction is whether legal shared-boundary cluster-DAG constraints add value
under the final AA/upscaler beyond same-loss single-mesh fine-tuning. That
remains an unproven, potentially incremental comparison, not a novelty claim.
The seven-asset contour-priority control showed +0.167 dB mean
PSNR but mixed FLIP and no reliable AA gain; fixed-topology contour fitting
regressed on two of three assets. A corrected 18-asset validation of the fixed
`lambda=1` contour priority passed exact face, topology, and boundary checks,
but mean LDR-FLIP worsened by 0.00002790 (95% source-family interval
[-0.00000915, +0.00007072]) and failed its frozen improvement gate. Its +0.079
dB mean PSNR interval crossed zero. Close this heuristic configuration; it
does not justify confirmation scoring or a custom DAG optimizer. This is
development-only evidence on assets used in an earlier baseline study. See the
[result](tools/mmtrain/CONTOUR_PRIORITY_QEM_POLYHAVEN_18_VALIDATION_RESULT_20261128.md),
[protocol](tools/mmtrain/CONTOUR_PRIORITY_QEM_POLYHAVEN_18_VALIDATION_PROTOCOL_20261128.md),
[per-view metrics](tools/mmtrain/contour_priority_qem_polyhaven_18_validation_RESULT_20261128.json),
[current evidence summary](MANYMESH.md#what-the-evidence-says), and
[prior-art screen](docs/manymesh/siggraph-prior-art-screen-20261123.md).
The earlier three-asset corrected-source preflight remains available as a
separate diagnostic ([report](tools/mmtrain/CONTOUR_PRIORITY_QEM_POLYHAVEN_PREFLIGHT_20261128.md)).
The local Xe-LP/D3D12 screen-cell cost predictor also failed its frozen
development gate: adding projected triangle-AABB cell fan-out gave no held-out
improvement to the H4-style GPU-pass model across three reused layouts, while
draw count plus triangle count did better. Close this proxy on the current
dataset; it is not evidence about hardware tile counters or mobile cost. See
the [protocol and result](tools/mmtrain/XELP_TILE_COST_MODEL_PREFLIGHT_20261128.md).
The corrected shader-matched CPU renderer passed its six-view primal and
32-direction derivative checks, but its subsequent fixed-topology optimizer
pilot overfit the four training views: D3D12 training MSE improved by 15.1%,
while two held-out views regressed by 0.531% on average and one by 6.188%.
That exact configuration is closed. It did not optimize a cluster DAG or test
shared-boundary constraints; any next fitting study must freeze a new method
and view split rather than retune this failed arm. See the [optimizer report](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_OPTIMIZER_20261127.md)
and [frozen protocol](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_OPTIMIZER_PROTOCOL_20261127.md).
The post-hoc 21-model attribution also shows that silhouette-XOR pixels do not
contain a majority of squared grayscale error for any source group: the
ManyMesh group mean is 31.0% without AA and 16.3% with 4x MSAA. Therefore the
old single-view silhouette finding is not a general premise for the method.
On the same cohort, 4x MSAA removes 38.8% of ManyMesh's total squared error,
compared with 58.0% for QEM and 67.1% for meshoptimizer; the contour and
non-contour error reductions are both material. Paired group differences are
19.2 percentage points for QEM and 28.3 for meshoptimizer, with the QEM gap
almost entirely outside the XOR mask; the post-hoc intervals are unadjusted.
Use it only as a scoped diagnostic, and require any contour-specific claim to
beat equal-cost controls after AA. See the
[attribution report](tools/mmtrain/POLYHAVEN_SILHOUETTE_ATTRIBUTION_20261125.md).
The frozen two-asset, nvdiffmodeling-based fixed-topology placement control
remains unrun because that implementation requires a CUDA-capable host; it is
not a faithful Hasselgren reproduction or an asset-generalization test. This
CUDA requirement applies to that specific control, not to the locally run CPU
and Iris Xe/D3D12 fitting diagnostics. Those diagnostics all failed their
frozen quality gates, so the nvdiffmodeling run is optional comparator evidence
rather than the next step needed to validate the local negative results. A
local Deliot-style D3D12
fixed-topology fit used the non-CUDA ID path, but all updates were rejected
and the instrumented replay directly attributed all 40 candidate trials to
the normal-floor guard. The candidate lost to the exact-face meshoptimizer
control on one reused train asset. That configuration is closed; it does not
substitute for the unrun CUDA-specific nvdiffmodeling comparator, but that
optional comparator is not required to validate this local negative result or
advance it to the confirmation cohort. See the
[fit result](tools/mmtrain/DELIOT_MSAA_PER_PIXEL_FIT_DEV_20261127.md),
[rejection diagnostic](tools/mmtrain/DELIOT_FIT_REJECTION_DIAGNOSTIC_20261127.md),
[active-normal projection control](tools/mmtrain/DELIOT_ACTIVE_NORMAL_PROJECTION_DEV_20261127.md),
[prior-art screen](docs/manymesh/siggraph-prior-art-screen-20261123.md), and
[next experiment gate](MANYMESH_NEXT_EXPERIMENT_GATE.md).

A subsequent exact fraction-to-boundary control applied the same frozen
stochastic Adam directions with a quadratic step limit for face-normal and
displacement constraints. It accepted 3/4 ManyMesh updates and 2/4 exact-face
meshoptimizer updates, failing the predeclared 3/4-per-arm feasibility gate.
Both arms passed the checked geometric constraints, but the training-MSE
reductions were not evaluated as image-quality results. The tested local
fixed-topology stochastic fitting route is now closed; do not tune this
fraction limiter further or score the reused diagnostic views. See the
[protocol](tools/mmtrain/DELIOT_EXACT_FRACTION_TO_BOUNDARY_DEV_PROTOCOL_20261127.md),
[result](tools/mmtrain/DELIOT_EXACT_FRACTION_TO_BOUNDARY_DEV_20261127.md), and
[raw receipt](tools/mmtrain/deliot_fraction_to_boundary_raw_20261127.json).

The projected control converged on all updates but accepted only one ManyMesh
step and no meshoptimizer steps. The single step worsened mean LDR-FLIP; the
candidate still lost to meshoptimizer by 6.343 dB. Close this numerical control
as well; its established projection mechanism is not a contribution claim.

A local CPU selected-cut preflight rebuilt node ownership from MMLG v7 and
locked the 1,109 shared vertices across the 29 nodes of a 5,290-face ManyMesh
cut. The candidate improved its raw initializer, but the fitted exact-face
meshoptimizer control scored 1.617 dB higher PSNR and 0.000326 lower mean
LDR-FLIP on 24 views of the same reused train asset. The frozen gate failed;
there was no QEM arm, no asset-held-out evaluation, and no final AA/upscaler
test. Do not advance this one-cut configuration to the unscored confirmation
pool. See the [protocol](tools/mmtrain/CLUSTER_DAG_PROJECTIVE_FIT_PREFLIGHT_PROTOCOL_20261127.md),
[report](tools/mmtrain/CLUSTER_DAG_PROJECTIVE_FIT_PREFLIGHT_20261127.md), and
[raw receipt](tools/mmtrain/CLUSTER_DAG_PROJECTIVE_FIT_PREFLIGHT_20261127.json).

A follow-up jointly optimized one shared MMLG position field across the 21.6%,
50% and 75.0% cuts of the same DAG. It improved raw ManyMesh at the two lower
budgets, but lost to the fitted exact-face meshoptimizer control at both; at
75%, meshoptimizer failed topology eligibility before scoring and fitted QEM
was the eligible fallback, which the joint fit lost by 7.513 dB PSNR and
0.001694 LDR-FLIP. All three cuts passed candidate topology/boundary checks,
but the fit did not meet its frozen quality gate. This remains one reused train
asset, not confirmation data. A post-hoc D3D12 Iris Xe 4x MSAA recheck of the
already-fitted meshes preserved the negative ranking at all three budgets;
candidate PSNR was lower by 6.86, 5.72, and 2.71 dB, and FLIP was worse by
0.002449, 0.002105, and 0.001019. This does not test geometry optimized
through the final AA operator. See the CPU [protocol](tools/mmtrain/CLUSTER_DAG_MULTICUT_PROJECTIVE_FIT_PROTOCOL_20261127.md),
[report](tools/mmtrain/CLUSTER_DAG_MULTICUT_PROJECTIVE_FIT_20261127.md), and
[per-view receipt](tools/mmtrain/CLUSTER_DAG_MULTICUT_PROJECTIVE_FIT_20261127.json),
plus the hardware [MSAA protocol](tools/mmtrain/CLUSTER_DAG_MULTICUT_FINAL_MSAA_RECHECK_PROTOCOL_20261127.md),
[result](tools/mmtrain/CLUSTER_DAG_MULTICUT_FINAL_MSAA_RECHECK_20261127.md), and
[per-view metrics](tools/mmtrain/cluster_dag_multicut_final_msaa_quality_20261127.json).

The corrected shader-matched shared-DAG fit later failed all three held-out
budgets against equally fitted exact-face controls. A frozen diagnostic repeated
that fit at 640×640, matching the final source-target scale; it again passed
parity and geometry constraints but lost 1.70–6.60 dB PSNR and worsened FLIP at
all three budgets. This closes the tested native-scale shared-DAG configuration
and weakens the 96×96 scale-mismatch explanation, without establishing a
general failure of image-driven fitting. See its [protocol](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_DAG_FULLRES_PROTOCOL_20261127.md),
[report](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_DAG_FULLRES_20261127.md),
and [per-view result](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_DAG_FULLRES_RESULT_20261127.json).

A per-cut upper-bound diagnostic then let the three levels fit independently,
while keeping each cut's cluster-boundary mask fixed. The fits improved their
raw DAG cuts, but all three still lost to equally fitted controls by 1.76–7.00
dB PSNR and had worse FLIP. Shared MMLG vertices moved inconsistently across
levels (maximum divergence 0.006222), so these results cannot represent one
position-consistent DAG. This closes the tested independent position-fit
family; it suggests parameter sharing is not the only quality limitation, but
does not isolate the cause. See its [protocol](tools/mmtrain/CPU_MSAA_SURROGATE_DAG_INDEPENDENT_CUT_PROTOCOL_20261127.md),
[report](tools/mmtrain/CPU_MSAA_SURROGATE_DAG_INDEPENDENT_CUT_20261127.md), and
[per-view result](tools/mmtrain/CPU_MSAA_SURROGATE_DAG_INDEPENDENT_CUT_RESULT_20261127.json).

The older cone-weighted selector is closed: silhouette-profile and guide screens
missed their quality/cost gates, and the later cone-risk screen produced no
eligible equal-face, geometry-distinct candidates.

The FSR1 harness is now built and exercised in the authorized D-drive WSL
Vulkan path. The 320x180 preflight and 640x360 follow-up both completed all
21 assets with full-source references, exact-face QEM/meshoptimizer controls,
PSNR/SSIM/LDR-FLIP/silhouette metrics, and source-group bootstrap intervals.
The renderer was llvmpipe software, so no GPU-time evidence was collected. The
capture receipts do not store the sample source hash and the original binary
is no longer present; exact executable-level replay is not verified. See the
[640x360 result](tools/mmtrain/FILAMENT_FSR1_GEOMETRY_RANKING_640X360_RESULT_20261128.md),
[preflight result](tools/mmtrain/FILAMENT_FSR1_GEOMETRY_RANKING_PREFLIGHT_RESULT_20261128.md),
and [latest workstation record](tools/mmtrain/LOCAL_WORKSTATION_VERIFICATION_20261129.md).

## Current direction

One direct triangle-mesh precedent must be included in any hierarchy comparison: Zhang and Chen (2013) combine a coarse cluster hierarchy with per-cluster progressive vertex hierarchies and GPU-parallel view-dependent updates. This closes generic claims around dual hierarchies and fine-grained within-cluster refinement. Their objective is projected geometric error and rendering efficiency, not image optimization after AA/upscaling; that difference remains only a research question, not a novelty result. See the [prior-art screen](docs/manymesh/siggraph-prior-art-screen-20261123.md).

Perceptual LOD allocation also has direct prior art. A 2026 VR mesh study collected user ratings for 320 stimuli across eight animated meshes and found that common image- and geometry-based metrics correlated only modestly with MOS under its protocol. Its QoE model used a random stimulus split, so it does not establish unseen-asset transfer. A Web3D 2026 paper then used QoE prediction for LOD allocation under GPU-memory budgets. These are not post-AA cluster-DAG geometry optimization, but they rule out claiming QoE-aware allocation itself as new. For ManyMesh, keep technical metrics distinct from user preference and require asset-held-out validation before calling a score perceptual. See the [prior-art notes and source-access limits](docs/manymesh/siggraph-prior-art-screen-20261123.md).

The tested per-cluster latent/residual decoder ran once on the CPU during asset loading. Its rank-8/16/30 shared polynomial linear-subspace controls are closed: none beat same-face validation baselines, and higher ranks increased storage and decoding failures. A validation-only latent-scale probe also found every nonzero scale worse on four paired assets and topology/offset rejection on a fifth. Direct prior art further narrows this branch: render-space mesh simplification is established; NeCGS already compresses large geometry sets with shared decoder weights and per-model latents; Neural Progressive Meshes use per-face progressive residual features; and [Learned Localized Mesh Refinement](https://doi.org/10.1145/3829340.3842280) is a SIGGRAPH Asia 2026 Conference Paper whose presentation the authors list as deferred to SIGGRAPH 2027. It establishes learned local refinement and view-dependent budget allocation, but targets coarse-to-fine refinement rather than appearance-preserving simplification. See the [updated prior-art comparison](MANYMESH_LEARNED_LOD_RESEARCH.md), [research status](MANYMESH.md), same-face comparison (`tools/mmtrain/CLUSTER_DECODER_MESHOPT_20261122.md`), rank sweep (`tools/mmtrain/CLUSTER_DECODER_RANK_SWEEP_20261122.md`), and scale probe (`tools/mmtrain/CLUSTER_DECODER_SCALE_PROBE_20261122.md`).

A dynamic LOD screen on 13 reused Khronos assets found that a per-asset profile's PSNR gain fell from +0.258 dB to +0.083 dB (95% asset-bootstrap CI [-0.019, +0.190]) under shared-profile leave-one-asset-out evaluation. SSIM is inconclusive and silhouette IoU significantly declines. A four-path follow-up found 3.8% lower foreground temporal finite-difference MAE for the shared profile (delta -0.000942, 95% asset-bootstrap CI [-0.001434, -0.000488]) and 2.08 fewer switch-bearing transitions per 48-frame path. This pixel diagnostic is not flow-compensated or perceptually calibrated and does not rescue the formulation. Cost-benefit LOD allocation and hysteresis have prior art; independent confirmation is also absent. See the per-asset screen (`tools/mmtrain/DYNAMIC_LOD_13ASSET_20261122.md`), leave-one-asset-out screen (`tools/mmtrain/DYNAMIC_LOD_LOAO_13ASSET_20261122.md`), and temporal diagnostic (`tools/mmtrain/DYNAMIC_LOD_TEMPORAL_DIAGNOSTIC_20261122.md`).

A silhouette-XOR training-objective follow-up selected the area ranker on all thirteen leave-one-asset-out folds. This means the measured framewise and temporal deltas are exactly zero: the altered objective did not change the policy. Treat this as a negative result for that profile configuration, not evidence for silhouette-aware geometry. See the screen and raw receipts (`tools/mmtrain/DYNAMIC_LOD_SILHOUETTE_OBJECTIVE_20261122.md`) and temporal diagnostic (`tools/mmtrain/DYNAMIC_LOD_SILHOUETTE_TEMPORAL_20261122.md`).

The source audit also confirms the current sidecar does not provide independent cluster decoding: the decoder reads all latents and rebuilds the whole mesh. Treat cluster-indexed storage as a data-layout choice until a partial-decode implementation and matched-cost result establish a real capability. Do not use it as the novelty boundary. Details are in the [learned-LOD research notes](MANYMESH_LEARNED_LOD_RESEARCH.md) and the archived matched-face decoder report (`tools/mmtrain/CLUSTER_DECODER_MESHOPT_20261122.md`).

The dynamic-LOD renderer now exports lossless FFV1 sequences with exact pixel round-trip checks. A CGVQM-5 screen on two paths across the 13 reused Khronos assets found a path-averaged selected-profile minus area mean of -0.0590 (95% asset-bootstrap CI [-0.1476, +0.0424]); four assets improved and nine regressed. The adapter used OpenCV FFmpeg decoding, not upstream PyAV. The interval crosses zero and does not establish a temporal-quality gain; the dynamic-profile formulation remains closed. See the CGVQM screen (`tools/mmmetrics/CGVQM_DYNAMIC_LOD_SCREEN_20261122.md`), temporal diagnostic (`tools/mmtrain/DYNAMIC_LOD_TEMPORAL_DIAGNOSTIC_20261122.md`), and protocol (`tools/mmmetrics/TEMPORAL_QUALITY_PROTOCOL.md`).

The existing 32-asset corpus uses a 16/8/8 train/validation/test split; the decoder held-out test split remains unused. On five of eight validation assets, meshoptimizer beats QEM at the same face count across image metrics; all eight source STLs pass topology, but three QEM coarse outputs fail the topology gate. The rank-8 fixed decoder leaves meshoptimizer unchanged, and its local refinement loses to meshoptimizer simplified directly from the source at the same final face count on four paired validation assets. These results close the tested configurations, not learned geometry decoding in general. See the comparison report (`tools/mmtrain/CLUSTER_DECODER_MESHOPT_20261122.md`), QEM failure audit (`tools/mmtrain/cluster_decoder_validation_failure_audit_20261122.json`), and its receipts (`tools/mmtrain/cluster_decoder_meshopt_screen_20261122.json`), refinement receipt (`tools/mmtrain/cluster_decoder_refine_budget_20261122.json`).

A separate 70%-retention baseline sweep now covers all eight validation assets with 12 rendered views per asset. It reports PSNR, SSIM, FLIP, silhouette, and sampled surface metrics; effect directions are mixed, and one meshoptimizer output fails topology. See the full report (`tools/mmtrain/CLUSTER_DECODER_BASELINE_70PCT_VALIDATION_20261122.md`) and per-view receipt (`tools/mmtrain/cluster_decoder_qem_meshopt_validation_70pct_20261122.json`).

The upstream cluster LOD screen (`tools/mmtrain/UPSTREAM_CLUSTERLOD_SCREEN_20261122.md`) compares the unmodified meshoptimizer v1.2 hierarchy against whole-mesh QEM. Across six valid exact-face pairs at its first coarser depth, it improves PSNR by 3.60 dB. The fixed-default current-source audit found no valid exact-face pair. A later fixed 48-build parameter grid found two legal exact-face pairs across two reused validation assets; both lost to stock on the reported image metrics. The saved-graph oracle and 44-cut reranking remain historical evidence: legal cuts improve geometric selection on two assets but still lose to stock on all five feasible assets. See the parameter sweep (`tools/mmtrain/CURRENT_SOURCE_CLUSTERLOD_PARAMETER_SWEEP_20261123.md`), fixed-default audit (`tools/mmtrain/CURRENT_SOURCE_CLUSTERLOD_AUDIT_20261123.md`), cut audit (`tools/mmgeo/HISTORICAL_CUT_TOPOLOGY_AUDIT_20261122.md`), and reranking screen (`tools/mmgeo/SAVED_CUT_VIEW_RERANK_20261122.md`).

Rendered reranking (`tools/mmgeo/SAVED_CUT_VIEW_RERANK_20261122.md`) scores 44 legal cuts under those same caps. Fit-view selection improves held-out LDR-FLIP on two assets. The best measured alternative for each of the five feasible assets still loses to upstream.

The eight-asset geometry codec screen (`tools/mmtrain/GEOMETRY_CODEC_RATE_DISTORTION_20261122.md`) adds Draco and meshoptimizer rate-distortion baselines for full and simplified geometry. It counts headers and streams, renders decoded geometry, and explicitly gates results on topology checks. It measures static whole-mesh payloads only; it does not measure partial-page streaming, network transfer, or time-to-quality.

The Draco grid origin experiment (`tools/mmtrain/QUANTIZATION_GRID_ORIGIN_20261122.md`) tests whether shifting a uniform grid reduces byte cost while preserving the source face structure. On the eight validation meshes the significant byte reductions each accompany worse LDR-FLIP. The tested grid search is closed.

The same protocol also covers the 16 training assets as a separate development screen. One QEM result is rejected; only 10/15 paired meshoptimizer outputs pass strict topology and boundary checks. The image-metric gains in this split are descriptive only and do not count as held-out evidence. See the training report (`tools/mmtrain/CLUSTER_DECODER_BASELINE_70PCT_TRAIN_20261122.md`) and receipt (`tools/mmtrain/cluster_decoder_qem_meshopt_train_70pct_20261122.json`).

A lower 50%-retention screen checked whether the historical Monkey silhouette-error fraction generalizes. With binary coverage XOR attribution, contour-mismatch pixels explain 27%-37% of squared image error on average, not the historical 68.3%; the result varies by model, simplifier and budget. Aggressive reduction also increases topology rejections. See the attribution report (`tools/mmtrain/SILHOUETTE_ERROR_ATTRIBUTION_20261122.md`) and the split-specific receipts (`tools/mmtrain/cluster_decoder_qem_meshopt_validation_50pct_20261122.json`), train (`tools/mmtrain/cluster_decoder_qem_meshopt_train_50pct_20261122.json`).

A three-asset, 16-instance Iris Xe screen adds 4x MSAA and half-resolution upscaling baselines at 1080p. A selected 20%-face ToyCar cut plus MSAA reaches 30.914 dB / 0.981750 SSIM at 0.956 ms median GPU time: about 3.15x faster than full-source native rendering at 1.77 dB lower PSNR, and 3.29x faster than full-source linear upscaling at 1.39 dB higher PSNR. Other assets have different quality-cost rankings. This is offscreen, fixed-view desktop data only; see the 1080p GPU report (`tools/mmtrain/CLUSTER_DECODER_GPU_MSAA_1080_BASELINE_20261122.md`) and 720p repeat (`tools/mmtrain/CLUSTER_DECODER_GPU_MSAA_BASELINE_20261122.md`).

The 13-asset SMAA follow-up (`tools/mmtrain/GPU_SMAA_SILHOUETTE_BAND_SCREEN_20261122.md`) uses the Bevy port and an independent supersampled reference. Full-source SMAA has higher LDR-FLIP than MSAA on all assets. A perfect correction in a two-pixel coarse-outline band covers 3.43% of pixels and removes 71.0% of squared error on average. It adds three assets to the set that outperform existing measured controls at the cut's GPU budget, before correction cost.

A post-hoc equal-GPU-p50 reanalysis of the existing 720p mixed-scene receipt finds one desktop signal: the edge-eligible cluster2+4x-MSAA arm clears the all-metric margin on 6/7 matched scene-views against the best time-matched full-source reconstruction arm and passes in two of three layouts. A counterexample regresses against full-source MSAA; the third layout has only one time match. The 5% p50 band is analysis of a pre-existing screen, not a complete-frame-time match. The capture script is absent from the worktree/history, so reproduce with a tracked capture harness before advancing. See the [protocol](tools/mmtrain/EQUAL_GPU_BUDGET_GEOMETRY_VS_AA_20261127_PROTOCOL.md), [report](tools/mmtrain/EQUAL_GPU_BUDGET_GEOMETRY_VS_AA_20261127.md), and [raw per-pair result](tools/mmtrain/EQUAL_GPU_BUDGET_GEOMETRY_VS_AA_20261127_RESULT.json).

A new Iris Xe/D3D12 capture with reconstructed inputs closed fixed cluster2 as
an equal-time candidate: its 4x-MSAA arm ran at 0.2485x the full-source 4x-MSAA
GPU-pass p50 and produced no pairs within the frozen 5% time tolerance. A
separate frozen per-instance mix screen found a narrow 10% target signal: seven
time-matched views and five PSNR/SSIM/LDR-FLIP passes across two layouts. This
advances only a conventional whole-instance LOD allocation control to an
asset-held-out development screen; it does not beat same-face QEM or
meshoptimizer and does not establish a method. Only two views matched source
4x MSAA; both met PSNR/SSIM non-regression limits but missed the frozen
FLIP-improvement threshold. The other seven were too fast for equal-time
quality decisions. All five passing views were against native or
half-resolution cubic reconstruction. The 20% variant matched one
layout only; the 30% variant had no time matches. All measurements use reused
assets, flat grayscale and offscreen GPU-pass timing. See the [instance-mix
result](tools/mmtrain/EQUAL_GPU_TIME_INSTANCE_MIX_VS_AA_RESULT_20261128.md),
[compact per-view receipt](tools/mmtrain/equal_gpu_time_instance_mix_capture_20261128.json),
[analysis](tools/mmtrain/equal_gpu_time_instance_mix_analysis_20261128.json),
and [frozen protocol](tools/mmtrain/EQUAL_GPU_TIME_INSTANCE_MIX_VS_AA_PROSPECTIVE_20261128.md).

The [half-resolution guide follow-up](tools/mmtrain/SILHOUETTE_GUIDE_FUSION_20261122.md) renders full source geometry at half resolution alongside a native-size component cut. Detail recovery lowers LDR-FLIP on 8/13 assets versus the cut alone, with a mean 1.358 ms GPU cost increase. Both fusion variants are dominated by an eligible control across LDR-FLIP, PSNR, and SSIM on every asset. Close the two tested variants.

The cached sparse native-resolution guide (`tools/mmtrain/SPARSE_SILHOUETTE_GUIDE_SCREEN_20261122.md`) retains 51.2% of source triangles on average and exactly reproduces the full guide within the outline band. Even with its fixed-view preparation amortized, it extends the measured FLIP frontier on 2/13 assets and misses the frozen gate. Close this cached two-pass configuration.

The million-triangle mixed-scene benchmark (`tools/mmtrain/MIXED_SCENE_BASELINES_20261122.md`) adds shared depth, distinct meshes, and two pinned meshoptimizer cluster cuts. Stock depth 2 with 4× MSAA beats the supplied QEM and component cuts on GPU p50 and FLIP in all nine views. The layout control (`tools/mmtrain/MIXED_SCENE_LAYOUT_CONTROL_20261122.md`) reverses the speed ranking on all views after applying common cache and fetch optimization, while depth 2 retains its quality advantage. Use both points in future baselines. The cuts submit different face counts, and stock depth 2 introduces nonmanifold edges on three meshes whose source exports had none.

The matched face-budget screen (`tools/mmtrain/MIXED_SCENE_FACE_BUDGETS_20261122.md`) keeps equal full-source fallbacks for ineligible assets. Stock has lower FLIP and higher PSNR/SSIM on all nine views at exact counts, within one face per asset, and in an edge-clean subset. Its exact-cohort paired medians are −0.00252 FLIP, +2.81 dB and +0.050 ms. Recomputing stock normals reduces its quality lead while keeping it ahead of QEM. Sampled surface distance is mixed. The same run remeasures optimized SMAA and both upscalers.

The whole-asset LOD allocation screen (`tools/mmtrain/MIXED_SCENE_LOD_ALLOCATION_20261122.md`) exhaustively scores 384 screened stock-depth assignments. Area allocation beats all GPU-time-eligible uniform controls in 9/9 views at each of three face caps. A profile fit on the other two scene views improves on area in only three view–cap pairs across 27, with zero median gain at the main cap. Close this fitted profile. Keep area selection with its archived coverage as a development comparator.

An earlier static per-instance probe found a small positive result for
bounding-rectangle greedy allocation, but it used a median 102,125 more
triangles. The completed [48-frame moving-camera follow-up](tools/mmtrain/DYNAMIC_INSTANCE_LOD_MOVING_20261123.md)
found that instance-area improves image metrics only while using 2.8–12.3%
more faces and 12.4–15.2% more GPU time. Under a per-frame matched face cap,
the instance oracle is unchanged on two scenes and slightly better on one, but
costs 2.00–5.13 ms GPU and 1.25–8.68 ms CPU selection time. This does not
establish a practical equal-cost or independent result; keep it as a
development control, not a contribution candidate.

Do not change the production format or rendering API until a frozen method improves the held-out quality/cost Pareto frontier over strong deterministic baselines, with topology and boundary constraints satisfied. A fresh licensed confirmation set is required for a publication claim. No mobile-device result or user study exists.

The Poly Haven confirmation set contains 30 eligible models across 25 slug-family groups and nine categories. A new contiguous region-blocked camera manifest with a 15-degree guard band supersedes only its old sampled-view split; the pool remains unscored, and its rendering source must be re-pinned before any future run. Scoring stays disabled until a method configuration passes a development gate. See the [original confirmation protocol](tools/mmtrain/POLYHAVEN_CONFIRMATION_PROTOCOL_20261125.md), [camera-split supplement](tools/mmtrain/POLYHAVEN_REGION_BLOCKED_VIEWS_20261128.md), and [pool report](tools/mmtrain/POLYHAVEN_CONFIRMATION_POOL_20261125.md).

The prior-art screen covers learned local refinement, differentiable mesh
simplification, split-and-rewire mesh generation, crack-free clustered HLOD
boundaries, and GPU out-of-core rendering. See the updated prior-art table in
[the learned-LOD research notes](MANYMESH_LEARNED_LOD_RESEARCH.md) and the
[ManyMesh prior-art screen](docs/manymesh/siggraph-prior-art-screen-20261123.md).
No optimized method is supported by both a defensible novelty boundary and
positive held-out results; the FSR pilot is blocked by its failed derivative
fidelity gate and has no candidate-quality result.

## Closed or unproven branches

- **Visibility proxies and shared traversal:** measured variants did not establish end-to-end gains over direct fine-mesh queries. Keep exactness checks distinct from a performance claim.
- **Partition repair and adjacent merges:** stronger controls and complete-work accounting left little or no robust improvement; these formulations are not current contribution candidates.
- **Image-filtered edge edits and camera-path scoring:** exact kernels and local checks exist, but quality advantage, total build cost, and novelty over prior image-driven simplification have not passed the gate. EdgeGrad already provides raster-loss gradients at mesh visibility edges; DiffSoup reconstructs budgeted triangle soups from multiview images. A rendered follow-up across four development units found mixed PSNR/SSIM/FLIP changes with asset-bootstrap intervals spanning zero, while construction took 4.5–15.1x QEM time (report (`tools/mmgeo/PATH_LOSS_RENDER_QUALITY_20261122.md`)). On Torus, allowing newly created edges improved the fitted view but increased held-out 13-view filtered error 65.68x at a 1.39% face reduction ([matched controls](tools/mmgeo/DYNAMIC_RECAPTURE_FULLPOOL_AUDIT_20261116.md)). The 4% Monkey cache replication also remains 3.82x slower than QEM and ties its held-out geometry-proxy quality. See the [filtered-boundary novelty update](MANYMESH_FILTER_AWARE_SIMPLIFICATION.md#2026-11-22-prior-art-update); this line is historical and is not the active implementation queue.
- **ReSTIR-LoD and ray-tracing combinations:** prior-art and feasibility screens did not produce a validated candidate. Wang et al.'s full SIGGRAPH 2026 paper now directly establishes UV-mapped temporal ReSTIR reuse across topology-changing LoD, under one LoD per object per frame. This further closes broad temporal-LOD claims; it remains a path-tracing method, separate from the active raster mesh-fitting question. See the [prior-art screen](docs/manymesh/siggraph-prior-art-screen-20261123.md) and [detailed ReSTIR correction](tools/mmgeo/RESTIR_MIXED_CUT_PRIOR_ART_CORRECTION_20261117.md). The current scope is rasterized mesh processing.
- **Learned image ranking and super-resolution:** the small learned configurations lost to their validation baselines; this does not rule out learned mesh refinement generally.
- **Dynamic LOD profile:** the shared profile improves the custom temporal finite-difference diagnostic but has no reliable framewise PSNR gain and regresses silhouette IoU. The two-path CGVQM-5 screen has a mean paired delta of -0.0590 (95% asset-bootstrap CI [-0.1476, +0.0424]), with 4/13 assets improved; it does not provide a reliable perceptual gain. These reused assets and the synthetic grayscale renderer do not validate a novel method. CGVQM screen (`tools/mmmetrics/CGVQM_DYNAMIC_LOD_SCREEN_20261122.md`) and temporal diagnostic (`tools/mmtrain/DYNAMIC_LOD_TEMPORAL_DIAGNOSTIC_20261122.md`).
- **Memory-bounded DAG construction:** generic external-memory continuous LOD hierarchy construction with an adjustable memory cap is established prior art. Derzapf et al. (VMV 2010) also cover file-backed view-dependent progressive updates and bounded per-frame transfer. A partial strict-gate cut remains only an untested engineering question and needs faithful construction and runtime-streaming baselines before further investment. Prior-art and experiment screen (`tools/mmgeo/ON_DEMAND_DAG_BUILD_MEMORY_SCREEN_20261118.md`).

## Dated experiment index

The links below preserve the detailed reports referenced by the earlier roadmap. Negative findings and failed cases are documented alongside successful checks.

### 2026-11-15: visibility, partition, and topology controls

- [Fused patch visibility cost gate](tools/mmgeo/FUSED_PATCH_VISIBILITY_COST_GATE.md)
- [Visibility-query BVH cost gate](tools/mmgeo/VISIBILITY_QUERY_BVH_COST_GATE.md)
- [Edit-derived visibility support preflight](tools/mmgeo/EDIT_VISIBILITY_SUPPORT_PREFLIGHT.md)
- [Proxy visibility cost gate](tools/mmgeo/PROXY_VISIBILITY_COST_GATE.md)
- [Mixed-LOD ReSTIR measure screen](tools/mmgeo/RESTIR_MIXED_LOD_MEASURE_SCREEN.md)
- [Seam-contract merge control](tools/mmgeo/SEAM_CONTRACT_MERGE_CONTROL.md)
- [Adjacent-merge counterfactual](tools/mmgeo/ADJACENT_MERGE_COUNTERFACTUAL.md)
- [Fixed-boundary QEM control](tools/mmgeo/FIXED_BOUNDARY_QEM_CONTROL.md)
- [Partition QEM exhaustion](tools/mmgeo/PARTITION_QEM_EXHAUSTION.md)
- [Partition boundary floor preflight](tools/mmgeo/PARTITION_BOUNDARY_FLOOR_PREFLIGHT.md)
- [OBJ contract floor audit](tools/mmgeo/OBJ_CONTRACT_FLOOR_AUDIT.md)
- [SIGGRAPH literature delta](tools/mmgeo/SIGGRAPH_2027_LITERATURE_DELTA_20261115.md)
- [Appearance compensation results](tools/mmgeo/APPEARANCE_COMPENSATION_RESULTS.md)
- [Camera-event certificate preflight](tools/mmgeo/CAMERA_EVENT_CERTIFICATE_PREFLIGHT.md)
- [Dynamic GPU related work](tools/mmgeo/RELATED_WORK_DYNAMIC_GPU.md)
- [Appearance compensation protocol](tools/mmgeo/APPEARANCE_COMPENSATION_PROTOCOL.md)
- [Appearance compensation v1 stop decision](tools/mmgeo/APPEARANCE_COMPENSATION_V1_STOP.md)
- [Normal-transfer attribution](tools/mmgeo/NORMAL_TRANSFER_ATTRIBUTION.md)
- [Appearance recoverability preflight](tools/mmgeo/APPEARANCE_RECOVERABILITY_PREFLIGHT.md)
- [Progressive image protocol](tools/mmgeo/PROGRESSIVE_IMAGE_PROTOCOL.md)
- [Shading controls](tools/mmgeo/SHADING_CONTROLS.md)
- [Normal-offset protocol](tools/mmgeo/NORMAL_OFFSET_PROTOCOL.md)
- [Contour-visibility ablation](tools/mmgeo/CONTOUR_VISIBILITY_ABLATION.md)
- [Source-contour control](tools/mmgeo/SOURCE_CONTOUR_CONTROL.md)
- [Progressive baseline](tools/mmgeo/PROGRESSIVE_BASELINE.md)
- [Real-candidate interactions](tools/mmgeo/REAL_CANDIDATE_INTERACTIONS.md)
- [Direct complementary results](tools/mmgeo/DIRECT_COMPLEMENTARY_RESULTS.md)
- [Complementary-geometry protocol](tools/mmgeo/COMPLEMENTARY_GEOMETRY_PROTOCOL.md)
- [Complementary-geometry results](tools/mmgeo/COMPLEMENTARY_GEOMETRY_RESULTS.md)
- [Raster-placement protocol](tools/mmgeo/RASTER_PLACEMENT_PROTOCOL.md)
- [Depth-candidate protocol](tools/mmgeo/DEPTH_CANDIDATE_PROTOCOL.md)
- [Depth-candidate results](tools/mmgeo/DEPTH_CANDIDATE_RESULTS.md)
- [Fragment-transaction results](tools/mmgeo/FRAGMENT_TRANSACTION_RESULTS.md)
- [Bounded-collapse protocol](tools/mmgeo/BOUNDED_COLLAPSE_PROTOCOL.md)
- [Discrete filter energy](tools/mmgeo/DISCRETE_FILTER_ENERGY.md)
- [Filtered-boundary experiment](tools/mmgeo/FILTERED_BOUNDARY_EXPERIMENT.md)
- [Filter-aware simplification overview](MANYMESH_FILTER_AWARE_SIMPLIFICATION.md)

### 2026-11-16: budget, dynamic recapture, and interaction screens

- [Target-budget frontier pilot](tools/mmgeo/TARGET_BUDGET_FRONTIER_PILOT_20261116.md)
- [Target-budget oracle control](tools/mmgeo/TARGET_BUDGET_ORACLE_SCREEN_CONTROL_20261116.md)
- [Target-budget resource oracle](tools/mmgeo/TARGET_BUDGET_RESOURCE_ORACLE_20261116.md)
- [Multi-collapse interaction audit](tools/mmgeo/MULTI_COLLAPSE_INTERACTION_AUDIT_20261116.md)
- [Dynamic recapture audit](tools/mmgeo/DYNAMIC_RECAPTURE_AUDIT_20261116.md)
- [Dynamic recapture full-pool audit](tools/mmgeo/DYNAMIC_RECAPTURE_FULLPOOL_AUDIT_20261116.md)
- [Tangent-frame PBR novelty audit](tools/mmgeo/TANGENT_FRAME_PBR_NOVELTY_AUDIT_20261116.md)
- [ReSTIR-LoD UV transport preflight](tools/mmgeo/RESTIR_LOD_UV_TRANSPORT_PREFLIGHT_20261116.md)
- [ReSTIR reuse-aware LOD hypothesis](tools/mmgeo/RESTIR_REUSE_AWARE_LOD_HYPOTHESIS_20261116.md)
- [Screen-batch support audit](tools/mmgeo/SCREEN_BATCH_SUPPORT_AUDIT_20261116.md)
- [Batch-support schedule builder](tools/mmgeo/make_batch_support_schedule.py)
- [Batch-support audit summarizer](tools/mmgeo/summarize_batch_support_audit.py)
- [Multi-collapse cross-asset audit](tools/mmgeo/MULTI_COLLAPSE_INTERACTION_CROSS_ASSET_20261116.md)
- [Shared-parent alternatives audit](tools/mmgeo/SHARED_PARENT_ALTERNATIVES_AUDIT_20261116.md)

### 2026-11-17: ReSTIR-LoD and mixed-cut novelty checks

- [ReSTIR overlap-matching preflight](tools/mmgeo/RESTIR_OVERLAP_MATCHING_PREFLIGHT_20261117.md)
- [ReSTIR visibility-matching screen](tools/mmgeo/RESTIR_VISIBILITY_MATCHING_SCREEN_20261117.md)
- [Mixed-group cut frontier](tools/mmgeo/MIXED_GROUP_CUT_FRONTIER_20261117.md)
- [Quality-gate partition novelty screen](tools/mmgeo/QUALITY_GATE_PARTITION_NOVELTY_SCREEN_20261117.md)
- [Per-ray LOD/ReSTIR novelty screen](tools/mmgeo/PER_RAY_LOD_RESTIR_NOVELTY_SCREEN_20261117.md)
- [ReSTIR mixed-cut prior-art correction](tools/mmgeo/RESTIR_MIXED_CUT_PRIOR_ART_CORRECTION_20261117.md)
- [ReSTIR CPU weight screen](tools/mmgeo/RESTIR_CPU_WEIGHT_SCREEN_20261117.md)
- [ReSTIR CPU direct-visibility screen](tools/mmgeo/RESTIR_CPU_DIRECT_VISIBILITY_SCREEN_20261117.md)
- [ReSTIR nested-LOD geometry screen](tools/mmgeo/RESTIR_NESTED_LOD_GEOMETRY_SCREEN_20261117.md)
- [ReSTIR tail-risk LOD candidate](tools/mmgeo/RESTIR_TAIL_RISK_LOD_CANDIDATE_20261117.md)
- [ReSTIR reservoir risk-hook audit](tools/mmgeo/RESTIR_RESERVOIR_RISK_HOOK_AUDIT_20261117.md)
- [Research decision](tools/mmgeo/RESEARCH_DECISION_20261117.md)
- [Camera-orbit sampling summarizer](tools/mmgeo/summarize_camera_orbit_sampling.py)

### 2026-11-18 to 2026-11-19: camera paths and learned scheduling

- [Spatial-retry local frontier audit](tools/mmgeo/SPATIAL_RETRY_LOCAL_FRONTIER_AUDIT_20261118.md)
- [Adaptive camera-path ranking screen](tools/mmgeo/ADAPTIVE_CAMERA_PATH_RANKING_SCREEN_20261118.md)
- Filtered depth-envelope events (`tools/mmgeo/FILTERED_DEPTH_ENVELOPE_EVENTS_20261119.md`)
- Closed hybrid learned path-loss screen ([report](tools/mmgeo/HYBRID_LEARNED_PATH_LOSS_20261119.md),
  [audit script](tools/mmgeo/audit_path_loss_residual_hybrid.py))
- Exact strict cut-frontier oracle (`tools/mmgeo/EXACT_STRICT_CUT_FRONTIER_ORACLE_20261119.md`)
- Exact cut-frontier audit script (`tools/mmgeo/audit_exact_cut_frontier_oracle.py`)
- Memory-capped learned DAG synthesis (`tools/mmgeo/LEARNED_MEMORY_CAPPED_DAG_SYNTHESIS_20261119.md`)
- Oracle-guided DAG scheduler probe (`tools/mmgeo/probe_oracle_guided_dag_scheduler.py`)
- Slack-aware cut scheduler probe (`tools/mmgeo/probe_slack_aware_cut_scheduler.py`)

## Next gate

The shared-position CPU fit across three selected cuts also failed its frozen
quality gate against fitted exact-face controls. This does not make the broader
final-AA/upscaler hierarchy question a result: the screen used one reused train
asset, a CPU sampling proxy, and did not fit every legal cut or transition. The
confirmation set remains unscored, and all three CPU fitting configurations
tested so far have failed development gates.

Do not continue the tested rank-8/16/30 polynomial decoder configurations. The default current-source audit produced no legal exact-face stock pair. A follow-up 48-build parameter sweep recovered two exact-face, topology-valid pairs across two reused validation assets; both lost to stock cluster LOD on all reported image metrics. This is a small negative quality screen, not evidence that every parameterization loses. The saved-graph oracle found legal under-cap cuts on 5/8 assets, yet all scored legal cuts lost to stock; rendered reranking of 44 legal cuts improved geometric selection on two assets but both selected and pool-best cuts lost on all five feasible assets. A legality fix alone is insufficient. See the parameter sweep (`tools/mmtrain/CURRENT_SOURCE_CLUSTERLOD_PARAMETER_SWEEP_20261123.md`), fixed-default audit (`tools/mmtrain/CURRENT_SOURCE_CLUSTERLOD_AUDIT_20261123.md`), historical cut audit (`tools/mmgeo/HISTORICAL_CUT_TOPOLOGY_AUDIT_20261122.md`), and reranking report (`tools/mmgeo/SAVED_CUT_VIEW_RERANK_20261122.md`). The current cone-risk selector screen also failed to produce equal-face, geometry-distinct outputs; it is closed as a contribution candidate. The independent nvdiffmodeling placement baseline is not an active candidate. It may be run later to complete that specific comparator, if suitable CUDA compute and cleared assets are available; it is not a prerequisite for the already completed local fitting falsifications.
A separate same-face whole-mesh meshoptimizer control screen has three eligible under-cap pairs across two reused assets: two neighboring levels improve on one asset, while the second asset regresses on all image metrics. The only eligible QEM pair also regresses. This is mixed pilot evidence, not held-out generalization or a comparison with stock cluster cuts; see the matched-face report (`tools/mmtrain/CURRENT_SOURCE_MATCHED_FACE_CONTROLS_20261123.md`).

A current-source screen on previously used Stanford Lucy adds a negative development result: the DAG floor is 48.50% of source faces, so a requested 30% budget is infeasible, and the three reachable cuts lose to exact-face QEM and meshoptimizer on all listed static image metrics. Lucy is already contaminated for confirmation use. See the screen report (`tools/mmtrain/LUCY_CURRENT_SOURCE_QUALITY_SCREEN_20261123.md`) and asset reuse audit (`docs/manymesh/confirmation-asset-screen-20261123.md`). Do not count this as an independent test or a generalization result.

A current-source Monkey diagnostic now uses the original 15,744-face OBJ as reference rather than a DAG cut. Its three requested budgets measured 25.8%-34.8% silhouette-error share. Exact directed-edge matching flagged every cut, but a retrospective coordinate map matched all 168 oriented boundary edges within 0.52 float32 epsilon at unit radius; sampled curve deviation was at most 6.08e-8 and relative boundary-length error was 3.3e-9. Eligible exact-face controls beat the cuts on image metrics. This resolves the reference ambiguity for this diagnostic, but does not establish a preregistered boundary criterion or a held-out result. See the report (`tools/mmtrain/MONKEY_ORIGINAL_SOURCE_DIAGNOSTIC_20261123.md`), image-quality receipt (`tools/mmtrain/monkey_source_reference_diagnostic_20261123.json`), and curve audit (`tools/mmtrain/monkey_boundary_curve_audit_20261123.json`). The DamagedHelmet lead also failed the strict topology gate before image scoring; see the asset screen (`tools/mmtrain/DAMAGED_HELMET_TOPOLOGY_GATE_20261123.md`).

The node-level cone-risk selector has now been built and run on the 12 repository OBJ fixtures at requested ratios 0.3, 0.5, and 0.7. All 108 candidate PLY counts match their headers, but the screen found zero equal-face, geometry-distinct candidates; no AA image-quality metrics were scored, and Idea 3 is closed under this implementation. See the budget screen (`tools/mmgeo/CONTOUR_SELECTOR_BUDGET_SCREEN_20261123.md`) and raw receipt (`tools/mmgeo/contour_budget_screen_20261123.json`). The frozen nvdiffmodeling-based fixed-topology placement control remains unrun: the host has CPU-only PyTorch and no CUDA runtime. It is not a faithful reproduction of Hasselgren et al. or an asset-generalization test. Do not implement the constrained DAG optimizer until this control can run on hash-pinned, redistribution-cleared inputs. Test geomorphing only if moving-camera evidence shows a meaningful transition artifact; it is not a standalone novelty claim. Freeze assets, views, metrics, exclusion rules, and practical-effect margins in advance; the reused 32-asset test split is not assumed clean. See the [research direction](SIGGRAPH_2027_DIRECTION.md), cluster-LOD baseline screen (`tools/mmtrain/UPSTREAM_CLUSTERLOD_SCREEN_20261122.md`), cut-feasibility audit (`tools/mmgeo/HISTORICAL_CUT_TOPOLOGY_AUDIT_20261122.md`), rendered reranking report (`tools/mmgeo/SAVED_CUT_VIEW_RERANK_20261122.md`), and prior-art review (`docs/manymesh/siggraph-prior-art-screen-20261123.md`). Production integration, mobile claims, and a perceptual claim each require separate evidence gates.
