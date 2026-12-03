# ManyMesh

ManyMesh studies cluster-based mesh level of detail: how much geometry can be
removed before image quality falls, and whether that trade can pay for itself
at render time? **No SIGGRAPH-ready contribution or mobile-performance claim
is established.**

![Suzanne shown as a full mesh, an 8-cluster LOD, and a silhouette-difference view.](docs/manymesh/suzanne-lod.png)

*Illustrative fixed-view comparison: CC0 Khronos Suzanne, 3,936 source
triangles versus a 982-triangle meshoptimizer cut. Orthographic view, 384x384,
four samples per pixel. Orange marks missing coverage; blue marks extra
coverage. This is a development figure, not a benchmark result. See the
[figure receipt](docs/manymesh/suzanne-lod.json) for source hashes and license.*

## Evidence snapshot

| Finding | Scope and conditions |
|---|---|
| **-2.27 dB PSNR** for ManyMesh versus meshoptimizer | Mean paired difference; 95% source-family bootstrap interval [-2.69, -1.83]. 21 Poly Haven models, matched at 50% face retention, 24 view-distance pairs per model, native sampling, 640x360, Intel Iris Xe / D3D12. Reference: full source mesh. |
| **The reference choice changes the FSR1 ranking** | On Iris Xe via WSLg D3D12, the upscaler's own error was 22–406 times the LOD residual on 21 reused models at 640×360. Comparing simplified and full source meshes after the same half-resolution 4× MSAA plus FSR1 pipeline recovered the native three-way PSNR ranking on 18/21 models. Comparing the same simplified renders against a full-resolution MSAA reference recovered it on 5/21. Both comparisons use 24 view and distance pairs per model. See the [operator-floor result](tools/mmtrain/OPERATOR_FLOOR_DECOMPOSITION_RESULT_20261201.md). |
| **FSR1 swap oracle: +0.003 dB PSNR** | Per-view best-of-17 upper bound over geometry-ranked legal DAG cuts; four reused fixtures, 32 views, exact face budget. 95% asset-bootstrap CI [+0.00062, +0.00613] misses the pre-set +0.25 dB practical margin. CPU llvmpipe; this closes the tested selector screen, not a method result. |
| **0.171% of pixels; 31.0% of error** at silhouette XOR | Median native-sampling contour-mask pixel share and group-mean share of squared grayscale error across the same 21-model cohort. With 4x MSAA, the error share falls to 16.3%. This is a post-hoc geometric diagnostic, not a perceptual score. |
| **MSAA vs TAA: +1.019 dB PSNR, -0.000997 LDR-FLIP** | Mean paired cut-to-source differences over eight repository fixtures and 32 frames each; MSAA had lower FLIP and slightly lower SSIM. Captures were 320x180 on Vulkan llvmpipe CPU software. Not an equal-frame-time result. |
| **26.155 ms to 6.657 ms** raster interval at 10,000 instances | Standard meshoptimizer cut on one BarramundiFish asset, 1280x720, 4x MSAA, Intel Iris Xe / D3D12. Single-view raster-only desktop measurement; not a ManyMesh or full-frame win. |

