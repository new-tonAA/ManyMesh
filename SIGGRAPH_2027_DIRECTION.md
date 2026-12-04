# SIGGRAPH 2027 research direction

The current go/no-go evidence is summarized in the
[SIGGRAPH 2027 submission gate](SIGGRAPH_2027_SUBMISSION_GATE.md). It records
the closed controls, the missing complete-cost/mobile evidence, and the single
kind of new hierarchy experiment that could reopen a paper-method claim.

Updated 2026-12-14. The technical paper still needs a method that wins
against a strong baseline and transfers to untouched assets. The official
2027 Technical Papers deadlines are 21 January for the submission form,
28 January for the paper and supplements, and 29 January for checksum
uploads and author requirements. All three are at 22:00 UTC.
[SIGGRAPH 2027 Technical Papers](https://s2027.siggraph.org/program/technical-papers/#timeline)

## Single active candidate

All earlier FSR1, differentiable image-fit, parent-choice, and fixed-topology
fit variants are closed historical controls. The only active branch is a
quality-constrained cost-aware cut: keep the official meshoptimizer v1.3
hierarchy and legal boundaries fixed, measure each refinement's marginal
quality and complete cost, and select the cheapest cut that stays above a
held-out FLIP/silhouette/SSIM/topology floor. The strongest comparator is the
unmodified v1.3 cut under the same camera path and hardware. The hypothesis is
rejected unless it reduces complete GPU frame time or vertex/triangle
bandwidth on untouched assets without a quality regression. This is not yet a
SIGGRAPH contribution; no mobile claim is allowed before a hardware-phone
measurement. The next implementation uses a worst-view quality floor instead
of a scalar threshold; its contract is recorded in the [multi-view selector
report](tools/mmgeo/MULTIVIEW_QUALITY_FLOOR_SELECTOR_20261204.md). See the
[frozen experiment gate](MANYMESH_NEXT_EXPERIMENT_GATE.md). A three-view Iris
Xe calibration rejects the previous ratio cut at equal faces; it is plumbing
evidence, not held-out or SIGGRAPH evidence. See the [calibration
report](tools/mmgeo/MULTIVIEW_HARDWARE_QUALITY_FLOOR_CALIBRATION_20261204.md).
The same protocol on GlassBrokenWindow loses to same-face meshoptimizer by
2.48 dB mean PSNR and is 2.15% slower after matched normals; this is
cross-asset development evidence, not held-out confirmation. See the [cross-asset screen
report](tools/mmgeo/MULTIVIEW_HARDWARE_CROSS_ASSET_20261204.md).

The Android hardware preflight found no `adb`, SDK/NDK, emulator, or physical
device path on the workstation. Keep mobile performance **not measured** and
do not substitute emulator or llvmpipe timings; the preflight is recorded in
[the hardware note](tools/mmtrain/ANDROID_HARDWARE_PREFLIGHT_20261204.md).

The zero-quality-loss cut-local compaction baseline was checked for a transfer
corollary. At 64 KiB MMB pages, selected node pages cover essentially the full
node payload on the two small cuts; the larger cabinet leaves only a 4.6%
optimistic whole-blob lower bound after metadata and sparse source positions.
Smaller-page accounting is a locality diagnostic only. This remains an
implementation baseline, not a second research branch or a mobile claim; any
format change requires a new gate against meshopt/Draco and a real range trace.
See the [streaming audit](tools/mmgeo/STREAM_LOCAL_VERTEX_COMPACTION_AUDIT_20261214.md).

The follow-up static-sidecar screen serialized the exact selected cut and
removed 57.7--71.8% of raw bytes across three development assets. Because the
sidecar drops progressive hierarchy metadata and Draco/meshopt already provide
stronger static compression, this is an asset-load engineering option rather
than a new paper method. It has no network, phone, or power measurement; keep
the public format unchanged until an attribute-complete range-transfer gate
passes. Its 20-bit Draco decode p50 was 0.10--0.85 ms on the desktop CPU only.
See the [sidecar codec screen](tools/mmtrain/STATIC_SPARSE_SIDECAR_CODEC_SCREEN_20261214.md).

A ten-repetition WSL loopback trace then measured request fan-out: selected MMB
pages took 3/3/11 HTTP requests for bronze/armchair/cabinet, while one static
sidecar took one request per asset. Sidecar p50 wall time was 69.39--91.11%
lower and fetched bytes were 57.70--68.13% lower. Treat this as a local
asset-load engineering trace only; it is not mobile/WAN evidence and does not
change the decision to keep the public format and paper method closed. See the
[trace](tools/mmtrain/STATIC_SIDECAR_LOCAL_TRANSFER_TRACE_20261214.md).

The position-only cabinet artifact was not accepted as complete-render
evidence. Re-exporting the same selected cut with an eight-float schema,
material, and submesh records produced a 307,932 B sidecar; its triangle-position multiset
matches the old artifact at `1e-6`. It is 60.24% below the full MMB and 55.06%
below the selected-page bytes; the loopback p50 was 5.65 ms versus 52.45 ms
for 1 versus 11 requests. This tightens the engineering baseline but remains
non-mobile, non-WAN evidence and does not reopen a paper method. See the
[attribute audit](tools/mmtrain/STATIC_SIDECAR_ATTRIBUTE_UPGRADE_20261214.md).
The GPU audit found zero normals in all sidecar vertices, so its 44.13 dB CPU
position diagnostic is not lit-render evidence. On Iris Xe/D3D12 it scored
14.58 dB / 0.848812 SSIM / 0.219688 FLIP at 0.1473 ms p50; meshoptimizer at
the same faces scored 48.41 dB / 0.995762 / 0.001036 at 0.1647 ms.
Copying source normals at exact-position matches and generating area normals for
the remaining 28 vertices raised a diagnostic sidecar to 28.47 dB / 0.952933 /
0.049605 at 0.1484 ms, but this remains far below meshoptimizer and is not a
faithful per-corner attribute export.
Keep the sidecar as an asset-load baseline only; it does not supply the paper's
quality contribution. Both cuts preserve all 1,112 source directed boundary
edges and pass the topology check. See the [corrected sidecar audit](tools/mmtrain/STATIC_SIDECAR_ATTRIBUTE_UPGRADE_20261214.md).

The first whole-asset per-node frontier preflight now materializes and scores
all 159 targets of the saved armchair DAG. Its exact 1,337-face stored cut is
6.32 dB below the normal-parity meshoptimizer control, has +0.00523 mean FLIP,
and is 7.87% slower at p50 GPU time. An older zero-normal receipt is excluded
as incomparable. This validates the receipt-generation plumbing but does not test
the still-open official meshoptimizer-hierarchy controller; see the
[frontier preflight](tools/mmgeo/NODE_QUALITY_FRONTIER_PREFLIGHT_20261204.md).
The pinned upstream ClusterLOD demo is now exportable as a research-only
group/cluster refinement graph. Its native level-one cut was 2.995 dB below
the fair meshoptimizer control and 6.77% slower; this supplies the missing
hierarchy input but is not yet a quality-aware mixed-cut result. On the checked
asset the graph is a complete-asset level chain, not a set of independently
refinable spatial regions, so a partitioned crack-free hierarchy is still a
hard prerequisite. See the [official ClusterLOD preflight]
(tools/mmgeo/OFFICIAL_CLUSTERLOD_LEVEL_PREFLIGHT_20261204.md).

The latest offline fitting control starts from meshoptimizer cuts and moves
vertices with the existing CPU projective-RGB optimizer. It improves same-face
FLIP on the armchair, but the 699-face fit remains 2.344 dB below the unfit
937-face cut and has 12.3% higher FLIP; the cabinet renders are effectively
unchanged. This closes fitting as a performance candidate for this protocol,
while retaining it as a documented feasibility control. It is not a second
branch, a mobile result, or a SIGGRAPH contribution. See the [fitting hardware
screen](tools/mmtrain/FIXED_LOD_PROJECTIVE_FIT_HARDWARE_SCREEN_20261204.md).

The first exported quality-floor choice was then re-rendered rather than
treated as a solver-only result. Its original receipt used zero normals for the
source/control, so its 11.34 dB comparison is invalid for a lit render and is
retained only as a historical audit trail. Close this proxy implementation;
the broader line remains conditional on measured per-view quality and
complete-cost receipts. See the [superseded selector hardware recheck]
(tools/mmgeo/QUALITY_FLOOR_SELECTOR_HARDWARE_RECHECK_ARMCHAIR_20261204.md)
and the corrected [normal-parity frontier preflight]
(tools/mmgeo/NODE_QUALITY_FRONTIER_PREFLIGHT_20261204.md).
The same proxy then failed on `bronze_ray_statue`: 882 faces were only 1.55%
faster than the 922-face meshoptimizer cut, while mean PSNR was 25.08 dB lower
and FLIP was 20.1x higher. Close the proxy across both development assets; a
measured-receipt selector remains only a conditional future test. See the
[cross-asset recheck]
(tools/mmgeo/QUALITY_FLOOR_SELECTOR_HARDWARE_RECHECK_CROSS_ASSET_20261204.md).
The fixed-topology projective fitter was separately screened on bronze ray:
its CPU proxy gained +1.47/+1.65 dB, while the Iris Xe result lost 0.40/1.39 dB
and worsened FLIP at 716/744 faces. Close this fitting configuration across
the three development assets; CPU proxy gains are not a hardware quality or
performance result. See the [cross-asset fitting screen]
(tools/mmtrain/FIXED_LOD_PROJECTIVE_FIT_CROSS_ASSET_HARDWARE_20261204.md).
The historical 491-face CPU exception on that asset also loses by 2.71 dB
mean PSNR under the same hardware protocol and is closed.
An index-cache reorder preserved all image metrics but was 0.73% slower in a
longer Iris Xe screen, so it is not a method candidate. The next experiment
must change hierarchy construction, batching, or the cost model rather than
another local reorder.

The first batching control is now closed as well. On nine frozen mixed-scene
view/layout pairs, baking the existing instance transforms into one indexed
buffer reduced seven draws to one but increased median GPU time by 3.48% for
the source arm and 2.22% for the depth-2 cluster arm. PSNR, SSIM, and LDR-FLIP
were unchanged to the reported precision. This is conventional engineering
evidence, not a contribution; any remaining performance proposal must change
meshlet/hierarchy construction or use a measured tile-aware cost model. See
the [static batching screen](tools/mmtrain/STATIC_BATCHING_SCREEN_20261204.md).
A repeated single-object isolation also found no draw-count shortcut: the same
1,337-face armchair geometry rendered as 33 draws versus one draw differed by
only 0.26% at p50. Close a global-root-only performance claim; a remaining
candidate must change complete-frame work or hierarchy geometry. See the
[global-root proxy](tools/mmgeo/MULTIDRAW_GLOBAL_ROOT_PROXY_CHINESE_ARMCHAIR_20261204.md).

BC-18's global-locked construction was checked at an exact 6,204-face budget
on `rock_09` with two repeated Iris Xe/D3D12 offscreen runs. It was 3.16%–5.12%
slower than official cluster v1.3 and lost 0.1721 dB mean PSNR and 0.000695
mean SSIM; minor FLIP and silhouette changes were insufficient for the
all-metric gate. This closes the offline global-quality construction as a
performance method under this screen; the harness is not complete-frame or
mobile evidence. See the [hardware screen](tools/mmgeo/BC18_GLOBAL_LOCKED_HARDWARE_SCREEN_20261204.md).

A lossless MMB node-order control was screened next. Level-major order gave a
4 KiB-page median reduction of only 4.25% across ten existing graphs, regressed
some small graphs, and gave 0% median change at the default 64 KiB page size.
The production parser accepted the remapped files, but no network or hardware
gain was measured. This closes node-order-only layout as a contribution; it is
retained only as a documented streaming control. See the [page-locality
screen](tools/mmgeo/MMB_PAGE_LOCALITY_SCREEN_20261204.md).

BC-20 extended lower-budget, boundary-locked global v1.3 simplification to
the eight-asset development cohort. Only 1/8 assets passed the frozen quality
and GPU-pass gate; the locked arm averaged −0.562 dB PSNR despite a 4.86%
mean speed reduction. This closes that construction as a stable candidate.
An exhaustive one-step parent-coarsening probe then tested all 20 legal local
replacements in the saved Pirate and Monkey DAGs. None met the 5% GPU-cost
floor with the quality margins (0/20 passed); this closes local coarsening of
the existing hierarchy as well. See the [cross-asset screen
report](tools/mmgeo/LEGAL_PARENT_COARSENING_CROSS_ASSET_20261204.md). The
remaining active line is therefore still only the untested measured
quality-floor controller; no SIGGRAPH method has been validated. A first
screen on a frozen PolyHaven `bronze_ray_statue` entry also failed to reopen
the current hierarchy: with normal parity at 922 matched faces, ManyMesh was
1.66% slower and lost 7.3305 dB mean PSNR and 0.001585 mean LDR-FLIP to
meshoptimizer. This is
new-asset development evidence, not held-out confirmation; see the
[bronze-ray report](tools/mmgeo/MULTIVIEW_HARDWARE_UNTOUCHED_BRONZE_RAY_20261205.md).
A second PolyHaven furniture asset, `chinese_armchair`, also failed at 1,337
matched faces: with the same normal-parity correction, ManyMesh was 4.16%
slower and lost 5.8709 dB mean PSNR and 0.004368 mean LDR-FLIP. Neither this
nor the bronze-ray run is the reserved
held-out confirmation study; see the
[armchair report](tools/mmgeo/MULTIVIEW_HARDWARE_UNTOUCHED_CHINESE_ARMCHAIR_20261205.md).
An exhaustive forced-node neighborhood on the same 150-node armchair DAG
found 0/150 quality passes; its fastest legal replacement was still 2.49%
slower than meshoptimizer and its best PSNR candidate remained 1.58 dB
behind. This closes local one-node selection changes, not a new hierarchy or
context-aware construction. A genuinely different 64/64 cluster partition
also scored 32.40 dB at the same faces and was 4.83% slower than meshoptimizer,
so cluster-size-only construction is closed as well; see the
[64/64 control](tools/mmgeo/MULTIVIEW_HARDWARE_CLUSTER64_CHINESE_ARMCHAIR_20261205.md).

The finite grid is now closed: 32/32 reached the exact face count but scored
32.4005 dB and was 3.39% slower, while 256/256 selected 1,335 rather than the
1,337-face budget and is therefore ineligible for a quality ranking. See the
[32/32 and 256/256 control](tools/mmgeo/MULTIVIEW_HARDWARE_CLUSTER32_256_CHINESE_ARMCHAIR_20261205.md).
The existing normal-cone clustering option was separately screened at 1,335
matched faces: it remained 5.8005 dB below meshoptimizer and 1.60% slower.
This closes cone weighting as a baseline, not a new method; see the
[cone-weight control](tools/mmgeo/MULTIVIEW_HARDWARE_CONE_WEIGHT_CHINESE_ARMCHAIR_20261206.md).

A preregistered parent-grouping screen on the same armchair tested
`dag-group=2,4,8,16` with all cluster limits and budgets fixed. Every variant
produced the byte-identical normalized 1,337-face cut used by the default
screen; the only differences were intermediate DAG metadata and an unmeasured
MMB-size change. Close grouping-only construction rather than presenting it as
a performance result. See the [grouping screen](tools/mmgeo/DAG_GROUPING_ARMCHAIR_SCREEN_20261205.md).

A contour-aware exact-budget DP over the saved DAG recovered about 5.22 dB
against the weak ManyMesh cut and reduced FLIP, but remained 0.6556 dB below
meshoptimizer, worsened silhouette XOR by 0.000392, and was 5.30% slower in
two offscreen GPU runs (5.30–6.88%). Close this fixed grazing-normal proxy configuration;
the signal does not pass the all-metric quality/cost gate or establish a new
method. See the [contour-aware screen](tools/mmgeo/CONTOUR_AWARE_DAG_ARMCHAIR_SCREEN_20261205.md).

An exhaustive one-node neighborhood around that contour cut then forced all
150 legal nodes. Only 31 outputs were exactly 1,337 faces, and all 31 shared
one normalized geometry hash; the other 119 were budget-ineligible. Thus the
matched-face neighborhood has 0/31 quality passes and 0/31 full quality-plus-
5%-cost passes. This closes local selection on the fixed hierarchy. The next
single active experiment must change hierarchy construction or use a measured
tile-aware cost model; further selector-weight sweeps are not justified. See
the [neighborhood screen](tools/mmgeo/CONTOUR_AWARE_NEIGHBORHOOD_ARMCHAIR_SCREEN_20261205.md).

A bounded multi-node oracle next exported 64 distinct, exact-1,337-face
composites from that same DAG. None passed the quality bundle; the best PSNR
was 33.9426 dB versus meshoptimizer's 39.1457 dB, and the fastest candidate
was 1.55% slower. This closes finite reallocation of the saved hierarchy, not
new hierarchy construction. The next experiment must change hierarchy
geometry or introduce a measured tile-aware construction objective. See the
[multi-node screen](tools/mmgeo/MULTINODE_COMPOSITE_ARMCHAIR_SCREEN_20261206.md).

A research-only tile-aware grouping policy then changed parent organization
using projected 16x16 tile unions over three frozen views. The selected mesh
had the same canonical triangle set and image metrics as the baseline, while
its Iris Xe p50 was 3.58% slower than meshoptimizer. Close grouping-only tile
awareness; the remaining experiment must change parent geometry or cluster
construction itself. See the [tile-aware grouping screen](tools/mmgeo/TILE_AWARE_GROUPING_ARMCHAIR_SCREEN_20261206.md).

The first such construction change allowed cluster partitioning across
UV/normal chart seams (`splitCharts=0`). It changed the armchair graph from
150 nodes to 81 and recovered 4.0525 dB mean PSNR over the weak ManyMesh cut,
but still lost 1.8184 dB to same-face meshoptimizer and was 4.19% slower on
Iris Xe. The strict quality-plus-cost gate was 0/1 despite valid topology.
Close this setting rather than tuning it; it confirms that hierarchy geometry
is the remaining lever, but does not establish a SIGGRAPH method. See the
[unsplit-chart screen](tools/mmgeo/UNSPLIT_CHARTS_ARMCHAIR_SCREEN_20261206.md).

The next construction control used a vertex-cache-optimized order with
`buildMeshletsScan`. It changed the hierarchy but lost 5.8751 dB mean PSNR to
meshoptimizer and was 1.55% slower at the matched 1,337-face cut; the strict
gate was 0/1. Close cache-scan construction and retain the greedy default.
This is another negative control, not a SIGGRAPH method. See the [cache-scan
screen](tools/mmgeo/CACHE_SCAN_CLUSTER_ARMCHAIR_SCREEN_20261207.md).

The frozen `splitCharts=0` construction was transferred without retuning to
untouched `bronze_ray_statue`. It lost 7.8963 dB mean PSNR to meshoptimizer and
0.5657 dB to that asset's default ManyMesh cut; its 0.28% p50 advantage missed
the 5% cost gate. Close chart crossing as a transferable method. See the
[bronze-ray transfer screen](tools/mmgeo/UNSPLIT_CHARTS_BRONZE_RAY_TRANSFER_20261208.md).

The frozen projected-tile parent grouping was transferred as well. It lost
7.6864 dB mean PSNR to meshoptimizer and was 1.92% slower at the matched
922-face cut; the strict gate was 0/1. Close tile-aware grouping as a
transferable method. A future cost model must be coupled to quality rather
than use tile unions as a standalone objective. See the [bronze-ray tile
transfer screen](tools/mmgeo/TILE_AWARE_GROUPING_BRONZE_RAY_TRANSFER_20261208.md).

An overdraw-aware triangle reorder before greedy meshlet construction was
tested on both assets. It produced byte-identical DAGs and selected geometry
to the unsplit-chart controls, so no quality or cost changed; close it as a
no-op rather than a contribution. See the [overdraw screen](tools/mmgeo/OVERDRAW_CLUSTER_TRANSFER_SCREEN_20261209.md).

A frozen four-budget frontier then compared the default DAG with same-face
meshoptimizer on both `bronze_ray_statue` and `chinese_armchair`. ManyMesh was
2.10--11.40 dB lower in mean PSNR at all eight matched budgets. It never met
the 5% cost reduction gate; five pairs were slower, and the closest armchair
point was still 2.10 dB lower and 4.65% slower. This closes the default
construction as a performance-quality candidate. It is desktop development
evidence, not held-out or phone evidence; see the [frontier receipt](tools/mmgeo/MULTI_BUDGET_HARDWARE_FRONTIER_20261210.md).

A larger scale check on topology-clean `chinese_cabinet` did not change that
decision. At four exact face budgets, ManyMesh was 18.34--22.74 dB lower in
mean PSNR and 0.0467--0.0501 higher in mean LDR-FLIP than meshoptimizer, even
though the offscreen Iris Xe GPU pass was 8.28--13.46% faster. This is a
development-asset desktop result, not a held-out or phone claim; it closes the
current construction's scale rescue and leaves quality-preserving cost
reduction as the only active objective. See the [cabinet frontier receipt](tools/mmgeo/MULTI_BUDGET_HARDWARE_FRONTIER_CHINESE_CABINET_20261212.md).

A fixed attribute-QEM-off control on the same cabinet was budget-ineligible:
all requested cuts exported 10,276 faces instead of the 10,184-face 65% control.
It supplies no quality ranking and does not reopen the construction. See the
[budget screen](tools/mmgeo/ATTRIBUTE_QEM_OFF_CABINET_BUDGET_SCREEN_20261204.md).

Cut-local vertex compaction was measured separately as an engineering control.
It preserves the exact selected geometry while reducing vertex slots by 53.0%
on bronze ray and 49.5% on the armchair at the tested cuts. This is useful for
resident/transfer-byte accounting, but it is not a novel method and no stable
GPU-ms or phone gain was found in the small-buffer Iris Xe probe. See the
[compaction screen](tools/mmgeo/CUT_LOCAL_VERTEX_COMPACTION_SCREEN_20261211.md).

The larger cabinet follow-up reduced the 10,184-face ManyMesh payload by 54.7%
and improved the upload proxy by 21.63%, but changed draw p50 by only 0.31%; a
same-face meshoptimizer control changed it by 0.55%. The images were
byte-identical. This keeps compaction as a strict byte/residency baseline and
does not turn it into a frame-time or mobile claim. See the [cabinet compaction
screen](tools/mmgeo/CABINET_COMPACTION_HARDWARE_SCREEN_20261212.md).

A global simplification-chain control was also tested as a genuinely different
hierarchy shape. At six exact same-face cabinet points it remained 13.37--26.37
dB below meshoptimizer and 0.0496--0.0514 higher in mean LDR-FLIP, with only
1.73--4.00% lower offscreen Iris Xe p50. Close this construction; changing the
hierarchy shape alone is not enough. See the [global-chain screen](tools/mmgeo/GLOBAL_CHAIN_HARDWARE_SCREEN_CHINESE_CABINET_20261213.md).

A distance sweep then tested whether a far camera could make the current cut
useful. At z=11.2, the 7,050-face ManyMesh cut reached 0.00802 mean FLIP but
was 6.04% slower than same-face meshoptimizer at 0.00125 FLIP; the 5,484-face
pair was 7.96% slower. Close distance-only relaxation; screen-space selection
still needs a new quality-preserving construction. See the [distance screen](tools/mmgeo/DISTANCE_QUALITY_FLOOR_SCREEN_CHINESE_CABINET_20261213.md).

A pre-registered `partition_size` sweep on the pinned ClusterLOD copy finally
created spatial groups. The only matched 1,335-face arm (`partition_size=8`)
lost 0.4998 dB mean PSNR and was 5.99% slower than meshoptimizer. Its coarse
groups share child groups, so the stock links still do not certify a legal
crack-free mixed cut. Close partition-size-only construction; the remaining
candidate must rebuild disjoint spatial regions and lock their interfaces. See
the [partition screen](tools/mmgeo/CLUSTERLOD_PARTITION_SCREEN_20261214.md).

A disjoint-parent research mode then removed the overlapping child links by
keeping each parent region intact. Although the graph audit passed, the first
1,332-face mixed frontier had a duplicate geometric face and 142 boundary
edges, and scored 16.73 dB below the exact-budget stock control. Close naive
disjoint grouping; the remaining candidate needs boundary-compatible
simplification, not only non-overlapping graph links. See the [disjoint-parent
screen](tools/mmgeo/CLUSTERLOD_DISJOINT_GROUP_SCREEN_20261214.md).
Enumerating all 392 one-group-per-region frontiers found 45 topology-valid
choices; the native level and two nearest stock-comparable alternatives still
failed the quality/cost gate. This is evidence against the naive construction,
not a claim that every boundary-aware hierarchy is closed.

The next boundary-preserve prototype kept every triangle touching a locked
inter-region vertex and simplified only group interiors. The graph and
frontier audits passed (24/150 frontiers topology-valid), but the exact
1,337-face candidate was 0.7695 dB lower in mean PSNR, 0.000906 higher in
LDR-FLIP, 0.000392 worse in silhouette XOR, and 8.11% slower than stock
meshoptimizer on Iris Xe/D3D12. Close this mechanism as a negative
quality/cost result; it is not a SIGGRAPH contribution. See the [boundary
screen](tools/mmgeo/CLUSTERLOD_BOUNDARY_PRESERVE_SCREEN_20261214.md).
The same frozen configuration was transferred to `bronze_ray_statue`: its
graph audit passed, but the exact 922-face frontier had one non-manifold edge
and no topology-valid frontier matched the stock budget. The ineligible raster
diagnostic was 5.4777 dB below meshoptimizer and 4.85% slower. Close the
boundary-preserve construction across these two development assets; a new
candidate must change the hierarchy objective or representation.
The complete armchair level curve confirms there is no hidden budget point:
near-matched levels were 1.05--6.98% faster only with image regressions, while
the only quality-improving level was 1.65% slower. See the [full-level curve]
(tools/mmgeo/CLUSTERLOD_BOUNDARY_FULL_CURVE_SCREEN_20261214.md).
A lossless vertex-fetch remap was also measured: it preserved all image metrics,
but its 28.8% byte reduction came from unused exporter vertices and did not
reduce Iris Xe p50 (0.20--0.34% slower on armchair; 0.095% slower on cabinet).
Treat this as export hygiene, not the active algorithm. See the [vertex-fetch
screen](tools/mmgeo/VERTEX_FETCH_LAYOUT_SCREEN_20261205.md).
All 24 topology-valid mixed frontiers of the same boundary-preserve graph were
then scored against stock: 15 met the four quality floors, but none met the 5%
GPU-cost margin; the fastest quality-floor row was 0.84% slower. This closes
mixed selection for that construction. See the [mixed-frontier screen]
(tools/mmgeo/CLUSTERLOD_MIXED_FRONTIER_HARDWARE_SCREEN_20261214.md).

A preregistered extension tested uniform ratios 0.55, 0.60, and 0.65 on the
same armchair DAG. None reduced Iris Xe p50 time against the 1,337-face
meshoptimizer control; ratio 0.65 was still 0.3982 dB lower in mean PSNR and
5.63% slower. Close this ratio extension as well. The remaining candidate must
change hierarchy construction or the measured cost model, not add another
ratio or threshold. See the [multi-budget report](tools/mmgeo/MULTIVIEW_HARDWARE_RATIO_EXTENSION_CHINESE_ARMCHAIR_20261204.md).

The frozen same-child parent-choice screen also failed: substituting one
already-built legal parent left all eight final FSR1 images byte-identical at
the same face count and boundary. This closes that specific pair and gives no
evidence for a useful parent-selection mechanism; see the
[protocol](tools/mmgeo/FSR1_SHARED_PARENT_ALTERNATIVE_SCREEN_PROTOCOL_20261129.md)
and [result](tools/mmgeo/FSR1_SHARED_PARENT_ALTERNATIVE_SCREEN_RESULT_20261129.md).
The tested hierarchy-level final-AA image-fit configurations have failed on
one reused development asset. A single-cut CPU preflight, a shared-position
three-cut fit, its 640×640 full-resolution follow-up, and an independent-cut
upper-bound diagnostic all lost to the strongest eligible fitted controls.
The independent-cut fit improved the raw DAG cuts but still lost by 1.76–7.00
dB PSNR and broke cross-level vertex identity. These results close the tested
position-fit family; they do not establish that every possible hierarchy
method fails. The post-hoc local Iris Xe D3D12 4× MSAA recheck of the earlier
three-cut fit preserved that negative ranking; it did not score geometry
optimized through the final AA operator. A separate frozen
Deliot-style D3D12 fit also failed: neither arm accepted an update, and
ManyMesh lost to exact-face meshoptimizer on the reused asset. Its active-normal
projection follow-up accepted one of four ManyMesh updates, worsened FLIP, and
still lost to meshoptimizer by 6.343 dB. A further exact fraction-to-boundary
control accepted 3/4 ManyMesh updates but only 2/4 meshoptimizer updates,
missing its frozen 3/4-per-arm training-feasibility gate; no image-quality
views were scored. These controls close the tested local fixed-topology
stochastic raster-fit route. They do not test every constrained hierarchy
objective. The cited work is a bounded map for verification, and a search that
finds no paper is not evidence that none exists.

A later local D3D12 coverage probe inferred the Iris Xe 4x-MSAA sample
positions, but the CPU capture using those positions failed parity (minimum
correlation 0.7973, maximum NRMSE 0.20497). A corrected primary-emission path
then passed six-view `direct_projective` primal parity (minimum correlation
0.996081, maximum RMSE 0.012337). On fresh geometry-feasible directions, its
32-direction comparison passed the frozen derivative-fidelity gate: Spearman
rho 0.890029 (95% direction-bootstrap interval [0.736884, 0.953664]) and
27/32 derivative signs agreed. This permits a separately frozen development
optimizer study only. It does not establish image-quality improvement,
strong-baseline wins, generalization, or a SIGGRAPH contribution. The older
gradient results from the mismatched CPU scene remain ineligible. See the
[matched-gradient protocol](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_GRADIENT_PROTOCOL_20261127.md),
[report](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_GRADIENT_20261127.md),
and [raw score](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_GRADIENT_SCORE_20261127.json).

A fixed-topology pilot then used the corrected operator to optimize the
2,286-face meshoptimizer control on four views and score two held-out views on
the local D3D12 4x-MSAA backend. All eight constrained steps were accepted and
training MSE improved by 15.1%, but held-out mean MSE regressed by 0.531%; one
held-out view regressed by 6.188%. The frozen gate failed, so this configuration
is closed. It did not fit a ManyMesh hierarchy, compare equal-face QEM, or
measure full-color perceptual metrics. See the
[protocol and report](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_OPTIMIZER_20261127.md),
[score](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_OPTIMIZER_SCORE_20261127.json),
and [per-view D3D12 receipt](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_OPTIMIZER_D3D12_20261127.json).

A separate frozen follow-up applied the corrected objective to the shared DAG
and equal-face controls at 640×640, on fresh whole-direction holdouts. Renderer
parity and all structural checks passed, but the DAG lost to the fitted
meshoptimizer/QEM controls by 6.60, 5.04, and 1.70 dB PSNR; LDR-FLIP worsened
at each budget. This closes the tested shared-DAG image-fit configuration,
including the native-scale diagnostic. It does not reject all differentiable
mesh fitting or establish a contribution. See the [protocol](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_DAG_FULLRES_PROTOCOL_20261127.md),
[report](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_DAG_FULLRES_20261127.md),
and [per-view result](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_DAG_FULLRES_RESULT_20261127.json).

The frozen Filament TAA/camera-path screen now covers eight repository assets,
32 frames each, with four models showing moving cut changes and source-matched
native, TAA, and 4x-MSAA references. TAA improved PSNR/SSIM over native but
worsened LDR-FLIP; 4x MSAA had higher PSNR and lower FLIP than TAA across all
frames, while switch-local PSNR was uncertain over four assets. CGVQM-5 is
reported per AA mode but its cross-mode ordering is descriptive because the
references differ. Captures ran on Vulkan llvmpipe CPU software, so there is no
hardware-cost or equal-time result. These reused development models support no
method claim or temporal-history implementation. See the [protocol](tools/mmtrain/FILAMENT_MULTI_ASSET_AA_SCREEN_PROTOCOL_20261127.md),
[per-model report](tools/mmtrain/FILAMENT_MULTI_ASSET_AA_SCREEN_20261127.md),
[static receipt](tools/mmtrain/FILAMENT_MULTI_ASSET_AA_SCREEN_20261127.json),
[FFV1 validation](tools/mmtrain/FILAMENT_MULTI_ASSET_AA_VIDEO_VALIDATION_20261127.json),
and [CGVQM receipt](tools/mmtrain/FILAMENT_MULTI_ASSET_AA_CGVQM_20261127.json).

## SIGGRAPH 2027 submission constraints

The official schedule now lists the submission form and author list for 21
January 2027 at 22:00 UTC, the paper and supplemental-material deadline for 28
January at 22:00 UTC, and the checksum-based file upload, conflicts, expertise,
and author review-commitment deadline for 29 January at 22:00 UTC. Peer-reviewed
papers published after 14 December 2026 generally will not trigger a missing-
comparison rejection, but work that influenced the submission must still be
cited. Recheck the official call for changes
before preparing a submission. [Technical Papers call](https://s2027.siggraph.org/program/technical-papers/)

SIGGRAPH uses one Technical Papers submission track, with Journal or Conference
acceptance decisions. A Conference Paper must contain an important new idea,
fit within nine pages excluding references, and is considered after rebuttal
when the main weakness is validation or comparisons. It is not a lower-novelty
fallback. [Review process and paper types](https://s2027.siggraph.org/program/technical-papers/)

The double-blind review period starts 14 January 2027 and continues until
conditional acceptance or rejection. The current public ManyMesh repository
identifies its owner, so it must not be linked as the submission's code/data
repository. Submit anonymized code and data as supplementary material (up to
500 MB) when possible. Only if an external link is necessary, prepare a
separately anonymous, timestamped repository before the deadline and keep it
unchanged after submission. Do not publicly list or promote the submission
during the review period. A direct identity-revealing link in the paper or
supplement can cause desk rejection. [Official anonymity policy](https://s2027.siggraph.org/anonymity-policy/)
and [reviewer instructions](https://s2027.siggraph.org/technical-papers-reviewer-instructions-ethics/).

Treat 13 January as the internal submission-readiness decision: proceed only
if there is a defensible contribution and completed supporting evidence; if
not, do not submit a plan or benchmark-only report as a method paper. Any later
public-repository or publicity step during review must follow the anonymity
policy.

## Candidate and decision

The remaining testable FSR question is narrower: **does optimizing a ManyMesh
cluster DAG for Filament's final half-resolution MSAA plus FSR1 EASU/RCAS
output add value beyond optimizing a single simplified mesh under the same
image objective?** The 21-model development screen showed that the operator
changes the ranking of existing exact-face geometry. However, the CPU FSR
transcription passed forward parity and its base-gradient 32-direction
derivative gate failed (rho 0.059, sign agreement 46.9%). A post-hoc midpoint
gradient reanalysis of the same directions raised rho to 0.738 and sign
agreement to 65.6%. A fresh preregistered 32-direction confirmation passed
(rho 0.788, bootstrap lower bound 0.548, sign agreement 78.1%). It also passed
on a legal 5,290-face MMLG cut with all 1,109 cluster-boundary vertices fixed
(rho 0.995, bootstrap lower bound 0.975, 32/32 signs). This validates only
directional derivative prediction, not quality. A later frozen multi-cut
secant-optimizer screen reported passing all three DAG, three control, and
pooled derivative gates, but stopped before held-out scoring: the shared DAG found a
legal 1/4 training step, while the 2,286-face meshoptimizer control had no
training-loss-decreasing legal step and the 5,290-face control failed the normal
floor at all four line-search scales. This closes that one-step configuration;
it neither establishes a quality win nor rejects all hierarchy-aware methods.
See the [multi-cut optimizer result](tools/mmtrain/FILAMENT_FSR1_MULTICUT_SECANT_OPTIMIZER_20261128_RESULT.md),
[protocol](tools/mmtrain/FILAMENT_FSR1_MULTICUT_SECANT_OPTIMIZER_20261128_PROTOCOL.md),
and [derivative receipt](tools/mmtrain/filament_fsr1_multicut_secant_optimizer_20261128_DERIVATIVES.json).
Earlier evidence is in the
[diagnostic report](tools/mmtrain/FILAMENT_FSR1_SECANT_ADJOINT_DIAGNOSTIC_20261128.md),
[confirmation result](tools/mmtrain/FILAMENT_FSR1_SECANT_ADJOINT_CONFIRMATION_20261128_RESULT.md),
and [confirmation protocol](tools/mmtrain/FILAMENT_FSR1_SECANT_ADJOINT_CONFIRMATION_20261128_PROTOCOL.md).
See the [boundary-locked DAG-cut result](tools/mmtrain/FILAMENT_FSR1_DAG_INTERIOR_ADJOINT_20261128_RESULT.md)
and [frozen protocol](tools/mmtrain/FILAMENT_FSR1_DAG_INTERIOR_ADJOINT_PROTOCOL_20261128.md).

The original estimator-transfer screen on reused `crystalline_iceplant` data
reported rho 0.805 and 31/32 sign agreement. A later serialization audit found
that the signed probes dropped the base mesh's per-face normals, UVs, and
material reference, invalidating that result. A corrected five-arm gate with
fresh captures passed four arms but failed QEM, stopping before optimizer
updates. See the
[cross-asset result](tools/mmtrain/FILAMENT_FSR1_CROSS_ASSET_ADJOINT_20261128_RESULT.md),
[corrected gate](tools/mmtrain/FILAMENT_FSR1_ATTRIBUTE_PRESERVING_DIRECTION_GATE_RESULT_20261129.md),
[protocol](tools/mmtrain/FILAMENT_FSR1_CROSS_ASSET_ADJOINT_20261128_PROTOCOL.md),
the [attribute audit](tools/mmtrain/FILAMENT_FSR1_OBJ_ATTRIBUTE_PRESERVATION_AUDIT_20261128.md),
and [capture receipt](tools/mmtrain/filament_fsr1_cross_asset_adjoint_20261128.json).

The five-arm geometry preflight was repeated with position-only edits applied
to the full OBJ templates; UV/material records were retained and face normals
recomputed. Fresh base parity passed for all five arms. The corrected
directional gate then passed four arms but failed the Poly Haven QEM control:
rho 0.295, bootstrap lower bound -0.109, sign agreement 50%. The preregistered
all-arm rule stops before any optimizer update. This is not a quality result;
no candidate PSNR, SSIM, FLIP, silhouette, or held-out metrics were evaluated.
The earlier Poly Haven training-loss table used the defective writer and is
invalid for geometry conclusions. See the [corrected result](tools/mmtrain/FILAMENT_FSR1_ATTRIBUTE_PRESERVING_DIRECTION_GATE_RESULT_20261129.md),
[protocol](tools/mmtrain/FILAMENT_FSR1_ATTRIBUTE_PRESERVING_DIRECTION_GATE_PROTOCOL_20261129.md),
[NumPy audit](tools/mmtrain/filament_fsr1_attribute_preserving_direction_gate_AUDIT_20261129.json),
[fresh base parity receipt](tools/mmtrain/filament_fsr1_attribute_preserving_base_capture_20261129.json),
and [geometry receipt](tools/mmtrain/filament_fsr1_attribute_preserving_preflight_20261128_V2.json).

A post-run serialized-geometry audit found 45 of 384 signed perturbation meshes
below the frozen 0.20 oriented-normal floor after OBJ serialization. This
invalidates the multi-cut study's claim that all 32 directions per group were
geometry-eligible. The derivative correlations remain exploratory, and the
multi-cut optimizer and step-size traces above are not geometry-qualified
comparative evidence. This correction does not affect the separate single-cut
boundary-locked derivative study, whose feasibility check uses serialized
coordinates. See the [audit result](tools/mmtrain/FSR1_SERIALIZED_GEOMETRY_AUDIT_20261128_RESULT.md)
and [protocol](tools/mmtrain/FSR1_SERIALIZED_GEOMETRY_AUDIT_20261128_PROTOCOL.md).

A frozen training-only feasibility diagnostic then replaced the fixed four-
multiplier scan with a geometry-only search for each proposal's largest normal-
safe scalar, plus its half and quarter. MMLG, the 5,290-face meshoptimizer arm,
and QEM found a training-loss-decreasing scale. The 2,286-face meshoptimizer
arm regressed at every geometry-safe scale. Thus the original scale schedule
was too coarse for two controls, but the all-controls gate still fails. No
held-out images were read or scored, and this result does not justify a quality
claim. See the [frozen diagnostic protocol](tools/mmtrain/FILAMENT_FSR1_FEASIBLE_STEP_DIAGNOSTIC_20261128_PROTOCOL.md),
[result](tools/mmtrain/FILAMENT_FSR1_FEASIBLE_STEP_DIAGNOSTIC_20261128_RESULT.md),
and [raw receipt](out/fsr1-feasible-step-diagnostic-20261128/result.json).

A matched-budget random feasible-direction screen then used 16
serialized-valid direction pairs per arm and selected one shared MMLG update
from the eight training views. All six arms had strict FSR1 training-loss
descent. On four held-out views of the same asset, MMLG improved against its
exact-face control at 5,290 and 7,934 faces, but the 2,286-face cut regressed
by 0.002571 SSIM and 0.000221 LDR-FLIP. The frozen all-budget rule failed, so
close this direct-search configuration. The first held-out scoring attempt
opened one pair before the Windows environment's missing FLIP module stopped
it; the pair was recomputed after installing the cached official wheel into an
isolated WSL venv. This is one reused asset under Vulkan llvmpipe, not
generalization, a novelty result, or hardware/mobile evidence. See the
[v3 protocol](tools/mmtrain/FILAMENT_FSR1_RANDOM_FEASIBLE_SEARCH_20261128_PROTOCOL_V3.md),
[held-out continuation protocol](tools/mmtrain/FILAMENT_FSR1_RANDOM_FEASIBLE_SEARCH_20261128_HELDOUT_CONTINUATION_PROTOCOL.md),
and [result](tools/mmtrain/FILAMENT_FSR1_RANDOM_FEASIBLE_SEARCH_20261128_RESULT.md).
A separate training-only join found seven of 32 shared direction/sign
candidates descend on all three cuts, and the frozen equal-mean choice already
minimizes the worst per-cut relative training loss. This does not alter the
failed held-out gate; see the [reanalysis](tools/mmtrain/FILAMENT_FSR1_SHARED_DIRECTION_FEASIBILITY_20261128_RESULT.md).

DiffSimp (Oh, arXiv:2611.31018v1, 23 Nov 2026) is now the closest direct prior
art: it differentiates through QEM simplification, optimizes deployed simplified
geometry, and reports held-out-view PSNR/SSIM/LPIPS, including explicit-mesh
optimization. Its full arXiv v1 text was reviewed. Therefore, differentiable
simplification, image-space fitting, and post-simplification image quality are
not claimed as novel. The only testable distinction left here is the value of
ManyMesh's shared hierarchy, locked group boundaries, and legal cuts under the
actual FSR1 final operator. The study must include DiffSimp-style forward-only
and single-cut post-simplification fine-tuning controls under the same loss.
The distinction may still be too incremental for SIGGRAPH; the test can reject
it, not establish novelty by itself. See the updated [prior-art screen](docs/manymesh/siggraph-prior-art-screen-20261123.md).

The already-tested nvdiffmodeling and fixed-topology controls are closed under
their recorded protocols. They are not the next candidate. Any new FSR-aware
study must use a newly frozen objective and include a deployment-matched,
single-cut fine-tuning control before claiming an advantage from hierarchy
constraints. Development assets may select the method; the reserved confirmation
pool stays untouched until the method, parameters, renderer parity, topology,
boundaries, and costs are frozen and the development gate passes.

A separate Mitsuba CPU projective-RGB screen passed its two-asset gate against
meshoptimizer locally and in CI. An exact-face QEM follow-up was mixed: the fit
lost on the candle holder and won on the shoe. The current configuration is
not advanced to the unscored 30-model pool. These reused development assets do
not establish generalization. This renderer and optimizer are distinct from
the CUDA-specific nvdiffmodeling comparator. That optional comparator remains
unrun; it is not a prerequisite for local CPU/D3D12 research. See
the [local rerun report](tools/mmtrain/PROJECTIVE_RGB_CPU_LOCAL_RERUN_20261126.md),
[QEM control report](tools/mmtrain/PROJECTIVE_RGB_CPU_QEM_CONTROL_DEV_20261126.md),
and [protocol history](tools/mmtrain/PROJECTIVE_RGB_CPU_PROTOCOL_20261125.md).

A QEM-initialized variant improved raw QEM on both reused assets in a narrow
screen, but the required same-host comparison against meshoptimizer-initialized
fitting failed on the shoe by 5.421 dB PSNR, 0.001038 SSIM, and 0.001950 mean
LDR-FLIP. This variant is closed under the tested configuration and does not
advance to the unscored 30-model pool. See the [frozen protocol](tools/mmtrain/PROJECTIVE_RGB_QEM_INITIALIZED_FIT_DEV_PROTOCOL_20261127.md)
and [four-arm result](tools/mmtrain/PROJECTIVE_RGB_QEM_INITIALIZED_FIT_DEV_20261127.md).

A separate CPU preflight reconstructed a 5,290-face ManyMesh cut from its MMLG
node labels and locked all 1,109 shared cluster-boundary vertices during
projective RGB fitting. It improved raw ManyMesh, but fitted meshoptimizer was
better by 1.617 dB PSNR and 0.000326 mean LDR-FLIP on 24 views of the same
reused train asset. The frozen gate failed. This is one selected cut, not a
joint multi-level DAG fit; it has no QEM arm and does not evaluate final MSAA or
upscaling. It does not advance to the confirmation pool. See the
[protocol](tools/mmtrain/CLUSTER_DAG_PROJECTIVE_FIT_PREFLIGHT_PROTOCOL_20261127.md),
[report](tools/mmtrain/CLUSTER_DAG_PROJECTIVE_FIT_PREFLIGHT_20261127.md), and
[raw receipt](tools/mmtrain/CLUSTER_DAG_PROJECTIVE_FIT_PREFLIGHT_20261127.json).

A follow-up jointly fit one shared position field across the 21.6%, 50% and
74.99% cuts of the same MMLG v7 DAG. It improved the raw candidate at the first
two budgets, but lost to fitted meshoptimizer on both; at 7,934 faces the
meshoptimizer control failed topology eligibility and the fitted QEM fallback
was better by 7.513 dB PSNR and 0.001694 mean LDR-FLIP. All three candidates
passed topology and source-boundary checks, and the shared lock mask was
preserved. The frozen gate failed. This is a one-asset CPU feasibility screen,
not a final-AA/upscaler result or evidence against every hierarchy objective.
See the [protocol](tools/mmtrain/CLUSTER_DAG_MULTICUT_PROJECTIVE_FIT_PROTOCOL_20261127.md),
[report](tools/mmtrain/CLUSTER_DAG_MULTICUT_PROJECTIVE_FIT_20261127.md), and
[raw receipt](tools/mmtrain/CLUSTER_DAG_MULTICUT_PROJECTIVE_FIT_20261127.json).

A post-hoc hardware recheck rendered those same fitted meshes on the local Iris
Xe D3D12 backend at 4x MSAA. The joint fit still lost to its fitted control at
all three budgets: pooled PSNR by 6.86, 5.72, and 2.71 dB, and mean FLIP by
0.002449, 0.002105, and 0.001019. This single-asset renderer sensitivity
check does not show that AA-aware optimization is ineffective; those meshes
were not optimized through the hardware MSAA operator. It does close any claim
that the existing CPU fit already beats its control after hardware MSAA. See
the [frozen protocol](tools/mmtrain/CLUSTER_DAG_MULTICUT_FINAL_MSAA_RECHECK_PROTOCOL_20261127.md),
[result](tools/mmtrain/CLUSTER_DAG_MULTICUT_FINAL_MSAA_RECHECK_20261127.md), and
[per-view metrics](tools/mmtrain/cluster_dag_multicut_final_msaa_quality_20261127.json).

A frozen Deliot-style stochastic-gradient placement control was then run
through the local hardware 4x-MSAA operator on Thingi10K 84736. The two exact-
5,290-face arms completed 2,400 low-resolution capture renders in total, but
every optimizer update was rejected and the output geometry remained unchanged.
ManyMesh lost to exact-face meshoptimizer by 6.686 dB pooled PSNR and 0.001732
mean LDR-FLIP on 24 previously examined views. Structural checks pass only
because neither arm moved; the optimization and quality gates fail. This
closes this exact local optimizer configuration and does not advance to the
confirmation pool. An exact replay confirms all 40 candidate trials
had negative minimum signed normal ratios and failed before loss evaluation.
See the [frozen protocol](tools/mmtrain/DELIOT_MSAA_PER_PIXEL_FIT_DEV_PROTOCOL_20261127.md),
[report](tools/mmtrain/DELIOT_MSAA_PER_PIXEL_FIT_DEV_20261127.md), and
[fit receipts](tools/mmtrain/deliot_msaa_per_pixel_fit_dev_raw_20261127.json),
[rejection diagnostic](tools/mmtrain/DELIOT_FIT_REJECTION_DIAGNOSTIC_20261127.md),
and [updated prior-art screen](docs/manymesh/siggraph-prior-art-screen-20261123.md).

A follow-up projected each Adam proposal onto linearized signed face-normal
constraints with Hildreth cyclic projections, followed by the same exact
normal and loss checks. All eight projections converged, but only one of four
ManyMesh updates was accepted and no meshoptimizer update was accepted. The
single ManyMesh step improved training MSE but worsened mean FLIP by 0.000980;
the fitted candidate remained 6.343 dB below meshoptimizer and 0.002712 worse
in mean FLIP on the same reused views. This is a failed feasibility control,
not a novel method; active mesh-quality projection and feasible line search
are established prior art. See the [frozen protocol](tools/mmtrain/DELIOT_ACTIVE_NORMAL_PROJECTION_DEV_PROTOCOL_20261127.md),
[report](tools/mmtrain/DELIOT_ACTIVE_NORMAL_PROJECTION_DEV_20261127.md),
[receipts](tools/mmtrain/deliot_active_normal_projection_raw_20261127.json),
and [prior-art screen](docs/manymesh/siggraph-prior-art-screen-20261123.md).

A third D3D12 feasibility control bounded each stochastic Adam direction by
the first exact quadratic crossing of the signed face-normal floor and the
cumulative displacement ball. It accepted 3/4 ManyMesh updates but only 2/4
meshoptimizer updates, so the frozen 3/4-per-arm gate failed. Both arms passed
the checked geometric constraints, but the small training-MSE reductions are
not image-quality evidence; no diagnostic views were scored. Close this step-
limiting configuration rather than tune it further. Fraction-to-boundary is an
established constrained-optimization pattern, not a novelty claim. See the
[protocol](tools/mmtrain/DELIOT_EXACT_FRACTION_TO_BOUNDARY_DEV_PROTOCOL_20261127.md),
[result](tools/mmtrain/DELIOT_EXACT_FRACTION_TO_BOUNDARY_DEV_20261127.md), and
[raw receipt](tools/mmtrain/deliot_fraction_to_boundary_raw_20261127.json).

The unoptimized 50%-retention ManyMesh cut has now been screened on 21 unique
Poly Haven meshes across six classes, at exact face counts against
border-preserving QEM and meshoptimizer LockBorder. It loses on LDR-FLIP, PSNR,
SSIM, and silhouette XOR in both native and 4x MSAA modes; paired 95% intervals
over 16 source-collection groups exclude zero. This is a strong negative result
for the current cut and a necessary control for any optimization. It does not
test the differentiable hypothesis. The scored cohort is no longer available
as an untouched test set for a method developed in response to this result.
See the [full protocol and per-model results](tools/mmtrain/POLYHAVEN_QUALITY_SCREEN_20261124.md).

This combination has substantial prior art. Hasselgren et al. already optimize
mesh shape and appearance from image-space references for simplification and
LOD. For their shape-and-appearance prefiltering application, they use MSAA
during optimization to improve silhouette visibility gradients while fitting
a supersampled reference; the paper does not state that every simplification
experiment uses MSAA. Their final 1-spp images are un-antialiased unless stated
otherwise. Therefore neither differentiable image-space simplification,
scale-specific fitting, nor MSAA-assisted silhouette optimization is a
contribution here. A viable distinction would need to show
that optimizing for a specified *final reconstruction operator* (for example,
temporal accumulation or an upscaler) gives a repeatable gain over the same
operator used as a baseline, while preserving legal DAG cuts and boundaries.
This remains untested and may not be novel.
([EGSR 2021 full paper](https://users.aalto.fi/~laines9/publications/hasselgren2021egsr_paper.pdf),
[NVIDIA project page](https://research.nvidia.com/labs/rtr/publication/hasselgren2021diffmodeling/)).
Additionally, Deliot et al. show how to optimize assets for the final output of
an existing rasterizer using per-pixel stochastic gradients and ID/UV buffers,
without a vendor-specific differentiable-rendering stack. The paper is a
direct in-engine geometry-optimization precedent, though it does not present
simplification, cluster-DAG constraints, MSAA, or temporal upscaling as its
contribution. A DAG method must beat this style of fixed-topology control under
the same renderer and budget, or document why the control cannot be applied.
The [full paper](https://arxiv.org/abs/2404.09758) and its method/results have
been inspected; see the [prior-art screen](docs/manymesh/siggraph-prior-art-screen-20261123.md).
An even closer recent lead is Oh's [DiffSimp (arXiv:2611.31018, posted
2026-11-23)](https://arxiv.org/abs/2611.31018). Its QEM parallel-collapse
layer propagates gradients through a fixed collapse history and has been
integrated into explicit-mesh optimization as well as reconstruction and
inverse-rendering pipelines. It evaluates 79 reconstruction shapes, eight
NeRF-synthetic scenes, and 15 DTU scans; the experiments use CUDA on an RTX
5090. This directly closes differentiable optimization through collapses as a
standalone contribution and overlaps the proposed alternate-fit-and-collapse
variant. **Full arXiv v1 text has now been inspected** (method, experiments,
appendices, and limitations). It does not present a coupled multilevel
cluster-DAG optimization or report locked shared-boundary and legal-cut
guarantees, nor does it optimize quality after a separate final MSAA/upscaler.
Those are possible comparison dimensions, not established novelty. See the
[prior-art audit](docs/manymesh/siggraph-prior-art-screen-20261123.md).
de La Gorce et al. had already derived image-loss gradients that account for
changing visibility at triangle-mesh occlusion boundaries, using antialiased
residuals and occlusion forces for articulated mesh tracking. The CPU C-based
[DEODR renderer](https://github.com/martinResearch/DEODR) exposes this family
of vertex-image gradients through PyTorch. This closes silhouette-gradient or
CPU differentiable mesh fitting as novelty claims; it is only a possible
exploratory backend, not the frozen Filament/PBR/MSAA comparison. Its documented
limits include no GPU, multiple lights, Phong shading, or shadows. See the
[PAMI 2011 paper](https://www.cs.toronto.edu/~fleet/research/Papers/handTrackerPAMI.pdf)
and the [prior-art screen](docs/manymesh/siggraph-prior-art-screen-20261123.md).
Dou et al.'s [Differentiable Micro-Mesh Construction (CVPR 2024)](https://openaccess.thecvf.com/content/CVPR2024/papers/Dou_Differentiable_Micro-Mesh_Construction_CVPR_2024_paper.pdf)
is another direct precedent: it optimizes displacement-based micro-mesh geometry
against multi-view image loss and uses image-space improvement to select
per-triangle adaptive subdivision levels. Its representation is not a standard
cluster-DAG triangle mesh, its evaluation holds out views rather than assets,
and it does not report fitting through final MSAA or temporal upscaling. This
leaves only a narrow comparison question; it does not establish novelty.
DMesh++ further narrows broad claims about image-driven mesh optimization: it
reconstructs changing-topology meshes from multi-view image loss and uses
pixel-area antialiasing in a custom CUDA renderer for geometry visibility
gradients. It does not simplify a given authored mesh into a cluster-DAG LOD or
evaluate an output through a separate final MSAA/upscaler pipeline, but any
ManyMesh method must be distinguished from this reconstruction formulation
([ICCV 2025 paper](https://openaccess.thecvf.com/content/ICCV2025/html/Son_DMesh_An_Efficient_Differentiable_Mesh_for_Complex_Shapes_ICCV_2025_paper.html),
[supplement](https://openaccess.thecvf.com/content/ICCV2025/supplemental/Son_DMesh_An_Efficient_ICCV_2025_supplemental.pdf)).
Choi et al.'s [LTM (CVPR 2024)](https://openaccess.thecvf.com/content/CVPR2024/papers/Choi_LTM_Lightweight_Textured_Mesh_Extraction_and_Refinement_of_Large_Unbounded_CVPR_2024_paper.pdf)
is a closer simplification-to-rendering precedent than reconstruction-only
methods. After vertex-clustering and geometry-aware QSlim decimation, LTM uses
nvdiffrast to optimize per-vertex deformation and a neural appearance field
through image loss, with Laplacian, normal-consistency, and high-resolution
normal regularizers. It also subdivides high-displacement faces and re-decimates
during training. LTM targets meshes extracted from captured unbounded scenes,
not a supplied authored mesh hierarchy, and does not optimize through a
specified final MSAA or upscaler. Its 1080p browser result is 212 FPS / 115 MB
on a 2020 MacBook Pro M1, not a phone result. This closes broad claims to
render-guided simplification, vertex optimization, and refinement after
simplification. Any ManyMesh distinction must be narrower than those operations
and be tested against an LTM-style fixed-LOD control; a cluster DAG and
post-reconstruction operator are comparison questions, not novelty by
themselves. See the [full prior-art audit](docs/manymesh/siggraph-prior-art-screen-20261123.md).
V3DG already fits each level of a clustered hierarchy differentiably, although
it uses 3D Gaussian primitives ([SIGGRAPH 2025 paper](https://arxiv.org/html/2505.06523)).
HLOD ASAP's abstract and publisher preview describe a binary progressive-mesh
hierarchy with an internal PM and neighbor-indexed boundary PMs per node,
built by edge collapses and recursive node merges. It compares against
Quick-VDR's locked boundaries and claims better triangle distribution and
reduced popping ([publisher article page](https://onlinelibrary.wiley.com/doi/10.1111/cgf.70380),
[publisher preview](https://www.researchgate.net/publication/403799777_Construction_of_clustered_HLOD_with_As-Simplified-As-Possible_boundaries),
[Eurographics record](https://doi.org/10.1111/cgf.70380)). The preview does not
expose full methods, tables, or quantitative results. This is direct prior art
for simplified, crack-free cluster boundaries, so boundary consistency and a
binary-tree-to-DAG change alone are not a distinction. Quick-VDR
already provides clustered progressive meshes and dependency-constrained,
crack-free refinement ([full paper](https://diglib.eg.org/server/api/core/bitstreams/c7622379-a7d8-4af9-ae6e-977df7a26ea3/content)).
Li's SIGGRAPH Asia 2022 poster already describes parent-child vertex
interpolation for crack- and popping-free adaptive multiresolution rendering
([official poster abstract](https://www.siggraph.org/wp-content/uploads/2023/01/SA-22-SIGGRAPH-Asia-2022-Posters.html)).
His i3D 2023 poster paper gives a detailed public account: Euclidean grid
partitioning, octree-like neighbor merges, parent-child displacement bounds,
viewpoint-dependent LOD selection, and continuous parent-child vertex blending
([full poster paper](https://i3dsymposium.org/2023/posters/rui_li_paper.pdf),
Sections 2–4). Its table reports a 60.0-million-triangle temple source and
82.4 million triangles across the resulting hierarchy, constructed in 35 s;
the paper separately reports 170 fps on an integrated-GPU desktop. These are
hierarchy-storage and desktop viewer results, not equal-face simplification
results.
Li's CVMP 2023 paper describes view-dependent adaptive HLOD construction by
grid partition, neighboring-node merges and simplification, child-parent vertex
relations, and coarse-to-fine traversal with interpolated crack-/popping-free
transitions ([official proceedings abstract](https://www.siggraph.org/wp-content/uploads/2023/12/CVMP-23-Proceedings-of-the-20th-ACM-SIGGRAPH-European-Conference-on-Visual-Media-Production.html),
[author-associated implementation repository](https://github.com/BigRayLee/3DViewer)).
The ACM full paper returned HTTP 403 during this review, so these method details
are from the official abstract and conference brochure; the related i3D poster
is not substituted for the CVMP paper. Repository-to-paper implementation
correspondence has not been audited. Together with
Quick-VDR and HLOD ASAP, this closes hierarchy construction, parent-child
mapping, view-dependent selection, crack-free boundaries, and transition
stability as standalone contributions. Hierarchy fitting, per-level
differentiable fitting, and scale-aware appearance likewise are not contributions
on their own. Novelty is not established.

The remaining experiment question is whether fitting a hierarchy to a specified
final reconstruction operator gives a measurable advantage over applying the
same operator to unoptimized geometry, beyond the MSAA-assisted optimization
already used by Hasselgren. DMesh++ also optimizes changing mesh topology from
multi-view image losses and uses a CUDA pixel-coverage antialiasing renderer to
provide geometry visibility gradients. It reconstructs meshes from observations,
not a given authored asset's cluster-DAG simplification, and does not test a
final hardware MSAA/upscaler output. A useful ManyMesh method would still need to
retain legal cuts and boundaries and beat that broader family of image-driven
mesh optimization methods in the narrower existing-asset LOD task. This is an
untested comparison, not a located research gap or novelty claim. It is much
narrower than “LOD for upscalers”: classic silhouette-aware simplification,
silhouette clipping, budgeted/predictive LOD selection, perceptual silhouette
and transition models, and neural prediction of image error for shading-rate
control have direct precedents. The [prior-art screen](docs/manymesh/siggraph-prior-art-screen-20261123.md)
records the initial sources, what was checked, and what still requires full-paper
review; it is not an exhaustive literature search.

| Priority | Direction | Current disposition |
|---|---|---|
| 1 | **A+B: reconstruction-conditioned hierarchy optimization** | All tested local fitting configurations failed. The 640×640 shared-DAG fit lost 1.70–6.60 dB PSNR and worsened FLIP at all three budgets. The per-cut upper bound improved its raw cuts but still lost 1.76–7.00 dB to fitted controls and diverged on shared MMLG vertices. A separate four-asset FSR1 local-swap oracle improved PSNR by only +0.00304 dB mean against geometry-ranked swaps, below its frozen +0.25 dB gate; close that configuration too. The operator-floor decomposition now shows the objective these configurations descended was at least 97.9% operator error (median 99.99%) with a small, negatively-signed LOD component, so the failures are consistent with a mis-specified objective; they still do not establish a method or revive any configuration. **Re-target this line to the base cut deficit before any further fitting.** Do not advance these results to asset-held-out scoring. The nvdiffmodeling control remains unrun, but CUDA is not needed to substantiate these CPU/D3D12 failures. This work is not a reproduction of Hasselgren et al.'s MSAA-assisted protocol. See the [full-resolution report](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_DAG_FULLRES_20261127.md), [independent-cut diagnostic](tools/mmtrain/CPU_MSAA_SURROGATE_DAG_INDEPENDENT_CUT_20261127.md), [FSR1 oracle result](tools/mmtrain/FILAMENT_FSR1_DAG_SWAP_ORACLE_RESULT_20261129.md), and [operator-floor result](tools/mmtrain/OPERATOR_FLOOR_DECOMPOSITION_RESULT_20261201.md). |
| 2 | **C: equal-cost geometry versus reconstruction** | The fixed cluster2+4x-MSAA recheck remains ineligible: it ran at 0.2485x source-4x-MSAA median GPU-pass time and produced zero pairs within the frozen 5% time tolerance. The 10% whole-instance mix passed a source-only development rule, but a post-hoc comparison found zero time matches to QEM or meshoptimizer across all nine views; it took median 2.75x and 2.72x their GPU-pass times. Equal-time quality against those stronger geometry controls is unavailable, so close this mix for the current setup and do not score confirmation data. The source-MSAA comparison also had only two time matches, neither passing the FLIP improvement threshold. These are conventional controls on reused assets and offscreen Iris Xe/D3D12 timings, not method or novelty evidence. See the [instance-mix result](tools/mmtrain/EQUAL_GPU_TIME_INSTANCE_MIX_VS_AA_RESULT_20261128.md), [geometry-control audit](tools/mmtrain/equal_gpu_time_mix_vs_simplifiers_diagnostic_20261128.json), [direct-MSAA diagnostic](tools/mmtrain/equal_gpu_time_instance_mix_msaa_diagnostic_20261128.json), and [cluster2 result](tools/mmtrain/EQUAL_GPU_TIME_CLUSTER2_VS_AA_RESULT_20261128.md). |
| 3 | **D: rate-aware DAG construction** | Parked. Meshlet compression is crowded; reopen only with full-stream byte and decode comparisons against meshoptimizer, Draco, Kuth et al., and AMD DGF. |

The FSR-specific operator interaction has since passed a preregistered
replication on the local Iris Xe through WSLg D3D12: +3.989 dB PSNR interaction
against QEM and +6.849 dB against meshoptimizer, each with a 16-source-group
95% interval above zero. Under FSR, matched-face PSNR remains near-tied and
other metrics are mixed. This confirms transfer of the interaction to one
desktop hardware path; it does not change the failed status of all tested
optimization configurations and is not a method or novelty result. The
operator-floor decomposition then showed the interaction is the negation of the
native delta, with the upscaler's own error at 22-406x the LOD term and at least
97.9% of the standard MSE, so it is not a signal any optimizer can exploit. See
the [replication report](tools/mmtrain/FILAMENT_FSR1_IRIS_XE_REPLICATION_RESULT_20261129.md),
[independent audit](tools/mmtrain/filament_fsr1_iris_xe_20261129_AUDIT.json), and
[operator-floor result](tools/mmtrain/OPERATOR_FLOOR_DECOMPOSITION_RESULT_20261201.md).

The expanded FSR1 oracle also tested 16 coordinated composites at each of 32
views on the same four reused assets. All composites passed exact-face and
geometry checks, but the composite-only oracle gained only +0.003066 dB over
the single-swap oracle (95% asset-bootstrap interval [-0.002763, +0.011443]);
the union oracle gained +0.004551 dB. Close both sampled cut-ranking
configurations. This is an upper-bound screen on Vulkan llvmpipe, not hardware
or mobile evidence; see the [protocol and result](tools/mmtrain/FILAMENT_FSR1_DAG_COMPOSITE_ORACLE_RESULT_20261129.md)
and [independent receipt audit](tools/mmtrain/filament_fsr1_dag_composite_oracle_AUDIT_20261129.json).

Scope decision (reconciled 2026-12-14): **the quality-constrained
cost-aware cut is the sole retained research line.** A+B is a historical
reconstruction-conditioned fitting family; its tested configurations are
closed. C is closed as a candidate under the measured budget and D remains
parked. No method is currently active or validated. Any next experiment must
introduce one distinct, falsifiable hierarchy/objective mechanism and use the
same strong meshoptimizer controls before opening a new scoring protocol.

The preregistered `tier=maximum` hierarchy-selection control has now also been
closed: 1/4 matched armchair budgets met the image-quality floor, 0/4 met the
5% GPU-pass cost floor, and 0/4 met both. Its only quality pass was 6.39%
slower than meshoptimizer. See the [tier hardware screen](tools/mmgeo/TIER_MAXIMUM_HARDWARE_SCREEN_20261204.md).

A cluster-affine quantized sidecar was then re-screened with a little-endian
bit-packed position stream. The 10/12/14-bit rows reduced the complete
attribute payload by 22.85/21.55/20.24%, and the decoded three-view Iris Xe
draw p50 changed by -1.47/-0.93/-0.72% relative to the exact selected cut.
This is a useful asset-load representation baseline, but it is one development
asset, a draw-only desktop result, and has no preregistered image-quality
tolerance. The underlying geometry still trails same-face meshoptimizer, so it
does not reopen rate-aware DAG construction or supply a SIGGRAPH method; see
the [quantized sidecar screen](tools/mmgeo/CLUSTER_QUANTIZED_SIDECAR_SCREEN_20261204.md).
The cross-asset follow-up limits the byte claim: bronze ray reaches only
10.29--13.27% and cabinet 14.74--17.56% because fixed metadata dominates on
those meshes. Their decoded cuts remain close to the selected references in
the same three-view calibration, so this is useful engineering evidence but
not a general compression or SIGGRAPH result. See the [cross-asset screen]
(tools/mmgeo/CLUSTER_QUANTIZED_SIDECAR_CROSS_ASSET_20261204.md).

Packing normals and UVs in the same research sidecar removes the fixed-metadata
limit: 10--14-bit rows reduce the complete selected-cut payload by 33.28--45.98%
on bronze ray, armchair, and cabinet. The 12-bit rows remain close to the exact
selected images in the three-view calibration, but Python decode costs roughly
3--24 ms and the GPU harness expands back to float32. Keep this as an
asset-load baseline pending a production-loader/transfer test; it is not a
format change, phone result, or SIGGRAPH algorithm. The cabinet rows use a
zero-normal source and are geometry/coverage diagnostics, not lit-render
evidence. See the [attribute-packed screen](tools/mmgeo/CLUSTER_ATTRIBUTE_PACKED_SIDECAR_SCREEN_20261204.md).
The same report compares against the existing geometry-only Draco receipts plus
raw attribute bytes: the 12-bit sidecar is within 8.27% on bronze, 3.32%
smaller on armchair, and 3.74% larger on cabinet, while its Python decode is
roughly 27--30x slower. Because the Draco rows do not decode attributes, this
does not establish a codec or performance win; an attribute-complete baseline
is still required.

The attribute-complete Draco baseline is now available and supersedes the
sidecar as the strongest static-codec control: at 12 bits it uses 49.4%/52.9%
of the sidecar bytes on bronze/armchair and decodes in 0.70/0.71 ms versus
3.11/4.61 ms. The decoded hardware images remain close to the exact selected
cut, so the sidecar line is closed as a compression-leading method. This is
still not a SIGGRAPH contribution, and cabinet's zero-normal input remains a
diagnostic only. See the [Draco baseline](tools/mmtrain/ATTRIBUTE_DRACO_BASELINE_20261204.md).

The existing silhouette controls do not justify reopening silhouette-weighted
geometry as the main method. A 64-view contour-priority QEM control showed
+0.167 dB mean PSNR on seven reused development assets, but mixed FLIP and no
reliable gain after AA; fixed-topology contour fitting regressed on two of
three assets. See the [CPU screen](tools/mmtrain/CONTOUR_IMPORTANCE_QEM_20261123.md),
[AA follow-up](tools/mmtrain/CONTOUR_PRIORITY_AA_20261123.md), and
[fixed-topology fit](tools/mmtrain/VISIBLE_CONTOUR_FIT_20261124.md).
The corrected current-source implementation was rechecked on three matched
Poly Haven assets on 2026-11-28. At exact half-face budgets it had a +0.003 dB
mean PSNR delta at scale 0.55 and +0.086 dB at scale 1.0, while mean FLIP was
worse at both scales. The apple regressed across the reported image metrics.
The follow-up fixed-`lambda=1` validation covered the remaining 18 models and
13 source-family groups. All assets passed face/topology/boundary checks, but
mean FLIP worsened by 0.00002790 (95% interval [-0.00000915, +0.00007072]);
the interval crosses zero and misses the pre-set improvement margin. PSNR
improved by 0.079 dB with an interval crossing zero. Close this contour-weight
configuration and do not score the confirmation pool. This remains a CPU
flat-shaded development validation, not independent confirmation. See the
[18-model result](tools/mmtrain/CONTOUR_PRIORITY_QEM_POLYHAVEN_18_VALIDATION_RESULT_20261128.md),
[protocol](tools/mmtrain/CONTOUR_PRIORITY_QEM_POLYHAVEN_18_VALIDATION_PROTOCOL_20261128.md),
and [three-asset preflight](tools/mmtrain/CONTOUR_PRIORITY_QEM_POLYHAVEN_PREFLIGHT_20261128.md).

A hash-verified post-hoc attribution of the 21-model Iris Xe FSR1 captures now
finds that binary contour XOR contains only 0.66% of ManyMesh's squared linear-
luminance error after half-resolution MSAA plus FSR1 (95% source-group interval
0.33%–1.18%); QEM and meshoptimizer are similarly below 0.6%. The XOR pixel
area grows under FSR1 while the error energy inside it falls. This further
rejects contour concentration as the motivation for the historical A+B fitting
line under this operator. It does not prove silhouette errors are perceptually harmless,
nor identify a replacement objective. The next method must be justified by
post-reconstruction error outside this mask and still beat fitted controls; no
candidate is active or validated. See the [frozen diagnostic protocol and result](tools/mmtrain/FILAMENT_FSR1_SILHOUETTE_ATTRIBUTION_IRIS_XE_RESULT_20261129.md)
and [full per-view receipt](tools/mmtrain/filament_fsr1_silhouette_attribution_iris_xe_20261129.json).

A frozen four-region follow-up then found that 99.34% of ManyMesh's FSR1
linear-luminance error is on shared-foreground pixels (95% source-group interval
98.81%–99.66%); shared-background error is 0.005%. QEM and meshoptimizer show
the same pattern. This makes a filter/background halo an implausible main
explanation under this mask, but does not distinguish depth/position from
normal/shading error on the shared surface. The [region protocol and result](tools/mmtrain/FILAMENT_FSR1_ERROR_REGION_ATTRIBUTION_IRIS_XE_RESULT_20261129.md)
and [per-view receipt](tools/mmtrain/filament_fsr1_error_region_attribution_iris_xe_20261129.json)
define the next diagnostic gap. No replacement objective or optimizer is yet
validated.

A hash-verified geometry-buffer diagnostic then separated depth from
shading-normal cause inside that shared foreground. On the same 21 reused assets,
the full-resolution 4x-MSAA squared-luminance residual correlated far more with
the octahedral shading-normal difference than with radial view-depth difference
(ManyMesh rho 0.725 versus 0.234; QEM 0.565 versus 0.091; meshoptimizer 0.613
versus 0.146; 21 of 21 assets for every arm; 95% source-group intervals exclude
zero). Under half-resolution 4x MSAA plus FSR1, both correlations collapsed to
near zero or slightly negative even as absolute depth and normal errors grew
(ManyMesh rho -0.104 and -0.081, normal interval spanning zero). The operator
therefore decouples per-pixel geometric deviation from final luminance error,
which is consistent with the contour and region attributions and offers a
mechanistic reading of the failed per-pixel FSR-aware optimizers: their signal is
poorly matched to the quantity being scored after EASU+RCAS. This is descriptive
correlation on reused assets with an unlit diagnostic buffer, not causal
attribution, a quality metric, or a method, and it does not reopen any closed
configuration. It argues against a per-pixel FSR1-fitting objective built on the
same signal. See the
[protocol and result](tools/mmtrain/FILAMENT_FSR1_GEOMETRY_BUFFER_ATTRIBUTION_IRIS_XE_RESULT_20261129.md)
and [calibration record](tools/mmtrain/filament_fsr1_geometry_buffer_calibration_20261129.json).

A frozen exact decomposition then tested whether the standard full-resolution
reference is a valid target for LOD comparison through the operator. On the same
21 reused assets, the error of FSR1 applied to the full-detail source against the
full-resolution reference (the operator floor) is 22x to 406x the error of any
candidate against that same operator-applied source (the LOD term), with a median
of 113x. The floor and LOD errors are
slightly anti-aligned, so a 50%-face mesh scores a higher standard PSNR than the
full-detail source itself in roughly half of 504 views. Against the
operator-consistent reference the operator retains 68%-91% of the native
cross-method magnitude and restores the native asset-level ordering in 18 of 21
assets; the standard metric matches it in 5 of 21, with 50.8% pairwise agreement.
The previously reported FSR1 interaction correlates 0.9999 with the negation of
the native delta, so it is an arithmetic restatement rather than an operator
benefit. **This closes the reading that the operator destroys LOD signal and
invalidates the standard metric as an optimization target at this sample size.**
It does not produce a method or revive any closed configuration; it re-targets the
open question toward the base cut deficit (4.23 dB behind QEM and 6.76 dB behind
meshoptimizer at exact face count natively, 3.83 and 5.51 dB operator-consistent).
See the [protocol](tools/mmtrain/OPERATOR_FLOOR_DECOMPOSITION_PROTOCOL_20261201.md)
and [result](tools/mmtrain/OPERATOR_FLOOR_DECOMPOSITION_RESULT_20261201.md).

The subsequent BC-1 test verified all 21 archived cut seam mappings and
compared the same QEM solver with those seams fixed and free at equal faces.
Static seam locks cost 1.539 dB PSNR [1.261, 1.849] under full-resolution
4× MSAA on Iris Xe. The locked solver still beat the ManyMesh cut by 6.159 dB
[5.113, 7.228], with lower LDR-FLIP on every asset. BC-1 supports a partial
seam penalty and motivates a separate test of the per-node face quotas.
The confirmation pool remains reserved.
See the [BC-1 result](tools/mmtrain/BASE_CUT_BC1_RESULT_20261202.md).

BC-2 compared those same locks and the same solver with exact archived
node quotas versus a global face target. At 640×360 full-resolution 4× MSAA
on Iris Xe, 16 of 21 reused models passed eligibility and the quota penalty
was 0.983 dB [0.549, 1.425]. The quota-matched solver still led ManyMesh by
5.489 dB [4.557, 6.547] and lost to archived meshoptimizer by 2.373 dB
[1.509, 3.179]. ManyMesh reuses source vertex positions at a higher rate
(94.74% versus 58.46%).
See the [BC-2 result](tools/mmtrain/BASE_CUT_BC2_RESULT_20261202.md).

BC-3 kept the seams and every node quota and restricted the same QEM solver
to original endpoints. All 16 models remained eligible. The restriction
cost 0.853 dB PSNR [0.615, 1.100], and the endpoint arm still led ManyMesh
by 4.636 dB [3.801, 5.540], with lower LDR-FLIP on all 16.
This bounds the measured placement-option penalty in the tested solver.
Isolating the cost of collapse ranking and intermediate hierarchy
construction remains open.
See the [BC-3 result](tools/mmtrain/BASE_CUT_BC3_RESULT_20261202.md).

BC-4 reset the same endpoint solver's error quadrics once at a shared
halfway checkpoint. With the same seams and node quotas, the restart was
within the frozen small-effect band on the 16-model Iris Xe cohort
(+0.109 dB PSNR [-0.014, +0.261]). The BC-3 baseline reproduced
byte-for-byte. This closes a single reset as the main explanation under
these conditions. Two Linux DAG builds passed exact source-leaf coverage,
selected-cut and per-node source-count checks. This removes a provenance
obstacle for testing the actual intermediate boundary and quota schedule
on newly captured hierarchies.
See the [BC-4 result](tools/mmtrain/BASE_CUT_BC4_RESULT_20261202.md)
and [lineage preflight](tools/mmtrain/LINUX_DAG_LINEAGE_PREFLIGHT_20261202.md).

BC-5 replayed the actual intermediate budgets at the same final node
quotas on the two verified Linux DAGs. Staging improved PSNR by 0.543 dB
on Iceplant and reduced it by 0.562 dB on Ottoman. Both simpler QEM
replays trail the equal-total-face stock meshoptimizer result. This
development screen finds mixed effects and motivates matching the stock
simplifier to the same final partition and node quotas before interpreting
the remaining gap. See the [BC-5 result](tools/mmtrain/BASE_CUT_BC5_RESULT_20261203.md).

BC-6 held every original node quota and source partition fixed. Stock
meshoptimizer met all 683 face quotas but no model met the original
strict seam contract. BC-7 checked composability of source and simplified
patch states and recovered 12/16 eligible outputs without changing
the meshes. At equal node quotas it had no clear PSNR advantage over
endpoint QEM (+0.336 dB, interval [−0.034, +0.821]) and worsened mean
LDR-FLIP. The global equal-total-face stock arm led constrained stock
by 3.244 dB. This motivates a controlled change to actual boundary
collapses or grouping. The two-state compatibility check is limited to
the fixed partition. See the [BC-6 result](tools/mmtrain/BASE_CUT_BC6_RESULT_20261203.md)
and [BC-7 result](tools/mmtrain/BASE_CUT_BC7_RESULT_20261203.md).

BC-8 permitted bounded synchronized endpoint collapses between paired
nodes. With the original exterior and face budgets fixed, it admitted all
12 development models and changed PSNR by −0.149 dB [−0.483, +0.162]
relative to locked endpoint QEM. Mean LDR-FLIP rose by 0.000020. Union
QEM and compatible stock meshoptimizer scored better at the same total
faces. Close this seam prepass before scoring reserved assets. See the
[BC-8 result and raw-frame audit](tools/mmtrain/BASE_CUT_BC8_RESULT_20261203.md).

BC-9 kept the seams and pair budgets fixed and separately chose the face
split inside each pair. The gains were +0.124 dB with locked seams and
+0.073 dB with synchronized seams, with FLIP intervals crossing zero.
Union still led locked reallocation by 0.339 dB, and compatible stock
led by 3.300 dB. This closes the tested allocator and leaves the
confirmation pool unused. See the [BC-9 result](tools/mmtrain/BASE_CUT_BC9_RESULT_20261203.md).

BC-10 changed collapse priority at the same source endpoints and quotas
on 12 development models. Subtracting past error from neighboring patches
changed PSNR by −0.014 dB. Marginal quadric error improved mean LDR-FLIP
over both endpoint QEM and compatible meshoptimizer, with +0.110 dB PSNR
[−0.084, +0.262] against endpoint QEM. Both configurations missed the
predeclared gate. Separately solving each node changed Ottoman's triangle
sets despite equal quotas and a shared source-edge catalog. See the
[BC-10 result and scope](tools/mmtrain/BASE_CUT_BC10_RESULT_20261203.md).

BC-11 changed the position of locked interfaces while keeping stock
simplification, node sizes and every quota fixed. Angular-weighted
partitions improved PSNR and LDR-FLIP relative to the archived 12-model
partition. The paired gain over compact retiling was 0.047 dB
[−0.021, +0.160], and both image thresholds failed. The tested feature
objective extends known feature-weighted partitioning into a controlled
screen. Two exact balance-constrained cut probes found further reductions
in edge count and passed local geometry admission. The reserved assets
remain untouched. See the [BC-11 result](tools/mmtrain/BASE_CUT_BC11_RESULT_20261203.md).

BC-12 certified shorter unweighted seams at the same side sizes and quotas.
On the 11 admitted models, 180 fewer seam edges changed PSNR by −0.039 dB
[−0.303, +0.164] versus the greedy compact control. Local admission was
insufficient on Rock, where independently selectable simplified patches
could create a nonmanifold edge. Exact search sharpened the geometry control
and failed its image-quality gate. See the
[BC-12 result and audit](tools/mmtrain/BASE_CUT_BC12_RESULT_20261203.md).

BC-13 tested source occlusion while holding seam edge counts, stock
simplification, and quotas fixed. The visibility-aware partition
increased visible contour length by 37.6% on changed pairs, and PSNR
changed by −0.003 dB [−0.035, +0.032] across 11 models. Only two met the
coverage gate. This keeps direct post-AA edit impact as a separate
question. See the [BC-13 result and audits](tools/mmtrain/BASE_CUT_BC13_RESULT_20261203.md).

BC-14 selected 24 changes by measured full-source MSAA image loss. It
scored +0.044 dB [+0.017, +0.080] higher than certified compact on 12
held-out views per development model, and trailed same-total-face global
meshoptimizer by 3.241 dB. The exact-quota selector missed its gate.
Image-driven geometry edits are established prior art. This experiment
only measures the tested candidate menu under the fixed-interface contract.
See the [BC-14 result and audit](tools/mmtrain/BASE_CUT_BC14_RESULT_20261203.md).

BC-15 increased the simplification domain to groups of up to eight original
nodes using a vendored JS/WASM wrapper. BC-16 subsequently found a vertex
count error in that wrapper. The following BC-15 values describe the
archived run. See the [BC-16 audit](tools/mmtrain/BASE_CUT_BC16_RESULT_20261203.md)
and [BC-17 rerun](tools/mmtrain/BASE_CUT_BC17_RESULT_20261203.md).

BC-15 merged groups of up to eight original
nodes, summing their quotas and locking group exteriors. The static Iris Xe
comparison recovered 1.903 dB [1.572, 2.258] over per-node stock and left
1.341 dB to equal-total-face global stock. All 12 models improved on both
PSNR and LDR-FLIP. The effect combines relaxed internal locks, pooled
budgets, and broader simplification. Grouped simplification is established
in Nanite and meshoptimizer. A paper-facing candidate requires a gain at
matched switching granularity and complete frame cost against upstream
clustered LOD. See the [BC-15 result and audit](tools/mmtrain/BASE_CUT_BC15_RESULT_20261203.md).

BC-16 tested the retargeted, corrected group cuts against official
meshoptimizer v1.3 level one. Eight pairs exactly matched the new stock
budgets, and four stock outputs failed the source topology gate. On the
eligible set, the grouped result was −0.914 dB [−1.452, −0.360] with worse
LDR-FLIP on every model. This closes the tested retargeted design. A new
candidate needs a different mechanism, current hierarchy controls, and a
measured quality-cost gain. See the [BC-16 result and audit](tools/mmtrain/BASE_CUT_BC16_RESULT_20261203.md).

BC-17 rebuilt both BC-15 arms with the corrected vertex count and kept
10 matched pairs. The eight-node layout beat per-node simplification by
1.632 dB [1.076, 2.114] and reduced LDR-FLIP. This confirms a scoped
domain-size effect over the older per-node control. The stronger
official clustered control remains ahead in its separate exact-face
comparison. See the [BC-17 result](tools/mmtrain/BASE_CUT_BC17_RESULT_20261203.md).

BC-18 kept the solver version, group interfaces and total budget fixed.
Global pooling recovered +1.109 dB over fixed separate quotas. Removing
the internal pins in that same global simplifier recovered a further
+0.743 dB. The solver version change was −0.054 dB. BC-19 reproduced
+1.043 dB by replaying the global locked quotas in independent groups.
Equal-quota global scheduling then gained +0.066 dB [−0.014, +0.123].
The replay was close to the official cluster hierarchy on PSNR and its
FLIP difference remained unresolved. The measured allocation effect
supports a scoped analysis. A paper method still needs a rule that moves
the quality-cost frontier on legal cuts and independent assets. See the
[boundary controls](tools/mmtrain/BASE_CUT_BC18_RESULT_20261203.md) and
[quota replay](tools/mmtrain/BASE_CUT_BC19_RESULT_20261203.md).

A separate Mitsuba CPU projective-silhouette fit lowered training loss on two
reused Khronos assets, but LDR-FLIP worsened on both 24-pair reserved-view
sets. PSNR changed by +0.0429 dB for the candle holder and -0.0920 dB for the
shoe. This is mixed evidence from a silhouette-only objective, not an asset-
held-out or final-AA result; it does not establish a silhouette method. See the
[full report](tools/mmtrain/PROJECTIVE_SILHOUETTE_CPU_20261124.md) and
[pinned CPU workflow](.github/workflows/manymesh-projective-cpu.yml).

A separate CPU implementation using PyTorch3D's soft coverage ran on the local
WSL2 laptop with `torch 2.4.1+cpu`; it did not train a neural network or use
CUDA. Training coverage MSE fell by only 0.192% and 0.035% on two reused
assets. Against the meshoptimizer initializer, FLIP worsened for BarramundiFish
under native sampling and for both assets under 4× MSAA. The frozen gate fails;
this configuration is closed and the 30-model pool remains unscored. Scoring
used a Vulkan llvmpipe CPU adapter, so it supplies no hardware timing result.
See the [protocol](tools/mmtrain/PYTORCH3D_CPU_SILHOUETTE_PLACEMENT_PROTOCOL_20261127.md),
[result](tools/mmtrain/PYTORCH3D_CPU_SILHOUETTE_PLACEMENT_20261127.md), and
[raw per-view receipt](tools/mmtrain/PYTORCH3D_CPU_SILHOUETTE_PLACEMENT_20261127.json).

A post-hoc attribution on the already-scored 21-model cohort further weakens a
silhouette-dominance premise: the XOR region contains 31.0% of ManyMesh squared
grayscale error without AA (95% source-group bootstrap CI 27.4%-34.8%) and
16.3% after 4x MSAA (13.7%-19.1%); none of the 16 groups exceeds 50% in either
mode. 4x MSAA removes 38.8% of ManyMesh's native squared error, versus 58.0%
for QEM and 67.1% for meshoptimizer; for ManyMesh the reduction splits into
20.7 percentage points inside the XOR mask and 18.1 points outside. This
diagnostic's paired group contrast finds 19.2 pp more total error removed for
QEM than ManyMesh (95% unadjusted CI 14.3-23.7) and 28.3 pp more for
meshoptimizer (23.1-33.0). The QEM difference is almost entirely outside the
XOR region: -0.3 pp inside (-1.5 to +1.0), +19.5 pp outside (14.8-23.6).
These are post-hoc results on the same flat-grayscale fixed-view cohort, not
independent confirmation or a perceptual metric. The historical 68.3% single-
view Monkey value used a DAG cut as reference. Do not motivate a paper with a
universal claim that silhouette pixels dominate error. Any method should target
whole-image quality after AA and beat these controls. See the full
[21-model attribution](tools/mmtrain/POLYHAVEN_SILHOUETTE_ATTRIBUTION_20261125.md).

Silhouette-aware LOD and clipping have direct precedents in
[Luebke–Erikson (1997)](https://dl.acm.org/doi/10.1145/258734.258847)
and [Sander et al. (2000)](https://hhoppe.com/silclip.pdf). Luebke's [1998
dissertation](https://www.luebke.us/publications/pdf/dissertation.pdf) details
the 1997 view-dependent method: it uses a cone-of-normals/view-cone test to
identify possible silhouette nodes, assigns them a tighter screen-space
threshold than interior nodes, collapses back-facing nodes, and also describes
minimizing screen-space error under a triangle budget. This directly closes
silhouette-weighted budgeting as a novelty claim. Image-driven
simplification also predates this project ([Lindstrom–Turk (2000)](https://faculty.cc.gatech.edu/~turk/my_papers/image_simp_tog2000.pdf)).
Budgeted LOD selection also predates this project: see
[Funkhouser–Séquin (1993)](https://www.cs.princeton.edu/courses/archive/spr01/cs598b/papers/funkhouser93.pdf)
and [Mason–Blake (1997)](https://doi.org/10.1111/1467-8659.16.3conferenceissue.21).
Funkhouser–Séquin optimize scene-level representation and rendering choices
under a target frame time. Mason–Blake formulate hierarchical LOD selection
with shared representations and a resource budget. The authors' [corrected
1999 technical report](https://people.cs.uct.ac.za/~edwin/MyBib/1999-mason.pdf)
formulates this as a hierarchical multiple-choice knapsack problem and targets
predicted frame time while maximizing estimated perceptual benefit; it also
states that it corrects an important error in the 1997 paper. The prior-art
screen records which primary texts were read and which claims still rely on
abstracts or previews.
Learned perceptual-error prediction exists for shading-rate selection, not mesh
topology ([Cardoso et al.](https://doi.org/10.1145/3522625)). Arm documents
Neural Super Sampling for the Mali G2-Ultra NX
([Arm product page](https://www.arm.com/products/silicon-ip-multimedia/gpu/mali-g2-ultra-nx));
this is not a baseline for unrelated phone hardware. Arm has also demonstrated
Nanite on a Mali-G925 phone, so “Nanite-like geometry on mobile” is not a
novelty claim ([device and test details](https://developer.arm.com/community/arm-community-blogs/b/mobile-graphics-and-gaming-blog/posts/mori-to-nanite-billions-of-triangles-on-mobile)).
Meshlet compression has direct published baselines, including
[Kuth et al.](https://gpuopen.com/download/Towards_Practical_Meshlet_Compression_paper.pdf)
and [AMD DGF](https://gpuopen.com/learn/amd-dgf-an-open-geometry-compression-standard/).

Other close work limits broader claims: differentiable topology reduction is
studied by [Neural Mesh Simplification (CVPR 2022)](https://openaccess.thecvf.com/content/CVPR2022/papers/Potamias_Neural_Mesh_Simplification_CVPR_2022_paper.pdf);
image-guided adaptive subdivision with watertightness constraints by
[Differentiable Micro-Mesh Construction (CVPR 2024)](https://openaccess.thecvf.com/content/CVPR2024/papers/Dou_Differentiable_Micro-Mesh_Construction_CVPR_2024_paper.pdf);
and local learned topology refinement by
[Learned Localized Mesh Refinement](https://doi.org/10.1145/3829340.3842280), accepted as a
SIGGRAPH Asia 2026 Conference Paper; the authors' institutional publication
list says its presentation is deferred to SIGGRAPH 2027
([full arXiv paper](https://arxiv.org/html/2609.31946),
[publication list](https://adg.csail.mit.edu/?page_id=13)). It builds a
progressive vertex-split forest and a locally conditioned autoregressive model
for geometry and topology updates. It demonstrates view-dependent local
upsampling under a face budget. Its task is refinement of coarse meshes, not
render-matched simplification of a fixed authored asset; the paper reports
mesh-distribution and triangle-quality metrics plus a ship-drag application,
not post-MSAA or post-upscaler image quality. This closes local refinement and
view-dependent budget allocation as standalone novelty claims. It does not
answer the narrower, untested question of optimizing an authored hierarchy for
a specified final reconstruction operator. That task distinction is a
comparison to test, not proof of novelty.
[HLoD (Eurographics 2026)](https://diglib.eg.org/items/429b6aa4-7897-4217-b297-272992d745ae) jointly optimizes a hierarchy for 3D Gaussian Splatting. Its official abstract
supports broad hierarchy-optimization claims, but the full paper was not
available in this review. [T²-Splat (arXiv v1, 2026-11-04)](https://arxiv.org/abs/2611.06974)
combines QEM edge collapse, gradient-driven vertex splits, multi-view image
supervision, and scale-adaptive per-face mip-textures that reduce aliasing and
flicker. It reconstructs scenes from images; it does not create a cluster DAG
for an authored asset or evaluate a separate final hardware MSAA/upscaler. This
closes broad claims to differentiable adaptive mesh topology and scale-aware
appearance filtering; the narrower authored-hierarchy/post-reconstruction
comparison remains untested and is not a novelty claim.
Reiser et al.'s [Binary Opacity Grids (SIGGRAPH 2024)](https://www.cvlibs.net/publications/Reiser2024SIGGRAPH.pdf)
extracts and chunk-simplifies a mesh from multi-view images, then uses TAA to
render thin and subpixel geometry. Its moving-camera TAA result is close to
16x SSAA in image metrics, and it reports a Pixel 8 Pro measurement. This
establishes thin-geometry reconstruction plus temporal AA as prior art, but it
does not optimize an authored cluster LOD against TAA; its TAA comparison should
be included if ManyMesh selects a temporal operator.
Nanite's [SIGGRAPH 2021 course](https://advances.realtimerendering.com/s2021/Karis_Nanite_SIGGRAPH_Advances_2021_final.pdf)
selects clusters below one pixel of projected error and relies on TAA to blend
subpixel LOD changes. Unreal's current [TSR thin-geometry system](https://dev.epicgames.com/documentation/en-us/unreal-engine/thin-geometry-detection-with-temporal-super-resolution)
accumulates coverage over time and relaxes history rejection for geometry-driven
flicker, at the cost of additional passes. This is direct production practice
for coupling mesh LOD and temporal reconstruction; it narrows any claim that
LOD decisions ignore temporal reconstruction in general. It does not establish
offline optimization of mesh geometry against the final TSR operator.
NVIDIA's [stochastic LOD implementation for DXR](https://developer.nvidia.com/blog/implementing-stochastic-lod-with-microsoft-dxr/)
randomly selects mesh LODs and accumulates frames when the camera is still to
recover antialiasing. Together with Nanite's TAA-blended subpixel transitions,
this means per-frame LOD jitter plus temporal accumulation is not a standalone
novelty claim. It may be retained as a comparator or as one component of a
different, measurable hierarchy-optimization method, but should not be opened
as a new contribution direction by itself.
Loubet and Neyret's [hybrid mesh-volume LoDs](https://doi.org/10.1111/cgf.13138)
also simplify above-resolution surfaces and prefilter their appearance while
representing sub-resolution details volumetrically. The publisher abstract was
inspected, not the full paper; this is prior art for scale-aware mesh/appearance
prefiltering, with a different representation and rendering pipeline.
Neural level-of-detail and progressive geometry compression are also established:
[N-GLOD (CVPR 2021)](https://research.nvidia.com/labs/toronto-ai/nglod/) uses
an octree feature volume with multilevel SDF interpolation, and
[Neural Progressive Meshes (SIGGRAPH 2023)](https://vovakim.com/papers_small/23_SIGGRAPHConference_NPM.pdf)
transmits per-face features and progressive residuals to trade bandwidth for
reconstruction quality. Weier et al.'s [Neural Prefiltering for
Correlation-Aware Levels of Detail (TOG 2023)](https://doi.org/10.1145/3592443)
learns appearance transport and visibility across a multilevel voxel grid for
physically based rendering. Its full paper is now inspected; it closes broad
claims to neural appearance LOD and multiscale appearance preservation, but it
does not simplify triangle meshes or optimize them for raster AA/upscaling.
Zhou et al.'s [Appearance-Preserving Scene Aggregation for Level-of-Detail
Rendering (TOG 2025)](https://doi.org/10.1145/3708343) independently provides
multiscale voxel scene LOD and discusses differentiable raster mesh fitting;
its future-work section proposes combining scene aggregation with gradient-
based optimization. This is a strong conceptual neighbor, even though it does
not optimize a triangle-mesh cluster DAG for a specified post-AA/upscaler
operator.
Together, these methods use different representations
and tasks, but rule out broad “neural LOD,” “latent mesh compression,” “learned
residual geometry,” hierarchy optimization, learned refinement, or scale-aware
image-fitting novelty claims, and LTM specifically rules out broad render-guided
mesh simplification or post-simplification geometry refinement claims. They do
not establish a result for a constrained triangle-mesh cluster DAG optimized
for actual post-AA/upscaler quality. The
HLoD record exposes the paper and supplement, but their full contents were not
available in this review. For user-preference claims, perceptual
silhouette and transition modeling has also been tested against observers in
[Gaze-Contingent Perceptual LoD Prediction (EGSR 2023)](https://doi.org/10.2312/sr.20231130),
which also reports a desktop Nanite comparison. This is prior art, not a
ManyMesh result or mobile measurement.

## Requirements for any future candidate

No optimized fitting candidate has passed. The latest two-asset FSR1
secant-sketch optimizer passed parity and derivative checks, but only two of
five arms found a legal training-loss-decreasing step; all three Poly Haven
arms failed, so the frozen gate stopped before quality scoring. This closes
that proposal and schedule, not every optimizer. Earlier multi-cut derivative
and geometry-safe rescaling traces remain exploratory because serialized
directions violated the normal floor. Any future optimizer must first produce
legal training updates for every preregistered strong control and pass a
development quality gate; the reserved confirmation pool remains untouched.
The separately frozen QEM dither diagnostic has now also failed: across 32
directions its rho rose only from 0.295 to 0.341, with a 95% bootstrap lower
bound of -0.032, paired-change lower bound of -0.054, and no sign-agreement
improvement (50%). Close that estimator and do not run its proposed fresh
five-arm gate. This is a derivative-only result, not a quality comparison; see
the [result](tools/mmtrain/FILAMENT_FSR1_QEM_DITHERED_GRADIENT_DIAGNOSTIC_20261129_RESULT.md)
and [audit receipt](tools/mmtrain/filament_fsr1_qem_dithered_gradient_diagnostic_AUDIT_20261129.json).
The two-asset nvdiffmodeling control below remains a frozen CUDA-specific
comparator; CUDA is required by that implementation only. It is not a general
requirement for differentiable fitting, local CPU validation, or the FSR1
pilot. Do not score the confirmation pool unless a newly frozen method clears
the full development gate and deployment-matched single-cut controls are
included.

The latest seven-asset source-reference screen is only development evidence. It
found two all-metric wins over meshoptimizer on a 987-face GlassBrokenWindow,
no win over eligible QEM pairs, and losses on most eligible comparisons. Its
one-float32-ULP boundary rule was chosen retrospectively. See the
[screen report](tools/mmtrain/KHRONOS_EQUAL_FACE_QUALITY_SCREEN_20261123.md)
and its [metrics and hashes](tools/mmtrain/khronos_equal_face_quality_screen_20261123.json).
For that asset, the border-preserving fast-simplification QEM control returned
859 faces at all three requested cut targets (381, 491, and 569), so the two
eligible wins are meshoptimizer-only; the QEM scores are not equal-face results.
This result does not test differentiable fitting or post-upscaler quality.

1. The frozen two-asset input gate uses legal matched geometry at 50%
   retention; lower targets failed eligibility. Its nvdiffmodeling-based
   placement control remains unrun because that specific implementation needs
   CUDA. Run it only if completing that comparator would change a decision;
   it is not a prerequisite for the already observed local failures. See the
   [input preflight](tools/mmtrain/APPEARANCE_INPUT_PREFLIGHT_20261123.md).
2. Before selecting any replacement, verify its closest prior art, a runnable
   local implementation, and a decision-changing comparison. Freeze the asset
   rights, source hashes, asset-level split, region-held-out views, controls,
   resource budget, metrics, and pass/fail margins before fitting or scoring.
3. A pre-score pool contains 30 exact-face eligible Poly Haven models across
   25 family groups and nine categories. A superseding camera manifest now
   holds out one contiguous spherical cap with a 15-degree guard band and two
   distance bands. The pool remains untouched. Re-pin the active renderer
   source and binary before scoring, and require a method to pass its
   development gate first. See the [pool provenance](tools/mmtrain/POLYHAVEN_CONFIRMATION_POOL_20261125.md)
   and [region-blocked camera manifest](tools/mmtrain/POLYHAVEN_REGION_BLOCKED_VIEWS_20261128.md).
4. Report LDR-FLIP, PSNR, SSIM, silhouette/coverage error, sampled surface and
   normal deviation, topology/boundary failures, and camera-motion transitions.
   Treat objective metrics as complementary; a “perceptual” claim needs ratings
   or a predictor validated against ratings on held-out assets. The paper
   protocol calls for at least 20 newly cleared models across five or more
   predeclared shape categories, with uncertainty estimated across assets.
   Keep all views and paths for each source model in the same asset split.
5. Report quality first at matched face count, then at matched complete frame
   time. Also report an equal-quality cost point when interpolation is
   supported. Include offline time, asset bytes, load/decode time, memory, CPU
   selection and GPU time. Mobile performance requires measurements on a real
   phone; desktop timings do not establish it.

Stop if this frozen control fails on reserved views, the surrogate misranks
real reconstruction results, the candidate loses to matched controls, or legal
boundary/topology constraints fail. Do not change the public `.mmb` format or
rendering API before this gate passes. For concise status, see [MANYMESH.md](MANYMESH.md)
and the [next-experiment gate](MANYMESH_NEXT_EXPERIMENT_GATE.md).
