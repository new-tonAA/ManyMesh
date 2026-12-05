# ManyMesh experiment gates

Updated 2026-12-14. **The base cut deficit remains the open research question.**
BC-1 measured the cost of the static seam contract. BC-2 measured a separate
node quota penalty. The remaining equal-face gap motivates a placement control.
The published SIGGRAPH 2027 schedule lists the submission form for 21 January,
the paper for 28 January, and checksum upload/conflicts/review commitment for
29 January 2027, all at 22:00 UTC. Peer-reviewed papers published after 14
December generally do not trigger a missing-comparison rejection, but work
that influenced the submission must still be cited.
The review period begins 14 January; the public ManyMesh repository identifies
its owner and must not be linked in a double-blind submission. See the
[official call](https://s2027.siggraph.org/program/technical-papers/) and
[anonymity policy](https://s2027.siggraph.org/anonymity-policy/). The schedule
does not relax the evidence gate.

The latest official-ClusterLOD screens now close the remaining simple spatial
repairs: disjoint parent grouping removed overlapping refinement links, and
boundary-preserve simplification removed duplicate/non-manifold mixed cuts.
The exact 1,337-face boundary-preserve candidate still lost 0.7695 dB mean
PSNR and was 8.11% slower than matched meshoptimizer on Iris Xe/D3D12. Keep
this as a negative topology-versus-quality control; do not reopen it with
another partition, boundary weight, or ratio sweep. See the [boundary-preserve
screen](tools/mmgeo/CLUSTERLOD_BOUNDARY_PRESERVE_SCREEN_20261214.md).

## Quality-constrained cost-aware cut: the only active performance candidate

The current direction is now performance-first. The candidate keeps the
official meshoptimizer v1.3 hierarchy and every legal group boundary fixed,
then chooses a runtime cut by the measured marginal cost of each refinement.
The score is quality loss per cost unit, where cost will be reported separately
for triangle/binning work, vertex work, bytes, CPU selection, and complete GPU
frame time. A cut is eligible only when its held-out LDR-FLIP and silhouette
error are no worse than the official cut by the predeclared margin. The
controller may therefore spend geometry where it buys the most quality under a
fixed quality floor, rather than claiming a PSNR gain.

The development comparator is the unmodified meshoptimizer v1.3 cut at the
same camera path and quality floor, with QEM and the current ManyMesh cut kept
as additional controls. The first screen will use the existing eight BC-16
assets for development only, then a frozen untouched asset set if the gate
passes. The pass condition is a paired reduction in complete GPU frame time or
vertex/triangle bandwidth with non-inferior FLIP, silhouette error, SSIM and
topology/boundary validity. Equal static faces, an offline quota replay, or a
software-renderer time result cannot pass this gate. A real hardware GPU is
required for the performance claim, and a phone is required before making a
mobile claim.

This is a hypothesis, not a SIGGRAPH contribution yet. If the controller does
not reduce measured cost at the fixed quality floor against official v1.3, the
candidate closes and the project remains a benchmark/negative-result study.

The first calibration-derived mixed-instance screen now supplies a local
development pass: an isolated LDR-FLIP sensitivity prepass set the source
retention rule, and the resulting scale-threshold policy was 5.36% and 8.18%
faster in two dense Iris Xe repeats while losing only 0.0083 dB PSNR and adding
0.000050 FLIP. This is not held-out confirmation or a complete-frame result.
The next experiment must repeat the prepass and policy on a new licensed asset
split, include CPU selection/upload/presentation cost, and compare against
QEM/meshoptimizer and the declared AA controls before this line can advance.
See the [policy screen](tools/mmgeo/SCALE_SENSITIVITY_MIX_POLICY_SCREEN_20261205.md).

The first migration check is deliberately recorded as unresolved: on the
independent `display-wall` scene, the default sensitivity rule failed the image
floor, while a declared absolute FLIP floor recovered quality but straddled the
5% cost margin in two long repeats (`-4.7552%`, `-5.4837%`). Do not promote a
threshold sweep or call this a SIGGRAPH result. The next gate is a new licensed
split with complete selection/upload/presentation cost and a predeclared floor.
See the [display-wall transfer record](tools/mmgeo/SCALE_SENSITIVITY_DISPLAY_WALL_TRANSFER_20261205.md).

The frozen follow-up is an area-aware cap, not a threshold sweep: with
reference scale `0.48`, absolute FLIP floor `0.000100`, and exponent `2`, it
passed two display-wall development repeats but reduced to the failed default
on layered-aisles. The next gate must test this exact rule on an untouched
licensed split and include complete selection/upload/presentation cost; do not
promote the single-scene speedup. See the [area-policy record]
(tools/mmgeo/SCALE_SENSITIVITY_AREA_POLICY_SCREEN_20261205.md).

The first no-recalibration transfer is closed: mixed-scale-derived caps applied
to display-wall were 6.30% faster but failed the image floor by -0.066155 dB
PSNR and +0.00035373 FLIP. A surviving candidate must learn or measure its
quality model on calibration assets and then pass a separately licensed,
scene-held-out set without changing the rule.

Keeping every unseen asset at source protects the image floor but is not a
stable cost win; the two display-wall repeats were -7.69% and -3.21%. A small
face-count fallback was only -1.04% and worsened FLIP, closing that shortcut.

The geometry-only area-loss predictor transfers image quality to both scenes,
but not a stable GPU saving. The next candidate must add a measured cost
feature (tile fan-out, vertex work, or bytes) without losing this quality
transfer; otherwise this remains a negative quality-model result.

The isolated-cost safety control is closed: requiring positive source-to-cluster
GPU saving per eye preserved quality but still failed the layered-aisles cost
gate. The next cost feature must be scene-level (draw count, tile fan-out, or
vertex work), not another isolated asset timing rule.

Single-asset scene marginals are also closed: they are non-additive and mostly
slower because each coarse subset adds a split draw. The next implementation
must select a combined cut and measure its complete scene cost directly.

The fixed-tree rechecks already close the two cheapest proxy variants: the
stored cut is the exact minimax projected-error cut, and a bounding-sphere tile
fan-out proxy produces only a monotone trade. See the [tree optimum recheck](tools/mmgeo/TREE_CUT_OPTIMUM_RECHECK_20261203.md)
and [cost-frontier recheck](tools/mmgeo/TREE_COST_FRONTIER_RECHECK_20261203.md).
The existing mixed-detail controls also fail the fixed quality-and-cost floor
against meshoptimizer; see the [quality-cost screen](tools/mmtrain/QUALITY_COST_FLOOR_SCREEN_20261203.md).
The legal-cut solver is now executable with injectable per-node quality and
cost receipts; its triangle-proxy pilot is documented in the [selector pilot](tools/mmgeo/QUALITY_COST_SELECTOR_PILOT_20261203.md).
The first whole-asset per-node receipt preflight materialized all 159 targets
of the saved armchair DAG and checked them on Iris Xe/D3D12. Its equal-face
stored cut was 6.32 dB below the normal-parity meshoptimizer control, with
+0.00523 mean FLIP and +7.87% p50 GPU time. An older zero-normal receipt is
excluded as incomparable. This validates the receipt plumbing but closes no new
official-hierarchy method; the [preflight report](tools/mmgeo/NODE_QUALITY_FRONTIER_PREFLIGHT_20261204.md)
records the distinction and raw hashes.
The pinned upstream ClusterLOD demo has also been instrumented in a research
copy to export its group/cluster refinement graph. Its native level-one cut
was 2.995 dB below the normal-parity fair meshoptimizer control and 6.77%
slower; this is an input/export preflight, not the active controller result.
For the checked armchair, the graph is a whole-asset level chain rather than
independent spatial groups, so legal mixed-cut selection still needs a
partitioned hierarchy with crack-free boundaries. See the [official ClusterLOD
preflight](tools/mmgeo/OFFICIAL_CLUSTERLOD_LEVEL_PREFLIGHT_20261204.md).
The subsequent partitioned/disjoint research copy and its boundary-preserve
follow-up supplied that topology test: the graph became independently
refinable and the exact 1,337-face frontier became topology-valid, but it lost
0.7695 dB mean PSNR and was 8.11% slower than stock. That construction is now
closed; a future experiment must change hierarchy geometry or objective rather
than repeat boundary or partition tuning.
The first software-only metric plumbing is recorded in the [quality preflight](tools/mmgeo/QUALITY_PREFLIGHT_20261204.md)
and carries no hardware-cost claim.
The first multi-threshold image-quality curve is recorded in the [threshold-cut calibration](tools/mmgeo/QUALITY_CURVE_20261204.md).
The first Iris Xe/D3D12 same-face hardware comparison closes the tested
threshold/ratio variant against meshoptimizer; see the [hardware quality-cost curve](tools/mmgeo/HARDWARE_QUALITY_COST_CURVE_20261204.md).
The next implementation is a worst-view quality-floor selector: every
calibration view must stay under its declared loss floor before a cheaper cut
is admitted. Its executable contract and smoke test are recorded in the
[multi-view selector report](tools/mmgeo/MULTIVIEW_QUALITY_FLOOR_SELECTOR_20261204.md);
the three-view Iris Xe calibration rejects the old ratio cut but does not yet
exercise the new selector on untouched assets; see the [hardware calibration](tools/mmgeo/MULTIVIEW_HARDWARE_QUALITY_FLOOR_CALIBRATION_20261204.md).
Two frozen PolyHaven entries now extend the matched-face screen with normal
parity: `bronze_ray_statue` loses 7.3305 dB mean PSNR while being 1.66% slower,
and `chinese_armchair` loses 5.8709 dB while being 4.16% slower. These close the current DAG/ratio
implementation on two new assets, but they do not supply per-node receipts for
the still-unvalidated worst-view selector. See the [bronze-ray report](tools/mmgeo/MULTIVIEW_HARDWARE_UNTOUCHED_BRONZE_RAY_20261205.md)
and [armchair report](tools/mmgeo/MULTIVIEW_HARDWARE_UNTOUCHED_CHINESE_ARMCHAIR_20261205.md).
The 150-node single-replacement neighborhood around the armchair cut also
produced 0/150 quality passes; its fastest candidate was 2.49% slower and its
best PSNR candidate remained 1.58 dB behind meshoptimizer. This closes local
cut selection changes, while preserving the distinction from a genuinely new
hierarchy and from additive per-node receipts.
A 64/64 cluster partition changed the graph to 178 nodes but still scored
32.40 dB at 1,337 faces and was 4.83% slower than meshoptimizer. Cluster-size
alone is therefore closed; a remaining candidate must change the construction
objective rather than only the partition limits.
The finite follow-up grid is also closed: 32/32 reached 1,337 faces but scored
32.4005 dB and was 3.39% slower, while 256/256 selected 1,335 faces and failed
the matched-face eligibility check. No quality claim is made for the latter;
see the [32/32 and 256/256 screen](tools/mmgeo/MULTIVIEW_HARDWARE_CLUSTER32_256_CHINESE_ARMCHAIR_20261205.md).
The stock normal-cone clustering option also failed at 1,335 matched faces:
5.8005 dB below meshoptimizer and 1.60% slower. Close this as a baseline;
the next candidate must change the construction objective or geometry. See the
[cone-weight screen](tools/mmgeo/MULTIVIEW_HARDWARE_CONE_WEIGHT_CHINESE_ARMCHAIR_20261206.md).
A frozen `dag-group=2,4,8,16` screen on the same armchair then produced the
same normalized 1,337-face geometry for every grouping. It therefore changes
neither static quality nor raster geometry cost; MMB byte differences were not
measured as a complete streaming or frame-time result. Close grouping-only
construction and do not count it as a new method. See the [grouping screen](tools/mmgeo/DAG_GROUPING_ARMCHAIR_SCREEN_20261205.md).
A contour-aware exact-budget DP over the saved DAG then improved FLIP against
the weak ManyMesh cut but remained 0.6556 dB below meshoptimizer, worsened
silhouette XOR by 0.000392, and was 5.30–6.88% slower in two runs. Close this fixed proxy
configuration; the signal does not pass the all-metric quality/cost gate. See
the [contour-aware screen](tools/mmgeo/CONTOUR_AWARE_DAG_ARMCHAIR_SCREEN_20261205.md).
A multi-budget armchair extension then tested uniform ratios 0.55, 0.60, and
0.65; all were slower than the 1,337-face meshoptimizer control, and ratio
0.65 still lost 0.3982 dB mean PSNR while being 5.63% slower. Close this
uniform-ratio extension; it does not exercise the per-node worst-view selector.
See the [ratio extension](tools/mmgeo/MULTIVIEW_HARDWARE_RATIO_EXTENSION_CHINESE_ARMCHAIR_20261204.md).
The same protocol on the CC-BY GlassBrokenWindow development asset also loses
to same-face meshoptimizer by 2.48 dB mean PSNR and is 2.15% slower after
matched normals; see
the [cross-asset screen](tools/mmgeo/MULTIVIEW_HARDWARE_CROSS_ASSET_20261204.md).
The same asset's historical 491-face CPU exception also loses by 2.71 dB mean
PSNR under hardware rendering, so it cannot reopen the old ratio line.
An index-only meshoptimizer vertex-cache reorder kept quality identical but
was 0.73% slower at p50 in a longer Iris Xe run; close that engineering
control as well. See the [reorder screen](tools/mmgeo/INDEX_CACHE_REORDER_SCREEN_20261204.md).
A repeated 33-draw versus one-draw armchair isolation changed p50 by only
0.26% with identical geometry, so a global-root draw-count shortcut also misses
the 5% gate. See the [global-root proxy](tools/mmgeo/MULTIDRAW_GLOBAL_ROOT_PROXY_CHINESE_ARMCHAIR_20261204.md).
An exact unique-vertex/binning proxy on three stored graphs found no strictly
dominating legal threshold cut, so it also cannot be used to claim a free
performance win. See the [vertex/binning frontier screen](tools/mmgeo/CUT_VERTEX_BIN_FRONTIER_20261204.md).
The BC-18 global-locked quality construction was also rendered at an exact
6,204-face budget on `rock_09`. Two frozen Iris Xe/D3D12 offscreen runs were
3.16% to 5.12% slower than official cluster v1.3, and global-locked lost
0.1721 dB mean PSNR and 0.000695 mean SSIM. Its small FLIP/silhouette changes
did not pass the all-metric floor. Close this construction as a performance
candidate; the harness is not a complete-frame measurement and it does not
supply the missing per-node receipts for the active selector. See the
[hardware screen](tools/mmgeo/BC18_GLOBAL_LOCKED_HARDWARE_SCREEN_20261204.md).
BC-20 lowered the target of the boundary-locked global v1.3 solve on `rock_09`;
the 0.58% and 2.51% reductions both failed the quality/cost gate, while the
unrestricted whole-mesh control remained a baseline-only trade. See the
[BC-20 result](tools/mmtrain/BASE_CUT_BC20_RESULT_20261204.md).
The eight-asset BC-20 extension passed on only 1/8 assets and averaged
−0.562 dB PSNR for the locked arm, so lower-budget boundary locking is closed
as a stable candidate. See the [cross-asset screen](tools/mmtrain/BASE_CUT_BC20_CROSS_ASSET_20261204.md).

## Operator floor dominates the standard FSR1 metric: measurement gate passed

A frozen exact decomposition on the same 21 reused models / 16 source groups
separated the upscaler's own error (`FSR1(full detail)` against the
full-resolution reference) from the LOD-induced error (candidate against
`FSR1(full detail)`). All 336 runs / 4,032 images were captured on the expected
Iris Xe adapter with one camera manifest per asset/distance, the algebra closes
to a 5.7e-16 relative residual, and 1,512 view/arm pairs reproduce the bound
prior receipt to 0.0021 dB mean / 0.215 dB max. The floor is 22x to 406x the LOD
term (median 113x, all 21 assets above 10x). Against an operator-consistent reference the operator keeps
68%-91% of the native cross-method magnitude and restores the native asset-level
ordering in 18 of 21 assets; the standard metric matches in 5 of 21 with 50.8%
pairwise agreement. The previously reported +3.989 dB / +6.849 dB interaction
correlates 0.9999 with the negation of the native delta, so it records the
operator removing sensitivity, not favouring ManyMesh. **Consequence: close the
"operator destroys LOD signal" reading, treat the standard post-FSR target as an
invalid optimization objective at this sample size, and re-target the open
question to the base cut deficit (4.23 dB behind QEM and 6.76 dB behind
meshoptimizer at exact face count natively).** This is a measurement and protocol
result; it establishes no method and revives no closed configuration. See the
[protocol](tools/mmtrain/OPERATOR_FLOOR_DECOMPOSITION_PROTOCOL_20261201.md),
[result](tools/mmtrain/OPERATOR_FLOOR_DECOMPOSITION_RESULT_20261201.md),
[receipt](tools/mmtrain/operator_floor_decomposition_20261201.json), and
[derived statistics](tools/mmtrain/operator_floor_decomposition_20261201_DERIVED.json).

## BC-1. Static seam penalty measured

On the 21-model Iris Xe development cohort, static seam locks cost the same
QEM solver 1.539 dB PSNR [1.261, 1.849]. This falls between the frozen small
and large penalty regions. The locked solver still leads the ManyMesh cut
by 6.159 dB [5.113, 7.228] with lower LDR-FLIP on all 21 models. See the
[protocol](tools/mmtrain/BASE_CUT_BC1_PROTOCOL_20261202.md) and
[result](tools/mmtrain/BASE_CUT_BC1_RESULT_20261202.md).

## BC-2. Node quota penalty measured on the eligible subset

The archive's directed interfaces recover source ownership for 19 models.
Sixteen also meet every node quota and topology check. Relative to global
allocation under the same seam contract, the original quotas cost 0.983 dB
PSNR [0.549, 1.425]. The quota-matched control still led ManyMesh by 5.489 dB
[4.557, 6.547] on the eligible subset. Leave the whole-cohort decision open.
The ManyMesh output uses original source positions much more often.
See the [BC-2 result](tools/mmtrain/BASE_CUT_BC2_RESULT_20261202.md).

## BC-3. Endpoint restriction measured

All 16 BC-2 eligible models also reached all 683 frozen node quotas with
endpoint-only QEM. Against free placement, endpoint restriction cost
0.853 dB [0.615, 1.100], an intermediate effect under the frozen rule.
Endpoint QEM still led the ManyMesh cut by 4.636 dB [3.801, 5.540] and
trailed archived meshoptimizer by 3.226 dB [2.302, 4.167]. Next, isolate
collapse ranking or intermediate-level constraints under fixed final quotas.
The full evidence gate for a new method remains open.
See the [BC-3 result](tools/mmtrain/BASE_CUT_BC3_RESULT_20261202.md).

## BC-4. One quadric restart has a small effect

All 16 endpoint-only model pairs met the final quota checks at 640×360
4× MSAA on Iris Xe. A halfway restart from current surface planes changed
PSNR by +0.109 dB [-0.014, +0.261], inside the frozen ±0.5 dB band.
Close the single-restart explanation under this protocol.
See the [BC-4 result](tools/mmtrain/BASE_CUT_BC4_RESULT_20261202.md).

## BC-5. Actual intermediate schedule gave mixed results

At 640×360 4× MSAA on Iris Xe, the staged arm gained 0.543 dB on Iceplant
and lost 0.562 dB on Ottoman versus direct endpoint QEM at the same
node quotas. Iceplant retained one shared native node. Ottoman replayed
all 66 stages including six merges. Both schedules trail global stock
meshoptimizer at exact total faces. See the
[BC-5 result](tools/mmtrain/BASE_CUT_BC5_RESULT_20261203.md).

## BC-6 and BC-7. The stock gap shrinks under shared constraints

At the same final node quotas and internal partitions, the strict
contract rejects all 16 stock outputs. A separate compatibility audit
admits 12 without changing the indices or the quotas, and rejects
genuine edge and face conflicts. The subset comparison finds +0.336 dB
PSNR [−0.034, +0.821] and worse FLIP versus endpoint QEM. Global
stock still leads by 3.244 dB at equal total faces. See the
[strict test](tools/mmtrain/BASE_CUT_BC6_RESULT_20261203.md) and
[compatibility test](tools/mmtrain/BASE_CUT_BC7_RESULT_20261203.md).

## BC-8. Synchronized internal seam edits miss both quality thresholds

All 12 development models met the exact total face budget and the topology
checks. Qualifying blocks covered more than half the source faces of each
model. At 640×360 with 4× MSAA on Iris Xe, synchronized endpoint collapses
at the same node quotas changed PSNR by −0.149 dB [−0.483, +0.162] and
LDR-FLIP by +0.000020 [−0.000018, +0.000069] versus locked endpoint QEM.
Union QEM led by 0.612 dB and compatible stock by 3.573 dB. Close the
bounded seam prepass. See the [BC-8 result](tools/mmtrain/BASE_CUT_BC8_RESULT_20261203.md).

## BC-9. Pair-local face allocation recovers little of the union gap

The two reallocation controls reproduced the BC-8 baselines and admitted
all 12 assets. At 640×360 with 4× MSAA on Iris Xe, reallocating under locked
seams added 0.124 dB [0.015, 0.241] and the FLIP interval crossed zero.
Reallocating under synchronized seams added 0.073 dB [−0.029, 0.198].
Union still leads the locked reallocation by 0.339 dB. Compatible stock
leads by 3.300 dB. Close the tested cumulative-queue-cost allocator. The
remaining gap motivates a distinct intervention, with compatible stock
as the development gate.
See the [BC-9 result](tools/mmtrain/BASE_CUT_BC9_RESULT_20261203.md).

## BC-10. Marginal quadric priority lowers FLIP with mixed PSNR

All 12 models matched 488 node quotas and the BC-3 geometry and topology
controls. At 640×360 with 4× MSAA on Iris Xe, subtracting inherited error
from other patches changed PSNR by −0.014 dB [−0.035, +0.004]. Marginal
ranking changed PSNR by +0.110 dB [−0.084, +0.262] and LDR-FLIP by
−0.0000236 [−0.0000361, −0.0000121] versus endpoint QEM. The frozen PSNR
gate failed. Separate patches produced different geometry on the Ottoman
probe even with a shared protected-edge catalog. Keep both tested ranking
configurations closed and compare any different partition design against
a stock control in the same partition.
See the [BC-10 result](tools/mmtrain/BASE_CUT_BC10_RESULT_20261203.md).

## BC-11. Moving locked seams helps against the original partition

At 640×360 with 4× MSAA on Iris Xe, angular repartitioning with the same
meshoptimizer solve and every original quota gained 0.244 dB [0.039,
0.494] with lower FLIP over the original partition. Its 0.047 dB
[−0.021, +0.160] gain over compact repartitioning and the paired FLIP
interval both missed the gate. A separate exact solve established
21 and 24 edges versus 25 and 36 for greedy compact on two tested
pairs, with local topology and quotas preserved. That probe motivates
a stronger search control before retesting any feature objective.
See the [BC-11 result](tools/mmtrain/BASE_CUT_BC11_RESULT_20261203.md).

## BC-12. Certified shorter seams do not improve the greedy control

Fifty certified replacements reduced the seam count by 180 on 11 matched
models, with eight models meeting the frozen coverage gate. At 640×360 and
4× MSAA on Iris Xe, the PSNR difference was −0.039 dB [−0.303, +0.164]
and both quality intervals crossed zero. Rock failed the cross-patch edge
ownership audit despite local pair eligibility. Close the unweighted edge
count objective as a quality intervention. A subsequent objective must
account for visibility and pass cross-patch composition before capture.
See the [BC-12 result](tools/mmtrain/BASE_CUT_BC12_RESULT_20261203.md).

## BC-13. Source visibility changes seam placement with limited coverage

At equal seam counts and node quotas, the visibility-aware objective
increased total visible contour length by 37.6% on 40 changed pairs.
On the 11 admitted models at 640×360 and 4× MSAA on Iris Xe, the whole-model
PSNR difference versus facing-only was −0.003 dB [−0.035, +0.032], and the
FLIP interval crossed zero. Two models met the frozen rule for distinct
geometry. Close this fixed-count configuration at the coverage gate.
A later objective should measure the impact of an actual geometry edit
through the final AA operator, with enough feasible changes to exercise
the intervention. See the [BC-13 result](tools/mmtrain/BASE_CUT_BC13_RESULT_20261203.md).

## BC-14. Direct MSAA scoring misses the seam-selection gate

Select one of the three archived seam choices per pair by its actual
RGB loss under native 4× MSAA. The static composition passed quota and
topology checks on all 11 reused models. On odd azimuths at both distances,
it added +0.044 dB [+0.017, +0.080] against certified compact, with a FLIP
interval crossing zero. The gain over either uniform BC-13 choice was less
than +0.03 dB. Global meshoptimizer led by 3.241 dB at equal total faces.
Close the independently selected fixed-menu configuration under the frozen
gate. The confirmation assets remain unscored.
See the [BC-14 result](tools/mmtrain/BASE_CUT_BC14_RESULT_20261203.md).

## BC-15. Larger domains recover the majority of the static dB gap

BC-16 identified a vertex-count defect in the WASM wrapper used below.
The published frames describe the archived meshes. The primary comparison
was later repeated with corrected counts. See the
[BC-16 audit](tools/mmtrain/BASE_CUT_BC16_RESULT_20261203.md) and
[BC-17 rerun](tools/mmtrain/BASE_CUT_BC17_RESULT_20261203.md).

The same vendored meshoptimizer solver in groups of up to eight nodes
matched all 12 models at identical total faces. Against per-node stock,
PSNR increased +1.903 dB [1.572, 2.258] and LDR-FLIP fell by 0.000136
[−0.000178, −0.000094]. The strongest global control still led by 1.341 dB.
This passes the domain-effect diagnostic. A candidate now needs to preserve
quality under legal mixed cuts and compare its group switching and complete
frame cost to upstream clustered LOD. Leave the confirmation assets unscored.
See the [BC-15 result](tools/mmtrain/BASE_CUT_BC15_RESULT_20261203.md).

## BC-16. Corrected groups lose to the official exact-face hierarchy cut

The official geometry-only meshoptimizer v1.3 level-one output defined
each face budget. Eight pairs matched and four stock outputs failed the
topology gate. On the eight admitted models, grouped minus stock was
−0.914 dB [−1.452, −0.360] and +0.0000559 LDR-FLIP
[+0.0000206, +0.0000949]. Close the fixed retargeted partition as a method
candidate. A topology-constrained comparison needs a stock configuration
with an explicit boundary policy and clear budget coverage. See the
[BC-16 result](tools/mmtrain/BASE_CUT_BC16_RESULT_20261203.md).

## BC-17. Corrected group-size effect reproduces against per-node cuts

With both arms regenerated at the original quotas, 10 pairs passed strict
geometry. Corrected grouping gained +1.632 dB [1.076, 2.114] and reduced
LDR-FLIP by 0.0001231 [−0.0001764, −0.0000592]. The BC-16 loss to official
clustered stock governs method selection. The effect on the older
per-node control does not reopen that candidate.
See the [BC-17 result](tools/mmtrain/BASE_CUT_BC17_RESULT_20261203.md).

## BC-18 and BC-19. Replay the global budget with group interfaces fixed

Updating the solver at fixed quotas had a small PSNR effect. With the
interfaces pinned, pooling gained +1.109 dB. Removing only the internal
locks gained a further +0.743 dB. Both lower PSNR limits fell below the
+0.5 dB criterion. Independently replaying the pooled quotas kept +1.043 dB
of the gain and left +0.066 dB to the global locked solve. The replay
had a small PSNR difference and an unresolved FLIP difference against
official cluster LOD. A candidate allocation rule still needs to improve
quality at matched total cost. See the [boundary controls](tools/mmtrain/BASE_CUT_BC18_RESULT_20261203.md)
and [quota replay](tools/mmtrain/BASE_CUT_BC19_RESULT_20261203.md).

## FSR interaction replicated on local Iris Xe: transfer gate passed

The 640x360 comparison was preregistered and repeated across all 21 reused
models / 16 source groups through OpenGL on the local Iris Xe via WSLg D3D12.
All 294 renderer runs reported the expected adapter; all 3,528 image hashes,
camera matches, FSR activation pairs, and 3,024 per-view PSNR rows passed the
independent audit. The full-resolution-MSAA to half-resolution-FSR PSNR
interaction was +3.9888 dB vs QEM (95% source-group CI [+2.9694, +4.9683]) and
+6.8495 dB vs meshoptimizer ([+5.6060, +8.1188]). Under FSR, ManyMesh's PSNR
was near-tied to both controls; FLIP was lower, SSIM was lower, and silhouette
XOR was slightly higher with intervals crossing zero. The frozen interaction
and non-regression margins passed on this desktop path. This confirms transfer
of the operator interaction, not a geometry-optimization gain, equal-time
result, mobile result, or contribution. The later operator-floor decomposition
shows that interaction is the negation of the native ranking rather than an
operator advantage, so read this section as a replication of the arithmetic,
not of a quality benefit. Keep all prior optimizer configurations
closed. Any successor must be a newly frozen mechanism within A+B and beat
same-face fitted controls before the reserved confirmation pool is scored. See
the [protocol](tools/mmtrain/FILAMENT_FSR1_IRIS_XE_REPLICATION_PROTOCOL_20261129.md),
[result](tools/mmtrain/FILAMENT_FSR1_IRIS_XE_REPLICATION_RESULT_20261129.md),
[receipt](tools/mmtrain/filament_fsr1_iris_xe_20261129.json), and
[independent audit](tools/mmtrain/filament_fsr1_iris_xe_20261129_AUDIT.json).

## Same-child parent choice under final FSR1: gate failed

On the reused Shapes asset, replacing one group-2 parent with an audited
same-child group-8 alternative preserved the 40,550-face budget and exact cut
boundary. Across eight frozen views, all final half-resolution FSR1 images
were byte-identical, so the mean quality delta was exactly zero and the
+0.25 dB / 6-positive-view gate failed. Close this parent pair; do not score
the confirmation pool or treat this as a candidate method. The one-asset
Vulkan llvmpipe screen establishes no hardware or mobile behavior. See the
[protocol](tools/mmgeo/FSR1_SHARED_PARENT_ALTERNATIVE_SCREEN_PROTOCOL_20261129.md)
and [result](tools/mmgeo/FSR1_SHARED_PARENT_ALTERNATIVE_SCREEN_RESULT_20261129.md),
with a post-run [provenance amendment](tools/mmgeo/FSR1_SHARED_PARENT_ALTERNATIVE_SCREEN_EXECUTION_AMENDMENT_20261129.md)
for the preparation-script hash mismatch.

## Filtered-boundary proxy transfer: gate failed

The frozen geometry-only contour-impact sampler was transferred to 18 pinned
CC0 development assets. All 18 passed the minimum geometry eligibility count,
but only four supplied two or more informative views (10/54 views). The
16-frequency proxy matched the exact sampled silhouette ranking on all 10
informative views (rho 1.0; regret 0%), yet the required 12 informative assets
were not reached. Close this proxy/sampler configuration; do not run a full-
image study or confirmation scoring from it. This is silhouette-only
feasibility, not quality evidence. See the
[protocol](tools/mmgeo/FILTERED_BOUNDARY_TRANSFER_SCREEN_PROTOCOL_20261129.md)
and [result](tools/mmgeo/FILTERED_BOUNDARY_TRANSFER_SCREEN_RESULT_20261129.md).

## FSR1 local-swap oracle: gate failed

The frozen four-asset, 32-view oracle screen found only +0.00304 dB mean PSNR
headroom over the geometry-ranked legal swap choice (95% asset-bootstrap CI
[+0.00062, +0.00613]), versus the required +0.25 dB. FLIP and SSIM moved
slightly in the favorable direction, but the practical PSNR gate failed. Close
this sampled FSR1 swap-ranking configuration; do not train a selector from it
or score the reserved confirmation pool. The oracle is an upper bound, not a
deployable method. See the [protocol](tools/mmtrain/FILAMENT_FSR1_DAG_SWAP_ORACLE_PROTOCOL_20261129.md)
and [result](tools/mmtrain/FILAMENT_FSR1_DAG_SWAP_ORACLE_RESULT_20261129.md).

## FSR1 cluster-size-only ablation: gate failed

On the reused Monkey asset, a 64-vertex/64-triangle cluster setting was
compared with the default 128/128 setting at the same 7,872-face cut over
eight fixed views. Both passed the recorded topology screen, but the smaller
clusters lost 0.0731 dB mean PSNR and worsened mean LDR-FLIP by 0.0001126.
Close this cluster-size-only configuration; it is not evidence against a
different output-aware construction objective. The capture used the
current-workspace Debug renderer on Vulkan llvmpipe and provides no hardware
performance or generalization result. See the [frozen protocol](tools/mmtrain/FILAMENT_FSR1_CLUSTER_PARTITION_SCREEN_20261129_PROTOCOL.md),
[result](tools/mmtrain/FILAMENT_FSR1_CLUSTER_PARTITION_SCREEN_20261129_RESULT.md),
and [capture and score receipts](tools/mmtrain/filament_fsr1_cluster_partition_screen_capture_20261129.json).

## FSR1 joint-swap oracle: gate failed

The frozen 32-view extension exported 16 composites with up to two splits and
two merges on every view, all at the baseline face count and passing the
geometry gate. The composite-only oracle improved equal-asset mean PSNR over
the single-swap oracle by only +0.003066 dB (95% asset-bootstrap interval
[-0.002763, +0.011443] dB), versus the frozen +0.25 dB margin. The union of
both candidate sets gained +0.004551 dB. Close this joint-swap candidate family;
do not tune it further or train a selector. An independent audit checked all
1,088 rendered PNG hashes, recomputed all 1,056 candidate MSE values and all
96 selected-image metric triplets, and reproduced the gate. This is a four-
asset Vulkan llvmpipe CPU screen, not GPU or mobile evidence. See the
[protocol](tools/mmtrain/FILAMENT_FSR1_DAG_COMPOSITE_ORACLE_PROTOCOL_20261129.md),
[result](tools/mmtrain/FILAMENT_FSR1_DAG_COMPOSITE_ORACLE_RESULT_20261129.md),
[preflight](tools/mmtrain/filament_fsr1_dag_composite_oracle_PREFLIGHT_20261129.json),
[score](tools/mmtrain/filament_fsr1_dag_composite_oracle_20261129.json), and
[independent audit](tools/mmtrain/filament_fsr1_dag_composite_oracle_AUDIT_20261129.json).

## FSR1 QEM dithered-gradient diagnostic: failed

The frozen 32-direction QEM-control diagnostic finished on the reused
`crystalline_iceplant` arm. Eight antithetic sub-LSB JVPs increased rho from
0.2947 to 0.3405, but the 95% bootstrap lower bound remained -0.0325, paired
rho-change lower bound was -0.0537, and sign agreement stayed at 50%. The 6.58x
compute ratio passed its cap; gradient-fidelity gates did not. Close this
dither estimator, do not run the fresh five-arm gate or create optimizer
updates, and do not score geometry quality. See the [protocol](tools/mmtrain/FILAMENT_FSR1_QEM_DITHERED_GRADIENT_DIAGNOSTIC_20261129_PROTOCOL.md),
[result](tools/mmtrain/FILAMENT_FSR1_QEM_DITHERED_GRADIENT_DIAGNOSTIC_20261129_RESULT.md),
[receipt](tools/mmtrain/filament_fsr1_qem_dithered_gradient_diagnostic_20261129.json),
and [independent audit](tools/mmtrain/filament_fsr1_qem_dithered_gradient_diagnostic_AUDIT_20261129.json).

## Corrected CPU-to-MSAA gradient gate: passed for optimizer-study eligibility

The earlier CPU surrogate and matched-pattern captures failed image parity; the
old gradients remain invalid. After correcting the PLY color fields, a fresh
`direct_projective` primary-ray path passed six-view parity against the local
Iris Xe D3D12 4x-MSAA output (minimum correlation 0.996081; maximum RMSE
0.012337). The frozen 32-direction test then passed its derivative gate:
Spearman rho 0.890029 (95% bootstrap interval [0.736884, 0.953664]) and
27/32 signs agreed, with all 32 directions geometry-eligible. This advances
only to a separately frozen development optimizer study. It is not a quality
result or evidence against matched-face QEM and meshoptimizer. See the
[protocol](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_GRADIENT_PROTOCOL_20261127.md),
[report](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_GRADIENT_20261127.md),
and [score receipt](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_GRADIENT_SCORE_20261127.json).

## Shader-matched shared-DAG fit screen: gate failed

The corrected objective was applied jointly to legal 2,286-, 5,290-, and
7,934-face cuts, with independently fitted exact-face meshoptimizer/QEM
controls. All 144 raw-geometry CPU/D3D12 parity pairs passed (minimum
correlation 0.994274; maximum linear RMSE 0.013839), and every fitted geometry
passed the boundary, face-count, displacement, and normal constraints. On the
eight reserved views, however, the shared DAG fit lost to its equally fitted
control at every budget: −4.155, −5.309, and −2.127 dB pooled sRGB PSNR; mean
FLIP worsened by 0.001195, 0.001478, and 0.000598 respectively. No budget met
the frozen combined PSNR/SSIM/FLIP gate. This is one reused asset and four
held-out direction groups, not independent asset confirmation. Close this
corrected single-asset configuration and do not score the larger confirmation
pool with it. See the [protocol](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_DAG_PROTOCOL_20261127.md),
[report](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_DAG_20261127.md),
[per-view metrics](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_DAG_RESULT_20261127.json),
and local raw receipts under `out/msaa-shader-matched-dag-v2-20261127/`.

## Full-resolution shader-matched shared-DAG diagnostic: gate failed

The single changed factor was training at 640×640 against the source's native
640×640 4×-MSAA box-resolved target, instead of fitting a 96×96 surrogate.
Fresh views passed all 144 raw CPU/Iris Xe parity checks (minimum correlation
0.992811; maximum RMSE 0.013665), and every fitted arm passed structural
constraints. The shared DAG still lost to equally fitted exact-face controls at
all three budgets: −6.598, −5.035, and −1.701 dB PSNR, with worse LDR-FLIP at
each budget. This closes the tested full-resolution shared-DAG configuration;
it does not prove that every image-driven fitting method fails. The 640×640
CPU fit took 864.79 s and peaked at 2.00 GB RSS. See the [frozen protocol](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_DAG_FULLRES_PROTOCOL_20261127.md),
[report](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_DAG_FULLRES_20261127.md),
[per-view result](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_DAG_FULLRES_RESULT_20261127.json),
and local raw receipts under `out/msaa-shader-matched-dag-fullres-20261127/`.

## Independent-cut image-fit upper bound: gate failed

To isolate whether cross-level parameter sharing explained the negative shared
DAG result, each of the three cuts was fit with its own position array on a
fresh whole-direction split. All 144 raw CPU/Iris Xe parity pairs passed
(minimum correlation 0.993594; maximum RMSE 0.013724), and every fit passed its
per-cut geometry constraints. Against equally fitted exact-face controls, the
independent fits lost 7.003, 4.717, and 1.759 dB PSNR and worsened LDR-FLIP at
all budgets. The fits did improve raw DAG PSNR by 0.435–2.124 dB, but this did
not approach the controls. Shared MMLG vertices also diverged by as much as
0.006222 normalized units (tolerance 0.000001), so these arrays are not a
position-consistent DAG. Close this diagnostic; it does not establish that
all image-guided geometry fitting fails. See the [protocol](tools/mmtrain/CPU_MSAA_SURROGATE_DAG_INDEPENDENT_CUT_PROTOCOL_20261127.md),
[report](tools/mmtrain/CPU_MSAA_SURROGATE_DAG_INDEPENDENT_CUT_20261127.md),
[per-view result](tools/mmtrain/CPU_MSAA_SURROGATE_DAG_INDEPENDENT_CUT_RESULT_20261127.json),
and local raw receipts under `out/msaa-dag-independent-cuts-20261127/`.

## Shader-matched fixed-topology optimizer pilot: gate failed

On the 2,286-face meshoptimizer initializer, eight CPU full-batch steps reduced
training MSE by 2.623%; the same candidate reduced local Iris Xe D3D12 training
MSE by 15.086%. The two held-out D3D12 views instead regressed by 0.531% mean
MSE: view 16 improved by 2.571%, while view 20 worsened by 6.188%. The
candidate retained all faces and passed the boundary, 0.0005 displacement,
and 0.20 signed-normal constraints (observed minimum 0.5620), but missed the
predeclared requirement of at least 1% held-out improvement with no greater
than 1% per-view regression. Close this fixed-topology configuration. The
result is one reused asset, two correlated held-out views, and flat grayscale
MSE; no QEM arm, FLIP/SSIM/LPIPS, ManyMesh DAG-boundary optimization, or device
performance result was measured. See the
[frozen protocol](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_OPTIMIZER_PROTOCOL_20261127.md),
[report](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_OPTIMIZER_20261127.md),
[score](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_OPTIMIZER_SCORE_20261127.json),
and [per-view receipt](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_OPTIMIZER_D3D12_20261127.json).

## Local Deliot-style fit result: gate failed

The non-CUDA fixed-topology route has now been run on Iris Xe/D3D12 at an exact
5,290-face budget. On reused train asset 84736, all four optimizer updates
were rejected in both the ManyMesh and exact-face meshoptimizer arms; their
geometry did not change. An exact deterministic replay confirms all 40
line-search trials failed the normal-floor guard before loss evaluation, with
negative minimum signed normal ratios in every trial. On 24 previously scored
diagnostic views, ManyMesh was behind meshoptimizer by 6.686 dB pooled PSNR and
0.001732 mean LDR-FLIP.
This closes this exact optimizer configuration and does not advance the
confirmation pool. The raw trace, quality gate, and execution hashes are in the
[result report](tools/mmtrain/DELIOT_MSAA_PER_PIXEL_FIT_DEV_20261127.md),
[machine-readable receipts](tools/mmtrain/deliot_msaa_per_pixel_fit_dev_raw_20261127.json),
and the [instrumented rejection replay](tools/mmtrain/DELIOT_FIT_REJECTION_DIAGNOSTIC_20261127.md).
The numerical-mesh-quality constraint and projected-line-search family is
established prior art; see the updated [prior-art screen](docs/manymesh/siggraph-prior-art-screen-20261123.md).

## Active-normal projection follow-up: gate failed

The frozen Hildreth-projected update converged to the `1e-6` linearized
feasibility tolerance on all eight updates, but accepted only 1/4 ManyMesh
updates and 0/4 meshoptimizer updates. The one ManyMesh update improved
training MSE but worsened mean LDR-FLIP by 0.000980 on the 24 reused views.
It remained behind projected meshoptimizer by 6.343 dB PSNR and 0.002712
mean FLIP; all structural geometry checks passed. This is an established
numerical control, not a novelty candidate, and this frozen configuration is
closed. See the [protocol](tools/mmtrain/DELIOT_ACTIVE_NORMAL_PROJECTION_DEV_PROTOCOL_20261127.md),
[report](tools/mmtrain/DELIOT_ACTIVE_NORMAL_PROJECTION_DEV_20261127.md), and
[raw/quality receipts](tools/mmtrain/deliot_active_normal_projection_raw_20261127.json).

## Filament TAA / distance-LOD paired quality screen: mixed result

The frozen 32-frame, 24-degree path has now been applied unchanged to all
eight qualifying repository OBJ fixtures. Every source/cut and AA arm has
matching camera manifests; four assets log moving cut changes. Across assets,
TAA raises PSNR/SSIM over native but worsens LDR-FLIP. Against TAA, 4x MSAA
raises PSNR by 1.019 dB and lowers FLIP by 0.000997, while SSIM is 0.000527
lower. In the switch-local subset of four assets, the PSNR interval crosses
zero but the FLIP result still favors MSAA. CGVQM-5 is retained as a separate
video proxy; each AA mode uses its own full-source reference, so scores across
modes are descriptive only. This is a development-fixture screen on CPU
llvmpipe, with no equal-frame-time or hardware evidence. It does not justify
custom temporal-history code. See the [protocol](tools/mmtrain/FILAMENT_MULTI_ASSET_AA_SCREEN_PROTOCOL_20261127.md),
[per-model report](tools/mmtrain/FILAMENT_MULTI_ASSET_AA_SCREEN_20261127.md),
[static metrics](tools/mmtrain/FILAMENT_MULTI_ASSET_AA_SCREEN_20261127.json),
[video validation](tools/mmtrain/FILAMENT_MULTI_ASSET_AA_VIDEO_VALIDATION_20261127.json),
and [CGVQM receipt](tools/mmtrain/FILAMENT_MULTI_ASSET_AA_CGVQM_20261127.json).

## Geometry versus image reconstruction at equal GPU time: narrow 10% mix signal

A frozen reanalysis of the existing 720p Iris Xe/D3D12 mixed-scene receipt
found 38 eligible geometry/source pairs within 5% median GPU pass time. An
edge-matched cluster cut with 4x MSAA passed the PSNR/SSIM/FLIP margins on
6/7 views against each view's best matched full-source native/MSAA/SMAA/
upscaling arm, across two layouts. The third layout has only one matched view;
one view in `layered-aisles` regressed against source MSAA. Other geometries
either fail the layout rule or have no near-face time match. A new, frozen
reconstructed-input capture then covered nine topology-screened assets, all
three layouts, and all nine views. The fixed cluster2+4x-MSAA arm ran at 0.2485x
the full-source 4x-MSAA median GPU pass time; no geometry/source pair fell
within the frozen 5% time band. Its result is **budget mismatch; equal-time
quality is unavailable**, not a quality loss.

A separate frozen whole-instance LOD mix tested 10%, 20%, and 30% face-reduction
targets. The 10% target (actual reductions 10.3% to 14.2%) matched seven views;
five passed all frozen PSNR/SSIM/LDR-FLIP margins, in two layouts. This met the
pre-registered source-only rule to advance to an asset-held-out development
screen, but the stronger QEM/meshoptimizer time audit below closes the mix for
this budget and scene setup. The five passing source comparisons were against cubic upscaling or
native rendering. Only two views matched source 4x MSAA; both passed PSNR/SSIM
non-regression limits but missed the frozen FLIP-improvement threshold. Seven
views were too fast for equal-time quality decisions. This is not a win over MSAA or evidence against strong
same-face QEM/meshoptimizer controls. The 20% variant matched only one layout
and is closed; 30% had no matches, so equal-time quality is unavailable. This
remains offscreen GPU-pass timing on reused development assets with a flat
shader, not full application frame time, mobile validation, or novelty
evidence. See the [instance-mix result](tools/mmtrain/EQUAL_GPU_TIME_INSTANCE_MIX_VS_AA_RESULT_20261128.md),
[frozen mix protocol](tools/mmtrain/EQUAL_GPU_TIME_INSTANCE_MIX_VS_AA_PROSPECTIVE_20261128.md),
[cluster2 protocol](tools/mmtrain/EQUAL_GPU_TIME_CLUSTER2_VS_AA_PROSPECTIVE_20261128.md),
[cluster2 result](tools/mmtrain/EQUAL_GPU_TIME_CLUSTER2_VS_AA_RESULT_20261128.md),
[reconstruction preflight](tools/mmtrain/EQUAL_GPU_BUDGET_GEOMETRY_VS_AA_RECONSTRUCTION_PREFLIGHT_20261128.md),
[original protocol](tools/mmtrain/EQUAL_GPU_BUDGET_GEOMETRY_VS_AA_20261127_PROTOCOL.md),
[post-hoc report](tools/mmtrain/EQUAL_GPU_BUDGET_GEOMETRY_VS_AA_20261127.md),
and [per-pair result](tools/mmtrain/EQUAL_GPU_BUDGET_GEOMETRY_VS_AA_20261127_RESULT.json).

A post-hoc audit of that same capture now checks the 10% mix against the
captured QEM and whole-mesh meshoptimizer arms. None of the nine views is
within the frozen ±5% time band for either control. The mix is 2.32–2.84× the
QEM GPU-pass time (median 2.75×) and 2.34–2.85× meshoptimizer (median 2.72×).
Equal-time quality against those controls is unavailable, so the earlier
source-only advancement does not survive this stronger-control screen. Close
the 10% mix for the current budget/scene setup; do not score confirmation data
or promote unmatched image scores. This is post-hoc analysis of the existing
capture, not an independent run. See the [diagnostic script](tools/mmtrain/analyze_instance_mix_vs_mesh_simplifiers.py)
and [per-view receipt](tools/mmtrain/equal_gpu_time_mix_vs_simplifiers_diagnostic_20261128.json).

## Current disposition: fitting gates closed or stopped; dithered QEM estimator failed

The fixed-topology, shared-DAG, full-resolution shared-DAG, and independent-cut
image-fit configurations have now all been scored locally against eligible
same-face fitted controls. Each tested configuration failed its frozen gate;
the independent-cut upper bound also violated cross-level vertex identity.
Do not describe the nvdiffmodeling control as the next or first candidate
experiment. That particular two-asset CUDA run remains unexecuted, but it is
optional evidence about that comparator and is not a prerequisite for the
negative CPU/D3D12 results or a reason to continue the closed fitting family.

A post-hoc, hash-verified attribution of the 21-model Iris Xe FSR1 replication
found that binary silhouette XOR contains only 0.66% of ManyMesh's squared
linear-luminance error after half-resolution MSAA plus FSR1 (95% source-group
interval 0.33%–1.18%); QEM and meshoptimizer were similarly below 0.6%. XOR
pixel area increased while its error share fell. This contradicts contour
dominance for this operator and closes contour concentration as the motivation
for a new FSR-aware mechanism. It does not establish that silhouette error is
perceptually harmless or identify a replacement objective. See the [frozen
protocol and result](tools/mmtrain/FILAMENT_FSR1_SILHOUETTE_ATTRIBUTION_IRIS_XE_RESULT_20261129.md)
and [per-view receipt](tools/mmtrain/filament_fsr1_silhouette_attribution_iris_xe_20261129.json).

A paired four-region decomposition of the same captures assigns 99.34% of
ManyMesh's FSR1 error to pixels covered by both reference and candidate
(95% source-group interval 98.81%–99.66%); shared-background pixels contribute
0.005%. The corresponding QEM and meshoptimizer results are nearly identical.
This argues against spending the next experiment on contour-only or
background-halo correction. It does not tell whether common-coverage error is
caused by depth/position or normal/shading mismatch. The [frozen protocol and
result](tools/mmtrain/FILAMENT_FSR1_ERROR_REGION_ATTRIBUTION_IRIS_XE_RESULT_20261129.md)
and [per-view receipt](tools/mmtrain/filament_fsr1_error_region_attribution_iris_xe_20261129.json)
record the diagnosis. Before selecting a new A+B optimizer, isolate these
interior error components on the same pinned cameras.

The frozen FSR1 ranking study supplied a replacement research question:
optimize legal cluster-DAG geometry for the final half-resolution-MSAA plus
FSR1 EASU/RCAS output, keeping group boundaries locked and hierarchy cuts
consistent. The 640x360 development screen passed its preregistered operator-
interaction gate against exact-face QEM and meshoptimizer; see the
[protocol](tools/mmtrain/FILAMENT_FSR1_GEOMETRY_RANKING_640X360_FOLLOWUP_PROTOCOL_20261128.md),
[result](tools/mmtrain/FILAMENT_FSR1_GEOMETRY_RANKING_640X360_RESULT_20261128.md),
and [receipt](tools/mmtrain/filament_fsr1_quality_640x360_20261128.json).
The subsequent corrected five-arm derivative gate failed on the Poly Haven
QEM control; a frozen dithered-gradient diagnostic on that arm also failed
(rho 0.341, 95% lower bound -0.032, sign agreement 50%). No optimizer update or
quality score is authorized by these results. The broad hierarchy-optimization
question remains unproven, not a claimed contribution.
That result motivated a distinct pilot but did not establish a method gain. The
CPU FSR operator passed forward parity; its original base-gradient geometry-
direction gate failed (rho 0.059, bootstrap lower bound -0.356, sign agreement
46.9%). A post-hoc midpoint-gradient reanalysis of those same directions
improved rho to 0.738 and sign agreement to 65.6%, still below the frozen 70%
threshold. A fresh preregistered 32-direction replication then passed: rho
0.788, bootstrap lower bound 0.548, and sign agreement 78.1%. Hash and camera
audit passed for all 1,536 captured images. This validates directional
derivative prediction on one software-rendered asset only. No geometry was
optimized, and the original pilot is still ineligible for quality scoring.
The midpoint estimator has also passed on one legal 5,290-face MMLG cut with
all 1,109 cluster-boundary vertices fixed (rho 0.995, bootstrap lower bound
0.975, 32/32 signs); an independent audit verified 64 variants and 1,572
images. The subsequent frozen multi-cut optimizer passed derivative gates on
all three DAG cuts, all three exact-face controls, and the pooled DAG score.
Its training line search accepted a shared DAG step at 1/4 and QEM at 1/8, but
the 2,286-face meshoptimizer control had no legal loss-decreasing step and the
5,290-face meshoptimizer control violated the face-normal floor at every
scale. The frozen rule stopped before held-out image scoring. A separate
geometry-only step-boundary diagnostic then tested each unchanged proposal at
its maximum normal-safe scale and fixed half/quarter fractions. Shared MMLG,
the 5,290-face meshoptimizer control, and the QEM control found training-loss
decreases; the 2,286-face meshoptimizer control regressed at all three scales.
This shows the original scale schedule was too coarse for two arms, but the
all-controls feasibility gate still fails. Do not score held-out views or the
confirmation pool. See the [diagnostic result](tools/mmtrain/FILAMENT_FSR1_FEASIBLE_STEP_DIAGNOSTIC_20261128_RESULT.md),
[protocol](tools/mmtrain/FILAMENT_FSR1_FEASIBLE_STEP_DIAGNOSTIC_20261128_PROTOCOL.md),
and [raw receipt](out/fsr1-feasible-step-diagnostic-20261128/result.json).
See the
[optimizer result](tools/mmtrain/FILAMENT_FSR1_MULTICUT_SECANT_OPTIMIZER_20261128_RESULT.md),
[protocol](tools/mmtrain/FILAMENT_FSR1_MULTICUT_SECANT_OPTIMIZER_20261128_PROTOCOL.md),
[directional receipt](tools/mmtrain/filament_fsr1_multicut_secant_optimizer_20261128_DERIVATIVES.json),
and [structural audit](tools/mmtrain/filament_fsr1_multicut_secant_optimizer_20261128_CANDIDATE_AUDIT_FINAL.json).
After these runs, a serialized-geometry audit found 45/384 signed perturbation
meshes below the required 0.20 normal-ratio floor after OBJ serialization. The
old 32-direction derivative gates and updates therefore no longer certify
geometry-qualified samples; the optimizer and step-size results above are
historical exploratory traces, not valid comparative evidence. The one-cut
boundary-locked study is separate because it performs feasibility checks on
serialized coordinates. See the
[geometry audit result](tools/mmtrain/FSR1_SERIALIZED_GEOMETRY_AUDIT_20261128_RESULT.md),
[audit protocol](tools/mmtrain/FSR1_SERIALIZED_GEOMETRY_AUDIT_20261128_PROTOCOL.md),
and [raw receipt](out/fsr1-serialized-geometry-audit-20261128/result.json).
The earlier boundary-locked cut evidence is in the
[DAG-cut protocol](tools/mmtrain/FILAMENT_FSR1_DAG_INTERIOR_ADJOINT_PROTOCOL_20261128.md),
[result](tools/mmtrain/FILAMENT_FSR1_DAG_INTERIOR_ADJOINT_20261128_RESULT.md),
[audit](tools/mmtrain/filament_fsr1_dag_interior_adjoint_20261128_IMAGES.json),
[exploratory report](tools/mmtrain/FILAMENT_FSR1_SECANT_ADJOINT_DIAGNOSTIC_20261128.md),
[confirmation protocol](tools/mmtrain/FILAMENT_FSR1_SECANT_ADJOINT_CONFIRMATION_20261128_PROTOCOL.md),
[confirmation result](tools/mmtrain/FILAMENT_FSR1_SECANT_ADJOINT_CONFIRMATION_20261128_RESULT.md),
and [image audit](tools/mmtrain/filament_fsr1_secant_adjoint_confirmation_20261128_IMAGES.json).

A corrected five-arm derivative gate now uses attribute-preserving geometry
and fresh source/base capture. Four arms pass, but the Poly Haven QEM control
fails (rho 0.295, bootstrap lower bound -0.109, sign agreement 50%), so the
frozen rule stops before an optimizer update. Do not score quality or treat the
older Poly Haven training losses as valid; they came from the defective writer.
This tested configuration is closed at the derivative gate. Any new optimizer
proposal needs its own frozen estimator protocol and equal-face QEM and
meshoptimizer controls. See the
[corrected result](tools/mmtrain/FILAMENT_FSR1_ATTRIBUTE_PRESERVING_DIRECTION_GATE_RESULT_20261129.md),
[protocol](tools/mmtrain/FILAMENT_FSR1_ATTRIBUTE_PRESERVING_DIRECTION_GATE_PROTOCOL_20261129.md),
[audit](tools/mmtrain/filament_fsr1_attribute_preserving_direction_gate_AUDIT_20261129.json),
[fresh base receipt](tools/mmtrain/filament_fsr1_attribute_preserving_base_capture_20261129.json),
and [historical training result](tools/mmtrain/FILAMENT_FSR1_TWO_ASSET_OPTIMIZER_TRAINING_GATE_RESULT_20261128.md).

DiffSimp (Oh, arXiv:2611.31018v1, 23 Nov 2026) has now been read in full. Its
fixed-history differentiable QEM, deployed simplified-mesh image objectives,
held-out-view PSNR/SSIM/LPIPS, explicit-mesh optimization, and post-simplification
fine-tuning control make generic differentiable simplification and post-fit
quality established prior art. The [updated prior-art screen](docs/manymesh/siggraph-prior-art-screen-20261123.md)
records the exact overlap and limitation: DiffSimp does not describe Filament
MSAA/FSR1 or a pre-existing locked-boundary cluster DAG, but this difference is
only a testable distinction and may be too incremental.

Before any optimizer quality scoring, freeze a protocol that tests whether the
hierarchy contributes beyond a single deployment-matched mesh fit. The midpoint
estimator passed only a directional test on one llvmpipe asset; it does not
provide a general per-vertex geometry gradient. Validate the optimizer's actual
update direction on fresh renderer perturbations before scoring its candidate.
Use one loss/operator: actual Filament half-resolution 4x-MSAA plus FSR1 EASU/RCAS for
final scoring, with a differentiable approximation whose per-direction
predictions pass that separately frozen fidelity test.
Compare the jointly optimized legal DAG against: unoptimized ManyMesh,
matched-face QEM and meshoptimizer; a DiffSimp-style forward-only simplifier;
and separately post-simplification-fine-tuned single-cut meshes initialized
from both QEM and meshoptimizer under the same loss. Add smoothing-only and
equal-displacement controls. The single-cut controls isolate generic fitting
from any gain due to sharing vertices across DAG levels.

Use the 21 existing assets only for development, with whole contiguous camera
azimuth regions held out across both distances; preserve the reserved 30-model
confirmation set. Freeze geometry inputs, budget, camera regions, loss,
optimizer, stopping rule, regularizers, renderer settings, and decision margins
before inspecting candidate scores. Before image scoring, require exact locked
boundary identity in every legal cut, valid topology, no new self-intersections,
sliver or signed-normal failures, and shared-position consistency across levels.
Report PSNR, SSIM, LDR-FLIP, silhouette XOR, sampled surface distance/normals,
and complete geometry bytes, offline optimization time, load time, peak memory,
and runtime rendering cost. Keep full-resolution MSAA as a secondary
cross-operator diagnostic. A development pass only earns one evaluation on the
untouched confirmation set; it is not a contribution claim. Equal-complete-frame
time, hardware GPU, and mobile claims require separate physical-device evidence.

The forward-operator preflight is now complete. The CPU PyTorch transcription
matches 12 paired Filament Vulkan llvmpipe views with mean RGB RMSE 0.002195,
maximum per-view RMSE 0.002590, and mean Pearson correlation 0.995009. It used
`mm_bench --postprocess-only` for the 320x180 4x-MSAA inputs. This passes only
the primal operator gate; the standalone input capture is 8-bit and is not the
exact internal dynamic-resolution texture. See the
[protocol](tools/mmtrain/FILAMENT_FSR1_MOBILE_CPU_FORWARD_PREFLIGHT_20261128_PROTOCOL.md),
[result](tools/mmtrain/FILAMENT_FSR1_MOBILE_CPU_FORWARD_POSTPROCESSED_20261128.md),
and [per-view receipt](tools/mmtrain/FILAMENT_FSR1_MOBILE_CPU_FORWARD_POSTPROCESSED_20261128.json).

The first actual-render geometry-direction derivative attempt stopped before
rendering: 6 of its 32 frozen random directions could not meet the symmetric
minimum epsilon while preserving the 0.20 face-normal floor. No image scores
were produced. The failure is recorded in the
[geometry preflight report](tools/mmtrain/FILAMENT_FSR1_GEOMETRY_DIRECTION_PREFLIGHT_20261128.md)
and [all-direction receipt](out/filament-fsr1-geometry-direction-gradient-20261128/geometry_preflight.json).
A v2 protocol now selects the first 32 geometry-eligible directions from a
fixed 64-direction stream, using geometry checks only and retaining rejected
rows. Its quality and derivative gates are unchanged; see the
[v2 protocol](tools/mmtrain/FILAMENT_FSR1_GEOMETRY_DIRECTION_GRADIENT_20261128_V2_PROTOCOL.md).
That corrected screen completed and failed derivative fidelity: rho 0.0594,
direction-bootstrap 95% lower bound -0.3556, and sign agreement 46.9%, despite
the base CPU FSR replay passing its primal thresholds. All 1,536 perturbed
images and camera manifests passed the artifact audit. Do not score the
FSR-aware geometry candidate with this derivative path. See the
[result report](tools/mmtrain/FILAMENT_FSR1_GEOMETRY_DIRECTION_GRADIENT_20261128.md),
[score receipt](tools/mmtrain/filament_fsr1_geometry_direction_gradient_20261128_v2_corrected.json),
and [image audit](tools/mmtrain/filament_fsr1_geometry_direction_gradient_20261128_v2_corrected_IMAGES.json).
The WSL and workspace Git revisions differ, so full-tree source identity is
not established; relevant renderer files match and the current-binary base
replay passed its frozen forward thresholds. See the
[build provenance audit](tools/mmtrain/FILAMENT_FSR1_BUILD_PROVENANCE_20261128.md).

The FSR operator derivative screen has now failed despite passing base-image
parity. Do not score geometry candidates with this derivative path. The
same-operator diagnostic is complete: autograd versus finite differences had
rho 0.389–0.440 and sign agreement 65.6–71.9% over five step scales, with no
consistent convergence as the step shrank. The current CPU FSR gradient is not
a reliable finite-step predictor even before accounting for Filament mismatch
or input quantization. EASU's piecewise edge classification and gather
neighborhood may contribute, but this is not a causal diagnosis. See the
[same-operator result](tools/mmtrain/filament_fsr1_cpu_autograd_directional_fd_20261128.json)
and [step-size sweep](tools/mmtrain/filament_fsr1_cpu_autograd_local_step_sweep_20261128.json).
The screen needs no CUDA. The separate
nvdiffmodeling comparator is CUDA-specific and is not a prerequisite. A fresh
midpoint derivative path later passed all DAG and control fidelity gates, but
the frozen multi-cut optimizer stopped before quality scoring because two
meshoptimizer controls had no legal training-loss-decreasing update. Keep that
configuration closed; a new optimizer formulation requires a new protocol and
must solve the control-feasibility gate before held-out scoring.

The original CPU surrogate failed its frozen directional thresholds and image
parity audit, so those old gradients remain ineligible. The corrected
shader-matched path subsequently passed its own six-view primal and
32-direction derivative gates, allowing a separately frozen development
optimizer study. This later gate does not erase the earlier result or establish
that fitting improves quality. See the [original diagnostic](tools/mmtrain/CPU_MSAA_SURROGATE_FIDELITY_20261127.md),
[corrected protocol](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_GRADIENT_PROTOCOL_20261127.md),
and [corrected result](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_GRADIENT_20261127.md).

## Recent baseline coverage gap

The 21-model quality screen compares against QEM and meshoptimizer, but does
not include two recent published simplifiers. Liu et al. (TOG / SIGGRAPH Asia
2025) evaluate their in-the-wild textured-mesh method on Poly Haven and
Thingi10K, with geometric/texture metrics and a user study. The authors' page
links no implementation; a third-party TypeScript port is not a verified
reproduction. I audited the MIT port at commit
`3b9195cb75cf32014bf7a0ff0b1e42f94ecc5fe9` in the ignored `out/` directory:
type checking passes in Windows and WSL. Its Windows Vitest runner cannot start
because Vite's safe-path setup receives `spawn EPERM`; in the D-drive WSL the
suite ran with 457/458 passing, with the one failure in a texture-worker
progress assertion (`batchId === -1`). Neither run validates fidelity to the
paper.
Bhosikar et al. (CVPR 2026 workshop) describe FA-QEM for generated and
real-world meshes. Rechecked 2026-11-28, the official project page still says
code is coming soon, and its code link resolves to the placeholder
`github.com/yourusername/FA-QEM` (404). There is no author implementation to
audit yet. Recheck before any new broad simplification comparison; see the
expanded [prior-art screen](docs/manymesh/siggraph-prior-art-screen-20261123.md).

This does not invalidate the existing frozen negative results. It does mean
that a broad simplification-quality claim or a new candidate comparison must
include a verified Liu et al. implementation when one is available, or state
the reproduction gap, and must check FA-QEM availability before freezing the
baseline set. Neither paper alone evaluates a cluster DAG after a specified
final AA/upscaler.

The community port has now passed a one-asset geometry-only feasibility screen
on BarramundiFish at exactly 1,932 faces. Its source-boundary audit passed, but
it was far worse than the same-face QEM and meshoptimizer controls on the 24
fixed views, both with native sampling and 4x MSAA. The port is not an author
release, textures were not transferred, and this one reused asset does not
reproduce or reject the published method. It does not advance to a multi-asset
study. See the [frozen protocol](tools/mmtrain/STMW_COMMUNITY_PORT_BARRAMUNDIFISH_PROTOCOL_20261127.md),
[result](tools/mmtrain/STMW_COMMUNITY_PORT_BARRAMUNDIFISH_20261127.md), and
[raw per-view receipt](tools/mmtrain/stmw_community_port_barramundifish_raw_20261127.json).

A separate single-cut CPU feasibility preflight has now tested MMLG node-label
reconstruction and projective RGB fitting with shared cluster-boundary
vertices locked. On reused train asset 84736, the fitted ManyMesh cut did not
beat the same optimizer on an exact-face meshoptimizer control; the frozen
gate failed. This is not a test of fitting all DAG levels or of the final AA /
upscaler operator, and it does not replace Gate 1 or advance the confirmation
pool. See its [protocol](tools/mmtrain/CLUSTER_DAG_PROJECTIVE_FIT_PREFLIGHT_PROTOCOL_20261127.md)
and [report](tools/mmtrain/CLUSTER_DAG_PROJECTIVE_FIT_PREFLIGHT_20261127.md).

A shared-position follow-up fit three selected cuts of the same DAG jointly.
It failed against fitted exact-face controls at 2,286, 5,290 and 7,934 faces;
the 7,934-face meshoptimizer geometry was ineligible and fitted QEM was the
predeclared fallback. This closes that one-asset, three-cut CPU configuration.
It does not fit every legal cut or transition and uses a sampling proxy rather
than the final AA/upscaler. It is not a Gate 1 pass or confirmation result. See
the [frozen protocol](tools/mmtrain/CLUSTER_DAG_MULTICUT_PROJECTIVE_FIT_PROTOCOL_20261127.md),
[report](tools/mmtrain/CLUSTER_DAG_MULTICUT_PROJECTIVE_FIT_20261127.md), and
[raw receipt](tools/mmtrain/CLUSTER_DAG_MULTICUT_PROJECTIVE_FIT_20261127.json).

Close prior art includes Hasselgren et al.'s differentiable mesh and shading
optimization for simplification and LOD. Their full paper uses MSAA during
optimization for its shape-and-appearance prefiltering application to improve
silhouette visibility gradients while matching a supersampled target; it does
not state that MSAA is used for every simplification experiment. Reported 1-spp
results are rendered without AA unless noted. Thus differentiable fitting,
scale-specific appearance fitting, and MSAA-assisted silhouette gradients are
already established. The remaining experiment question is whether fitting a
hierarchy for a specified final reconstruction operator improves quality over
applying that same operator to unoptimized geometry, while retaining legal
cluster-DAG cuts and boundaries. The local three-cut CPU screen did not test
that operator or establish a gain, so this remains untested and is not a
novelty claim. [Full paper](https://users.aalto.fi/~laines9/publications/hasselgren2021egsr_paper.pdf) |
[Luebke and Erikson](https://dl.acm.org/doi/10.1145/258734.258847) |
[Luebke's detailed dissertation treatment](https://www.luebke.us/publications/pdf/dissertation.pdf) |
[Sander et al.](https://hhoppe.com/silclip.pdf)

Dou et al.'s [Differentiable Micro-Mesh Construction (CVPR 2024)](https://openaccess.thecvf.com/content/CVPR2024/papers/Dou_Differentiable_Micro-Mesh_Construction_CVPR_2024_paper.pdf)
is another close precedent. It optimizes displacement-based geometry against
multi-view image loss and selects adaptive per-triangle subdivision levels
from image-space improvement. Its representation and compact ray-tracing
target differ from a standard cluster-DAG triangle mesh, but differentiable
image-driven geometry fitting and adaptive LOD are not a novelty distinction.
Its evaluation holds out views of each optimized asset, not transfer to unseen
assets, and does not report fitting through final MSAA or temporal upscaling.
Any later comparison must state this overlap and test only the narrower
final-reconstruction-operator question.

DMesh++ (ICCV 2025) also reconstructs changing-topology meshes from multi-view
image loss and uses pixel-area antialiasing in a custom CUDA differentiable
renderer to obtain geometry visibility gradients. It reconstructs meshes from
observations rather than simplifying an authored mesh into a cluster-DAG LOD,
and does not evaluate its result through a separate final hardware MSAA or
upscaler pipeline. This rules out claiming topology-changing image optimization
or antialiasing-derived visibility gradients as new by themselves. See the
[paper](https://openaccess.thecvf.com/content/ICCV2025/html/Son_DMesh_An_Efficient_Differentiable_Mesh_for_Complex_Shapes_ICCV_2025_paper.html),
[supplement](https://openaccess.thecvf.com/content/ICCV2025/supplemental/Son_DMesh_An_Efficient_ICCV_2025_supplemental.pdf),
and [prior-art screen](docs/manymesh/siggraph-prior-art-screen-20261123.md).

Choi et al.'s [LTM (CVPR 2024)](https://openaccess.thecvf.com/content/CVPR2024/papers/Choi_LTM_Lightweight_Textured_Mesh_Extraction_and_Refinement_of_Large_Unbounded_CVPR_2024_paper.pdf)
is a close comparator for the simplify-then-optimize sequence. It applies
differentiable image loss to per-vertex deformation after geometry-aware QSlim
decimation, regularizes mesh shape and normals, and selectively subdivides and
re-decimates during training. Its full system reconstructs neural-SDF scenes
and optimizes a neural appearance field, so it is not a drop-in baseline for a
given authored asset. Still, Gate 2 must include an LTM-style fixed-LOD
render-guided vertex-deformation control on the same authored inputs, face
budget, training views, and final reconstruction operator, or document a
specific feasibility reason before scoring. A cluster-DAG result must improve
on this control as well as QEM and meshoptimizer; the DAG distinction alone is
not novelty. [Full-paper audit](docs/manymesh/siggraph-prior-art-screen-20261123.md).

The recent [T²-Splat preprint](https://arxiv.org/abs/2611.06974) is a close
neighbor: it combines QEM edge collapses, gradient-driven vertex splits,
multi-view image supervision, and scale-adaptive per-face mip-textures to reduce
aliasing and flicker. This closes broad claims to differentiable adaptive mesh
topology and scale-filtered appearance recovery. It reconstructs scenes from
images rather than building a cluster DAG for a supplied authored asset, and
it does not evaluate a separate final hardware MSAA or upscaler. Because its
task and renderer differ, it is required prior art but not a direct matched-face
baseline for the frozen source-mesh experiment. Any Gate 2 paper claim must show
that legal cluster-DAG optimization improves the output of the same specified
final reconstruction operator over unoptimized geometry; that distinction is
still untested and does not itself establish novelty. See the expanded
[prior-art screen](docs/manymesh/siggraph-prior-art-screen-20261123.md).

Hierarchy-level fitting also overlaps conceptually with [V3DG (SIGGRAPH
2025)](https://arxiv.org/html/2505.06523), which differentiably fits cluster
levels in a Gaussian representation. Boundary simplification overlaps directly
with [HLOD ASAP (2026)](https://doi.org/10.1111/cgf.70380): its publisher
preview describes a binary progressive-mesh hierarchy with per-neighbor
boundary PMs and compares against Quick-VDR's locked-boundary construction.
The full methods and quantitative results remain unavailable in the reviewed
sources. Triangle-mesh controls must also address
[Quick-VDR](https://diglib.eg.org/server/api/core/bitstreams/c7622379-a7d8-4af9-ae6e-977df7a26ea3/content).
Adaptive HLOD construction, parent-child vertex interpolation, and crack- and
popping-free view-dependent transitions are also described by Li's SIGGRAPH
Asia 2022 poster and CVMP 2023 paper ([2022 poster abstract](https://www.siggraph.org/wp-content/uploads/2023/01/SA-22-SIGGRAPH-Asia-2022-Posters.html),
[2023 proceedings abstract](https://www.siggraph.org/wp-content/uploads/2023/12/CVMP-23-Proceedings-of-the-20th-ACM-SIGGRAPH-European-Conference-on-Visual-Media-Production.html)).
Li's related i3D 2023 poster paper is available in full and details grid
partitioning, octree-like merges, parent-child displacement bounds, and
viewpoint-dependent vertex blending ([paper](https://i3dsymposium.org/2023/posters/rui_li_paper.pdf)).
It reports 82.4M aggregate HLOD triangles for a 60.0M-triangle source and
170 fps on an integrated-GPU desktop; these are not equal-face comparisons.
The CVMP paper's ACM full text was inaccessible during this review; see the
[prior-art screen](docs/manymesh/siggraph-prior-art-screen-20261123.md) for
review scope. The remaining experiment question is narrow: does fitting a
triangle-mesh hierarchy to a specified final reconstruction operator improve
quality over using that same operator on unoptimized geometry, while retaining
legal cuts and boundaries? This is unproven and is not yet a novelty claim.
Production prior art already uses TAA to blend subpixel Nanite LOD changes,
and Unreal TSR accumulates coverage to stabilize thin geometry; the frozen
two-asset placement control does not test those systems. Any later method claim
must measure an optimization gain over the same actual reconstruction operator,
not over an unfiltered image alone. See the
[prior-art screen](docs/manymesh/siggraph-prior-art-screen-20261123.md).

## Gate 1: evaluate the frozen placement control

Use the frozen adapter built on NVIDIA's public
[nvdiffmodeling](https://github.com/NVlabs/nvdiffmodeling) source on two
hash-pinned, redistribution-cleared meshes. This is a constrained fixed-
topology control, not a reproduction of the paper: its training call disables
MSAA and uses 2x supersampling with nvdiffrast edge antialiasing. Hasselgren et
al. use MSAA for shape and appearance prefiltering; the paper does not state
that every simplification experiment uses MSAA. Freeze source
meshes, held-out views, lighting, renderer, face targets, AA conditions, and
metrics before scoring. Compare at identical final face counts against current
ManyMesh placement, QEM, and meshoptimizer. Render all arms against a common
reference, both without AA and with the same 4× MSAA. Report LDR-FLIP, PSNR,
SSIM, silhouette/coverage, sampled surface and normal error, topology failures,
preprocessing time, peak memory, and face count. Do not use CPU timing as a
substitute for the documented CUDA baseline.

The pinned training call renders at 2x resolution, enables nvdiffrast edge
antialiasing, disables its MSAA option, and box-averages to 128 x 128. Gate 1
is a differentiable placement baseline, not optimization through the final
hardware 4x MSAA or an upscaler. Gate 2 must separately fit and score against
the same final reconstruction operator before supporting that claim.

This experiment does not train a neural network; it optimizes mesh vertex
positions from image-loss gradients. CUDA is an implementation requirement
of this frozen adapter, not of the optimization method: the adapter uses
nvdiffrast, whose rasterization, interpolation, texturing, antialiasing, and
gradients are CUDA GPU operations. A CPU experiment is possible with a
different differentiable renderer (for example, PyTorch3D's CPU rasterizer
and backward pass), but it changes the renderer and therefore must have a
separate protocol and receipt. Keep it as an exploratory laptop route; do not
pool its fit timings with the frozen CUDA run or describe it as an exact
reproduction.

This two-asset reused-development screen tests the frozen configuration only;
its held-out views do not establish generalization across assets.

**Pass only** if the control produces repeatable improvement on reserved views
at equal face count without topology regressions. A pass justifies a new,
asset-held-out study. If it fails, close this configuration and do not advance
to a custom DAG optimizer; the result does not falsify differentiable mesh
fitting in general.

## Gate 2: test the cluster-DAG distinction

### Image-quality and model-count protocol

Do not treat any single metric as an industry-standard verdict. For static
renders, use LDR-FLIP as the perceptual-difference measure, with PSNR and SSIM
as conventional full-reference checks; report silhouette XOR and sampled
surface/normal distance as task-specific geometry diagnostics, and LPIPS as a
complementary learned feature metric. Pin each implementation, color space,
resolution, viewing condition, and reference. FLIP was designed and evaluated
for rendered-image differences ([paper](https://research.nvidia.com/sites/default/files/node/3260/FLIP_Paper.pdf));
LPIPS is a learned perceptual metric calibrated against human patch judgments
([CVPR 2018 paper](https://openaccess.thecvf.com/content_cvpr_2018/html/Zhang_The_Unreasonable_Effectiveness_CVPR_2018_paper.html)).
Neither metric alone proves human preference. For moving-camera sequences,
add the graphics-specific full-reference video metric [CGVQM](https://doi.org/10.1111/cgf.70221)
and report switch-local flicker/popping diagnostics. Both the isolated
13-asset dynamic-LOD screen ([report](tools/mmmetrics/CGVQM_DYNAMIC_LOD_SCREEN_20261122.md))
and the eight-model Filament TAA/DAG-cut screen are now scored. The latter is
still only a development-fixture quality screen: it has no equal-time AA
comparison, hardware renderer timing, or held-out assets. See its
[protocol and report](tools/mmtrain/FILAMENT_MULTI_ASSET_AA_SCREEN_20261127.md).

The existing 21-model, six-class screen already supplies a broad negative
control result, but it has been examined and cannot serve as an untouched
confirmation set. Any frozen method that clears development gates must be
evaluated on at least 20 independently licensed, category-balanced assets,
with all views of an asset kept together and uncertainty resampled by asset
or source family. Report per-model results as well as the grouped aggregate;
do not count camera views as independent models. The 30-model pool meets the
asset-count target. A superseding camera manifest now holds out a contiguous
spherical cap with a 15-degree angular guard band and two distance bands; use
that split for a future frozen method. The legacy rendering-source hash has
drifted, so pin the active scorer source and binary again before any scoring.
The pool remains reserved until a method passes its development gate. See the
[camera manifest](tools/mmtrain/POLYHAVEN_REGION_BLOCKED_VIEWS_20261128.md).

The closest optimizer control is not only nvdiffmodeling or an LTM-inspired
offline fit. Deliot et al. demonstrate per-pixel stochastic gradients in a
conventional in-engine rasterizer using ID/UV buffers and compute shaders
([full paper](https://arxiv.org/abs/2404.09758)). Include an equivalent
fixed-topology, same-renderer control when the required contributor IDs can be
obtained; otherwise document the precise implementation or API limitation
before results are scored. The cited paper does not evaluate MSAA or temporal
upscaling, so those remain conditions to test, not assumed novelty.

The frozen nvdiffmodeling two-asset comparator still requires CUDA and remains
unrun; this is a limitation of that implementation, not a general requirement
for image fitting or local validation. Separate non-CUDA experiments on Iris
Xe/D3D12 and CPU have been completed. A non-CUDA feasibility probe on Iris
Xe/D3D12 succeeded with a 4x
multisampled `r32float` ID attachment and compute-side per-sample reads; the
same backend rejected `r32uint` multisampling. Both the plain Deliot-style
optimizer and the active-normal projection control failed, so there is no
active Gate-1 pass. Do not retune these closed configurations on the reused
views; any replacement needs a distinct optimization mechanism under a new
frozen protocol. See
the [probe report and receipts](tools/mmtrain/MSAA_ID_BUFFER_FEASIBILITY_20261127.md),
[fit result](tools/mmtrain/DELIOT_MSAA_PER_PIXEL_FIT_DEV_20261127.md), and
[protocol](tools/mmtrain/DELIOT_MSAA_PER_PIXEL_FIT_DEV_PROTOCOL_20261127.md).

Only after a Gate-1 path passes, optimize geometry across topology-distinct DAG
levels for post-reconstruction image quality. First isolate vertex placement
with fixed topology, then compare boundary treatments that allow simplification
without cracks. Check parent/child consistency, legal mixed cuts, manifoldness,
UV/material seams, transition stability, and displacement bounds.

Before freezing the Gate-2 method, use one composite image-space objective:
post-reconstruction RGB and normal terms at multiple scales, a differentiable
coverage or contour-distance term, and explicit edge-length, Laplacian,
neighbor-normal, and displacement regularizers. Set weights on development
assets only, then freeze the complete procedure and report loss-term ablations.
The contour term is a hypothesis, not a presumed dominant signal: the 21-model
source-reference diagnostic found a 16.3% mean squared-error share inside the
silhouette-XOR mask after 4x MSAA. Keep topology fixed for the placement
comparison.

The fixed `lambda=1` contour-frequency QEM control has since been evaluated
on 18 additional-to-preflight Poly Haven assets at exact frozen face targets.
All 18 passed the topology and boundary checks, but mean contour-minus-QEM
LDR-FLIP worsened by 0.00002790 (95% source-family interval
[-0.00000915, +0.00007072]); it missed both the improvement margin and the
interval gate. Mean PSNR rose 0.079 dB with an interval crossing zero. Close
this heuristic configuration and do not score the confirmation pool. This is
development-only validation on assets used by an earlier baseline study; it
does not validate hardware MSAA or compare against meshoptimizer. See the
[result](tools/mmtrain/CONTOUR_PRIORITY_QEM_POLYHAVEN_18_VALIDATION_RESULT_20261128.md),
[protocol](tools/mmtrain/CONTOUR_PRIORITY_QEM_POLYHAVEN_18_VALIDATION_PROTOCOL_20261128.md),
and [all per-view metrics](tools/mmtrain/contour_priority_qem_polyhaven_18_validation_RESULT_20261128.json).

Partition view directions by contiguous spherical regions, with a guard band
between fitting and evaluation regions, and include multiple distance bands.
The currently frozen 30-model camera schedule separates sampled directions
but does not hold out whole regions of the view sphere; it cannot support that
generalization claim. Preserve its manifest and scoring rules, but freeze a
superseding camera manifest before any Gate-2 fitting or scoring.

Compare with QEM, meshoptimizer cluster LOD, the frozen fixed-topology
placement control, an LTM-style fixed-LOD render-guided deformation control,
and progressive-boundary cluster methods. Apply the same authored inputs,
training views, geometry budget, and final reconstruction operator to both
learned/optimized controls. Use both equal-face and equal-complete-frame-time
comparisons. Count optimization, loading, memory,
selection, rendering, AA, and upscaling costs. A differentiable surrogate must
predict outcomes under the actual non-differentiable render pipeline.
For the LTM-style control, optimize vertex offsets on a frozen single-level
mesh with per-view image loss, a source-normal target, Laplacian smoothness, and
adjacent-face normal consistency. Keep the authored appearance fixed so this
control tests geometry optimization rather than a scene-specific appearance
field. Use the candidate's frozen differentiable approximation of the final
reconstruction operator during optimization, then score with the actual
renderer. This is an LTM-inspired control, not a full LTM
reproduction. If the DAG candidate changes topology, add a fixed-budget
split-and-redecimate control before scoring; otherwise topology change and
hierarchy optimization remain confounded.
Also include smoothing-only and equal-magnitude random-displacement controls;
they test whether any gain comes from image guidance rather than generic
regularization or simply moving vertices. Keep all arms at the same face budget
and report displacement, added storage, offline fitting cost, peak memory, and
complete runtime cost separately.
If TAA or temporal upscaling is the target operator, include a moving-camera
history sequence and compare against that same operator without geometry
optimization; Binary Opacity Grids already reports moving-camera TAA versus
SSAA for thin-geometry meshes. Static-frame or jitter-only scoring cannot
support a temporal-reconstruction claim.

Use a fresh, licensed, category-balanced confirmation set with at least 20
assets from five or more declared categories. A 30-model Poly Haven set is now
frozen across 25 source-family groups and nine categories. The source meshes,
matched-face exports, cameras, renderer, reference, metrics, and project-
specific practical margins are hash-pinned in the
[confirmation protocol](tools/mmtrain/POLYHAVEN_CONFIRMATION_PROTOCOL_20261125.md)
and [manifest](tools/mmtrain/polyhaven_confirmation_protocol_20261125.json).
No image scoring has been run; scoring remains disabled until the method
configuration passes Gate 1 and is frozen. Views from each asset stay in one
partition, and paired uncertainty is grouped by source family, not frame. The
candidate-pool selection history is in the
[pool report](tools/mmtrain/POLYHAVEN_CONFIRMATION_POOL_20261125.md) and
[original pool manifest](tools/mmtrain/polyhaven_confirmation_pool_20261125.json).

## Current blockers and stop conditions

BarramundiFish and Corset are frozen for input feasibility at the 50% request,
with 1,932 and 9,162 triangles per comparison arm. All three controls and the
full-source references have audited OBJ exports. The 30% grid supplied no
qualifying sets. [Matched inputs](tools/mmtrain/MATCHED_APPEARANCE_INPUTS_20261124.md)
The reserved-view scorer passed an identity check on a separate development
asset in native sampling and hardware 4× MSAA. The training inputs and camera
schedule are frozen for the [placement-only CUDA control](tools/mmtrain/appearance_cuda_protocol_20261124.json).
Both inputs passed CPU preparation. The NVIDIA extension and full fit still
need a CUDA-capable host. These two assets screen this configuration only. A
[Earlier Poly Haven preflight](tools/mmtrain/POLYHAVEN_CANDIDATE_TOPOLOGY_20261124.md)
adds twelve source topology passes across five categories; three pass the
exact-face check at the 50% request. A subsequent catalog-only expansion
reserved 30 eligible models across nine categories. The final confirmation
split and quality-scoring protocol are now frozen, but scoring remains gated on
a frozen method configuration. Details are in the
[expanded-pool report](tools/mmtrain/POLYHAVEN_CONFIRMATION_POOL_20261125.md)
and [confirmation protocol](tools/mmtrain/POLYHAVEN_CONFIRMATION_PROTOCOL_20261125.md).

A fresh `--prepare-only` repeat on 2026-11-25 reproduced both frozen per-asset
protocol files byte-for-byte and verified their input, script, scorer, and
upstream source hashes. It ran under the base Python environment (NumPy 2.5.4,
SciPy 1.15.3), which emitted SciPy's NumPy-version warning; rerun in the pinned
isolated environment for fitting. No CUDA rendering or quality scoring was
performed. See the [repeat receipt](tools/mmtrain/appearance_cuda_preflight_repeat_20261125.json).

DEODR was checked as a possible CPU-only fitting backend. The public source
could not be fetched and Cython is absent. A later host inventory found a
Microsoft-signed MSVC compiler outside `PATH`, but no extension build or
compatibility test has run. No CPU fit or image scoring was run. This closes
only that local fallback for now, not the frozen CUDA experiment. See the
[CPU-backend preflight](tools/mmtrain/DEODR_CPU_BACKEND_PREFLIGHT_20261125.md).

A second CPU-backend probe found ignored local builds of Mitsuba 3.9.0 and
Dr.Jit 1.4.0. On this Windows host, Mitsuba's native extension is blocked by
Code Integrity; no local render or fit ran. Separately, the Ubuntu hosted
runner completed a Mitsuba `llvm_ad_rgb` projective-silhouette fit on two reused
assets. Its held-out-view image results were mixed and it is not an equivalent
run of the frozen placement protocol. See the [local preflight](tools/mmtrain/MITSUBA_CPU_BACKEND_PREFLIGHT_20261125.md)
and [CPU fit report](tools/mmtrain/PROJECTIVE_SILHOUETTE_CPU_20261124.md).

A separate CPU full-RGB fitting screen is now frozen to test the ordinary-CPU
route without re-labeling silhouette-only evidence. It uses the same two reused
Khronos development assets, fixed topology and exact-face meshoptimizer
initialization, neutral-material direct illumination, 16 fitting views and 24
reserved views. Per-asset advancement requires lower reserved-view mean
LDR-FLIP, no more than 0.10 dB pooled PSNR loss, no more than 0.001 mean SSIM
loss, and valid topology and boundaries. This is only a renderer/optimizer
feasibility screen; even a pass requires a new licensed asset-held-out study.
The [frozen protocol](tools/mmtrain/PROJECTIVE_RGB_CPU_PROTOCOL_20261125.md)
and [Ubuntu workflow](.github/workflows/manymesh-projective-rgb-cpu.yml) are
published. The first two runs failed before rendering because the new script
imported a broken dependency chain from a prior contour experiment; no image
results were produced. The isolated-helper fix completed both assets and
uploaded raw artifacts in [run 45639236184](https://github.com/new-tonAA/ManyMesh/actions/runs/45639236184).
Both artifacts passed the independent source/hash, camera-split, metric,
geometry, boundary, displacement, and frozen-decision verifier. A local D-drive
WSL2 rerun also passed the original meshoptimizer-initializer gate on both
assets, but the exact-face QEM control was mixed: QEM beat the fitted mesh on
the candle holder, while the fit beat QEM on the shoe. The QEM-initialized fit
then lost to the same-face meshoptimizer-initialized fit on the shoe by 5.4214
dB PSNR, 0.001038 SSIM, and 0.001950 LDR-FLIP, failing the stronger-baseline
gate. Close both CPU RGB-fit initializations under these procedures and keep
the reserved 30-model pool unscored. These two reused assets establish local
feasibility only, not asset generalization or a method claim. The CUDA-specific
nvdiffmodeling placement control remains a separate optional comparator; it is
not required to validate these local negative results.
See the [frozen CPU RGB protocol and execution history](tools/mmtrain/PROJECTIVE_RGB_CPU_PROTOCOL_20261125.md),
[QEM development control](tools/mmtrain/PROJECTIVE_RGB_CPU_QEM_CONTROL_DEV_20261126.md),
and [QEM-initialized four-arm result](tools/mmtrain/PROJECTIVE_RGB_QEM_INITIALIZED_FIT_DEV_20261127.md).

Stop if the matched-face baseline loses, if a result depends on tuned views or
assets, if the surrogate fails to rank real-pipeline results, if boundary or
topology checks fail, or if total cost removes the quality gain. A mobile claim
requires a physical phone; a preference claim requires a user study. A benchmark
or silhouette analysis alone is not a SIGGRAPH main-track method contribution.

## Existing evidence

- [13-asset silhouette-fusion report](tools/mmtrain/SILHOUETTE_GUIDE_FUSION_20261122.md)
- [Repeat receipt](tools/mmtrain/silhouette_guide_fusion_720p_repeat_20261123.json)
- [Moving-camera desktop screen](tools/mmtrain/DYNAMIC_INSTANCE_LOD_MOVING_20261123.md)