The image-quality studies report PSNR, SSIM, LDR-FLIP, and task-specific
geometry diagnostics; the multi-frame screen also reports CGVQM-5. They do not
agree on one universal ranking. ManyMesh loses to matched-face QEM and
meshoptimizer under native and full-resolution MSAA. The FSR screen shows a
reference-dependent ranking change. Read the
[21-model quality report](tools/mmtrain/POLYHAVEN_QUALITY_SCREEN_20261124.md),
[FSR1 follow-up](tools/mmtrain/FILAMENT_FSR1_GEOMETRY_RANKING_640X360_RESULT_20261128.md),
[silhouette analysis](tools/mmtrain/POLYHAVEN_SILHOUETTE_ATTRIBUTION_20261125.md),
and [eight-model AA report](tools/mmtrain/FILAMENT_MULTI_ASSET_AA_SCREEN_20261127.md)
for protocols, per-model results, and limits. A fixed silhouette-priority QEM
variant also failed its pre-set LDR-FLIP gate on 18 development models
(mean delta +0.000028; 95% source-family interval crosses zero); see the
[full result](tools/mmtrain/CONTOUR_PRIORITY_QEM_POLYHAVEN_18_VALIDATION_RESULT_20261128.md).
The exploratory midpoint-gradient signal passed a fresh 32-direction
confirmation (rho 0.788; bootstrap lower bound 0.548; sign agreement 78.1%).
This validates directional prediction on one software-rendered asset only; no
geometry was optimized and no image-quality gain was measured. See the
[confirmation result](tools/mmtrain/FILAMENT_FSR1_SECANT_ADJOINT_CONFIRMATION_20261128_RESULT.md)
and [research gate](MANYMESH_NEXT_EXPERIMENT_GATE.md).
The same estimator also passed on a real 5,290-face MMLG cut with all 1,109
cluster-boundary vertices locked (rho 0.995; bootstrap lower bound 0.975;
32/32 signs). This remains derivative evidence only; the geometry optimizer
and image-quality comparison were not run in that single-cut test. See the
[DAG-cut result](tools/mmtrain/FILAMENT_FSR1_DAG_INTERIOR_ADJOINT_20261128_RESULT.md).
The corrected attribute-preserving five-arm FSR1 derivative gate passes four
arms but fails the equal-face QEM control (rho 0.295; bootstrap lower bound
-0.109; 50% sign agreement), so it stops before optimizer updates. This is
derivative evidence only, not an image-quality result. See the
[gate report](tools/mmtrain/FILAMENT_FSR1_ATTRIBUTE_PRESERVING_DIRECTION_GATE_RESULT_20261129.md)
and [independent audit](tools/mmtrain/filament_fsr1_attribute_preserving_direction_gate_AUDIT_20261129.json).
The actual-FSR1 legal-swap oracle then found only +0.003 dB mean PSNR headroom
and failed its frozen practical-effect margin; see the
[protocol](tools/mmtrain/FILAMENT_FSR1_DAG_SWAP_ORACLE_PROTOCOL_20261129.md)
and [result](tools/mmtrain/FILAMENT_FSR1_DAG_SWAP_ORACLE_RESULT_20261129.md).

## Research question

What makes the current cluster cut lose fidelity at equal triangle counts?
On 21 reused models rendered at 640×360 with 4× MSAA on Iris Xe, fixing the
cluster interfaces cost QEM **1.54 dB PSNR**. The seam-locked control still
beat ManyMesh by **6.16 dB PSNR** and lowered LDR-FLIP on every model.
On the 16 models that also matched every node's face quota, enforcing the
original quotas cost **0.98 dB** in the paired QEM control. Using only
original vertex positions cost a further **0.85 dB** at those quotas.
Even with these restrictions, QEM still led ManyMesh by **4.64 dB**.
A single midpoint reset of the error quadrics changed PSNR by **+0.11 dB**
with a 95% interval of **−0.01 to +0.26 dB**. Replaying the actual
intermediate DAG schedule changed PSNR by **+0.54 dB** on Iceplant and
**−0.56 dB** on Ottoman. Both schedules still trail stock meshoptimizer.
[Seams](tools/mmtrain/BASE_CUT_BC1_RESULT_20261202.md) ·
[Quotas](tools/mmtrain/BASE_CUT_BC2_RESULT_20261202.md) ·
[Placement](tools/mmtrain/BASE_CUT_BC3_RESULT_20261202.md) ·
[Quadric restart](tools/mmtrain/BASE_CUT_BC4_RESULT_20261202.md) ·
[Intermediate schedule](tools/mmtrain/BASE_CUT_BC5_RESULT_20261203.md)

Putting stock meshoptimizer under the same node quotas and checking
patch compatibility admitted **12/16** models. Its **+0.34 dB PSNR**
against endpoint QEM has an interval that crosses zero, and LDR-FLIP
worsened. The global stock model still leads the constrained one by
**3.24 dB** at equal total faces.
[Same partition comparison](tools/mmtrain/BASE_CUT_BC7_RESULT_20261203.md)

At the same quotas, synchronized collapses, pair-local face allocation,
and marginal quadric ranking missed their preset image-quality gates.
[Seam edits](tools/mmtrain/BASE_CUT_BC8_RESULT_20261203.md) ·
[Face allocation](tools/mmtrain/BASE_CUT_BC9_RESULT_20261203.md) ·
[Collapse ranking](tools/mmtrain/BASE_CUT_BC10_RESULT_20261203.md)

Moving locked seams with angular weights added **+0.24 dB** over the
original meshoptimizer partition, with lower LDR-FLIP. The gain over
compact repartitioning was **+0.05 dB** [−0.02, +0.16] and missed the
gate. This used 12 models, 24 views per model, full source references, and
4× MSAA at 640×360 on Iris Xe. [Repartitioning result](tools/mmtrain/BASE_CUT_BC11_RESULT_20261203.md)

An exact cut search removed 180 more seam edges on 11 matched models.
It changed PSNR by **−0.04 dB** [−0.30, +0.16] versus the greedy compact
control under the same render settings. [Certified cut result](tools/mmtrain/BASE_CUT_BC12_RESULT_20261203.md)

At the same seam edge counts, explicitly modeling source occlusion added
visible contour length but changed PSNR by **−0.003 dB** [−0.035, +0.032]
on 11 models in the same setup. Only two met the coverage rule.
[Visibility comparison](tools/mmtrain/BASE_CUT_BC13_RESULT_20261203.md)

Choosing among those seams using rendered MSAA error gave **+0.044 dB**
[+0.017, +0.080] at equal faces on 12 unused views per model across the
same 11 Iris Xe test models. It missed the quality gate and trailed
same-total-face global meshoptimizer by **3.24 dB**.
[Render-scored selection](tools/mmtrain/BASE_CUT_BC14_RESULT_20261203.md)

The archived group-size scan measured **+1.90 dB** [+1.57, +2.26] over
per-node simplification at equal faces on 12 Iris Xe test models. Its
vendored WASM wrapper passed an incorrect vertex count. Identical patch
requests could produce different triangles in different batches. The
images describe the archived outputs, and the domain-size effect needs a
corrected sweep. [Historical scan](tools/mmtrain/BASE_CUT_BC15_RESULT_20261203.md) ·
[Vertex-count audit](tools/mmtrain/BASE_CUT_BC16_RESULT_20261203.md)

Against the official meshoptimizer v1.3 cluster LOD at exactly equal
faces, the corrected grouped cut was **0.91 dB lower** and had higher
FLIP on all eight admitted models. Four stock cuts failed the source
topology checks. The quality test used the full original reference,
24 views per model, and 640×360 4× MSAA on Iris Xe.
[Equal-face cluster LOD comparison](tools/mmtrain/BASE_CUT_BC16_RESULT_20261203.md)

## Status

| Works in measured scope | Does not work in tested scope | Not measured |
|---|---|---|
| Reproducible CPU geometry and image-quality evaluation; fixed-view desktop comparisons; Vulkan and OpenGL compute tests under CPU llvmpipe. | Current ManyMesh cuts lose to matched-face QEM and meshoptimizer under native/full-resolution MSAA. The filtered-boundary proxy supplied enough ranking signal on only 4/18 models. | Equal-complete-frame-time quality, physical-phone performance and power, an untouched asset-held-out optimization win, user preference, and a validated custom temporal-method gain. |

On this laptop, `test_manymesh` passed **95/95** in the existing D-drive WSL
instance, including the HTTP Range integration test with a loopback fixture.
The earlier `test_utils` run passed 336/336. Vulkan
`compute_test` passed 7/7 on CPU llvmpipe. OpenGL `compute_test` passed 6/7;
the remaining graphics-consumes-compute-output test is Vulkan-only and was
skipped as expected. A full desktop Debug build completed with parallelism 2
after repairing a zero-byte generated Abseil object left by an interrupted
build. The Iris Xe OpenGL route still skips all seven compute tests because it
exposes only Filament feature level 1, so hardware GPU compute remains
unverified. See the [WSL CPU test record](tools/mmtrain/LOCAL_WORKSTATION_VERIFICATION_20261203.md),
[desktop build record](tools/mmtrain/LOCAL_WORKSTATION_VERIFICATION_20261129.md),
and [compute-test record](tools/mmtrain/LOCAL_WORKSTATION_VERIFICATION_20261126.md).

## Research index

[Current status and next gate](MANYMESH.md) ·
[SIGGRAPH 2027 direction](SIGGRAPH_2027_DIRECTION.md) ·
[Research roadmap](MANYMESH_RESEARCH_ROADMAP.md) ·
[Dated experiment history](MANYMESH_HISTORY.md) ·
[Prior-art screen](docs/manymesh/siggraph-prior-art-screen-20261123.md) ·
[Filament documentation](filament/README.md)

中文简介：[README.zh-CN.md](README.zh-CN.md)
