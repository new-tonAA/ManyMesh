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

| Finding | Scope |
|---|---|
| **−2.27 dB PSNR** for ManyMesh versus meshoptimizer | Full-source reference, 21 Poly Haven models at equal 50% face retention, 24 view-distance pairs, native sampling at 640×360 on Iris Xe. [Quality report](tools/mmtrain/POLYHAVEN_QUALITY_SCREEN_20261124.md) |
| **0.171% of pixels and 31.0% of squared grayscale error** at silhouette XOR | Median pixel share and group-mean error share across the 21 models at native sampling on Iris Xe. The error share falls to 16.3% with 4× MSAA. [Silhouette analysis](tools/mmtrain/POLYHAVEN_SILHOUETTE_ATTRIBUTION_20261125.md) |
| **26.155 ms to 6.657 ms** raster interval at 10,000 instances | Standard meshoptimizer cut on BarramundiFish, 1280×720, 4× MSAA, Iris Xe. Single-view desktop raster timing. [Instance-scale report](tools/mmtrain/INSTANCE_SCALE_BARRAMUNDIFISH_SCREEN_20261125.md) |

## Current findings
**External simplification baseline (2026-12-17).** Among the eight outputs
  passing exact-face, topology, and boundary checks, the pinned third-party
  Wild Mesh implementation scored **+9.56 dB PSNR** over current ManyMesh and
  **+4.54 dB** over preserve-border QEM. It does not dominate meshoptimizer:
  PSNR is uncertain, 1024 px SSIM favors meshoptimizer, and only LDR-FLIP has
  a small stable advantage. Six of 14 outputs were ineligible. This is exposed,
  geometry-only development evidence, not a new method or rendering result.
  [Protocol](tools/mmtrain/WILD_MESH_BASELINE_PROTOCOL_20261217.md) | [results](tools/mmtrain/WILD_MESH_BASELINE_RESULT_20261217.md) | [raw receipt](tools/mmtrain/wild_mesh_baseline_result_20261217.json)

- On eight matching models at 640×360, 4× MSAA and equal faces, giving
  independent groups the face quotas found by a global locked solve added
  **+1.04 dB** on Iris Xe. The 95% interval was **+0.37 to +1.87 dB**. The
  replay scored **+0.08 dB** versus official v1.3 cluster LOD, with no
  resolved FLIP advantage. [Boundary controls](tools/mmtrain/BASE_CUT_BC18_RESULT_20261203.md) ·
  [Quota replay](tools/mmtrain/BASE_CUT_BC19_RESULT_20261203.md)
- At equal faces, the corrected eight-node layout gained **+1.63 dB** over
  per-node simplification on 10 models. In a separate eight-model study,
  it trailed the official meshoptimizer v1.3 cluster LOD by **0.91 dB**, with
  worse FLIP on all eight. Both studies used 24 view-distance pairs per model,
  full source references, 640×360, and 4× MSAA on Iris Xe. [Domain-size result](tools/mmtrain/BASE_CUT_BC17_RESULT_20261203.md) ·
  [Stock comparison](tools/mmtrain/BASE_CUT_BC16_RESULT_20261203.md)
- Applying FSR1 to the full-source reference recovered the native PSNR
  ranking on 18 of 21 models at 640×360 on Iris Xe. A full-resolution MSAA
  reference recovered it on five. [Reference comparison](tools/mmtrain/OPERATOR_FLOOR_DECOMPOSITION_RESULT_20261201.md)
- A same-face Iris Xe/D3D12 hardware screen closed the tested ManyMesh
  threshold/ratio cuts against meshoptimizer: at 2,756 faces ManyMesh was
  0.0483 ms / 32.25 dB, while meshoptimizer was 0.0512 ms / 45.25 dB. This is
  a negative control, not a mobile or SIGGRAPH result. [Hardware curve](tools/mmgeo/HARDWARE_QUALITY_COST_CURVE_20261204.md)
- A quality-gate toggle on the current Chinese-armchair DAG did not reveal a
  hidden win: with the same `mmgeo` import, the gate-on cut was 4.34 dB below
  matched meshoptimizer, and gate-off fell another 7.23 dB with no meaningful
  GPU-time change. Relaxing the existing rejection switch is closed as a
  negative control. [Corrected toggle screen](tools/mmgeo/QUALITY_GATE_TOGGLE_HARDWARE_SCREEN_20261205.md)
- A static cabinet sidecar cut reduced selected-page bytes by 55.06% and
  requests from 11 to 1, but its exported normals were zero. A diagnostic
  normal repair reached only 28.47 dB / 0.952933 SSIM / 0.049605 FLIP at
  0.1484 ms on Iris Xe, versus 48.41 dB / 0.995762 / 0.001036 at 0.1655 ms
  for same-face meshoptimizer. Keep this as asset-load accounting, not a
  quality-preserving method. [Corrected sidecar audit](tools/mmtrain/STATIC_SIDECAR_ATTRIBUTE_UPGRADE_20261214.md)
- On eight hash-pinned Thingi10K validation meshes, 20-bit Draco full-mesh
  payloads used **29.8% fewer bytes** than the paired meshoptimizer codec with
  identical measured geometry LDR-FLIP; Draco decoded more slowly on five of
  eight meshes. This is a CPU geometry-payload baseline, excluding materials,
  GPU upload, phone timing, and complete-frame cost. [Codec rate-distortion screen](tools/mmtrain/GEOMETRY_CODEC_RATE_DISTORTION_20261122.md)
  [current recheck](tools/mmtrain/GEOMETRY_CODEC_RATE_DISTORTION_RECHECK_20261205.md) ·
  [attribute-byte floor](tools/mmtrain/GEOMETRY_CODEC_ATTRIBUTE_FLOOR_20261205.md)
- A decoded 20-bit Draco cabinet cut reached **0.1354 ms** p50 on Iris Xe, but
  only **27.22 dB / 0.936347 SSIM / 0.051278 LDR-FLIP**; the exact-face
  meshoptimizer control reached **48.41 dB / 0.995762 / 0.001036** at
  **0.1651 ms**. This is a geometry-only desktop diagnostic: CPU decode,
  attributes, upload, complete-frame time, and phone performance are outside
  the pass. [Decoded hardware quality screen](tools/mmtrain/GEOMETRY_CODEC_HARDWARE_QUALITY_CABINET_20261205.md)
- The complete boundary-preserving ClusterLOD curve found no quality-preserving
  speed point: near-matched levels were **1.05--6.98% faster only after image
  regressions**, while the only quality-improving level was **1.65% slower**.
  [Full-level hardware curve](tools/mmgeo/CLUSTERLOD_BOUNDARY_FULL_CURVE_SCREEN_20261214.md)
- Lossless vertex-fetch remapping removed **28.8%** of an uncompact research
  PLY but changed Iris Xe p50 by only **+0.20--0.34%** and preserved image
  metrics exactly; canonical meshoptimizer output was already compact. This is
  export hygiene, not a frame-time method. [Vertex-fetch screen](tools/mmgeo/VERTEX_FETCH_LAYOUT_SCREEN_20261205.md)
- All **24** topology-valid mixed frontiers of the boundary-preserve graph were
  checked: **15** met the image-quality floor, but **0** met the 5% GPU-cost
  gate. The fastest quality-preserving row was still **0.84% slower** than
  stock. [Mixed-frontier hardware screen](tools/mmgeo/CLUSTERLOD_MIXED_FRONTIER_HARDWARE_SCREEN_20261214.md)
- A preregistered `tier=maximum` hierarchy-selection control passed the full
  quality bundle at **1/4** matched budgets, the 5% GPU-cost floor at **0/4**,
  and the combined gate at **0/4**. Its only quality pass was **6.39% slower**
  than meshoptimizer, so tier-only selection is closed. [Tier hardware screen](tools/mmgeo/TIER_MAXIMUM_HARDWARE_SCREEN_20261204.md)
- A bit-packed cluster-affine sidecar reduced the complete attribute payload by
  **20.24--22.85%** at 10--14 bits, with 12/14-bit decoded cuts staying close
  to the exact selected image in a three-view Iris Xe calibration. The decoded
  draw changed by only **-1.47% to -0.50%**, which is below the timing gate and
  not a complete-frame or phone result. The underlying cut remains below
  same-face meshoptimizer, so this is an asset-load engineering baseline, not
  a format or SIGGRAPH method. A three-asset follow-up found the fixed metadata
  limits bronze ray to 10.29--13.27% and cabinet to 14.74--17.56% reduction.
  [Quantized sidecar screen](tools/mmgeo/CLUSTER_QUANTIZED_SIDECAR_SCREEN_20261204.md)
  · [Cross-asset screen](tools/mmgeo/CLUSTER_QUANTIZED_SIDECAR_CROSS_ASSET_20261204.md)
- Packing positions, normals, and UVs together removes **33.28--45.98%** of
  the complete selected-cut attribute payload on bronze ray, armchair, and
  cabinet at 10--14 bits. The 12-bit rows stayed within 0.0012 mean LDR-FLIP
  on the two lit assets (cabinet is a zero-normal geometry diagnostic), but
  Python decode took 3--24 ms and the decoded draw was unchanged within timing
  noise. This remains a research-only asset-load baseline, not a production
  format or SIGGRAPH method. [Attribute-packed screen](tools/mmgeo/CLUSTER_ATTRIBUTE_PACKED_SIDECAR_SCREEN_20261204.md)
- An attribute-complete Draco baseline now encodes position, normal, and UV in
  one stream. At 12 bits it is **49--53% of the sidecar bytes** and decodes
  **4--7x faster** on bronze/armchair, with mean LDR-FLIP 0.000273 and 0.001582.
  This closes the sidecar as a compression-leading method; face-attribute
  remapping and complete-frame upload are still not measured. [Draco baseline](tools/mmtrain/ATTRIBUTE_DRACO_BASELINE_20261204.md)
- A rate-adaptive 8/10/11/12/14-bit sidecar allocation kept the same total
  bytes as uniform 11-bit streams and improved mean PSNR by **+0.163 dB** on
  armchair and **+3.618 dB** on bronze ray, with lower FLIP on both. The
  decoded draw expands to float32, so its GPU p50 was unchanged/slightly slower;
  this is a two-asset rate--distortion preflight, not a phone or SIGGRAPH result.
  [Rate-adaptive screen](tools/mmgeo/RATE_ADAPTIVE_ATTRIBUTE_SIDECAR_SCREEN_20261205.md)
- A GPU-side packed-vertex screen kept position and normals as `u16` attributes
  and decoded them in the vertex shader. It reduced vertex bytes by **33.3%**
  on both development cuts, with 68.24/72.10 dB PSNR against the float32 path,
  while the longer Iris Xe GPU p50 deltas were +1.55% and −0.37%. A 10,000-
  instance stress run still changed p50 by only +0.0087%/+0.0033%, so this is
  a bandwidth result, not a complete-frame or phone performance win. The
  640×640 long repeat likewise stayed within ±0.01%; a short −9.9% Bronze
  capture was not reproducible and is excluded.
  [Packed decode screen](tools/mmgeo/GPU_PACKED_VERTEX_DECODE_SCREEN_20261205.md)
- A lossless `uint16` index-buffer screen halved index bytes on 22,500-instance
  armchair and bronze stress scenes. GPU p50 moved **+0.579%** and **-0.326%**
  respectively, so the result is an exact-quality bandwidth baseline rather
  than a stable frame-time win. [Index-width screen](tools/mmgeo/INDEX_WIDTH_GPU_SCREEN_20261205.md)
- A frozen 2x2 vertex/index-width interaction screen combined packed `u16`
  position/normal records with `uint16` indices. On fair selected meshes the
  joint arm moved GPU p50 **+0.60%** (armchair) and **-1.37%** (bronze), below
  the 5% gate; packing quality stayed within 53.7/56.6 dB PSNR against the
  float32 selected meshes. This closes the interaction as a desktop engineering
  candidate, not a format or SIGGRAPH method. [Factor screen](tools/mmgeo/VERTEX_INDEX_FACTOR_GPU_SCREEN_20261205.md)
- The first new quality--cost grouping objective (shared-edge release per
  projected tile) passed build and topology checks but failed **0/2** complete
  gates: armchair matched the earlier tile-aware geometry, while bronze was
  **7.5164 dB** below meshoptimizer and **2.45%** slower. [Screen](tools/mmgeo/QUALITY_COST_GROUPING_SCREEN_20261204.md)
- A boundary-aware retry for rejected parent groups enumerated three-axis
  cuts and minimized cross-half shared vertices, but was a **0/2 no-op** at the
  frozen target: armchair remained **1,337 faces / 33 draws** and bronze
  **922 faces / 6 draws**, with identical normalized selected geometry. It is
  closed as a negative control. [Screen](tools/mmgeo/BOUNDARY_AWARE_RETRY_SCREEN_20261204.md)
- Boundary-pressure grouping produced different geometry, but failed the full
  gate on both assets: armchair was **0.08--0.48% slower** with identical
  metrics; bronze was only **2.57--3.23% faster** across two captures but lost
  **0.698 dB** PSNR, worsened FLIP, and
  rose from 6 to 9 draws. It is closed as a negative control. [Screen](tools/mmgeo/BOUNDARY_PRESSURE_GROUPING_SCREEN_20261204.md)
- A per-triangle projected tile-footprint construction was also closed: armchair
  was byte-identical and **0.10% slower**; bronze improved FLIP/SSIM slightly
  but lost **0.073 dB** PSNR, was **2.37% slower**, and rose from 6 to 9 draws.
  [Screen](tools/mmgeo/TRIANGLE_TILE_GROUPING_SCREEN_20261204.md)
- A spatially sorted scan-cluster construction changed the armchair hierarchy
  (144 nodes) but failed the matched-face gate: it lost **6.4224 dB** PSNR and
  was **5.38% slower** than meshoptimizer at 1,337 faces. It is closed as a
  research control. [Screen](tools/mmgeo/SPATIAL_SCAN_CLUSTER_SCREEN_20261204.md)
- A contour-risk scan clustered adjacent triangles by normal-flip risk over 32
  fixed view directions. At an exact 1,339-face budget it lost **6.5410 dB**
  PSNR and was **2.66% slower** than meshoptimizer, so this hierarchy objective
  is also closed as a negative control. [Screen](tools/mmgeo/CONTOUR_SCAN_CLUSTER_SCREEN_20261204.md)
- A topology-only research gate recovered **+0.45 dB** on armchair and **+0.10
  dB** on cabinet against the same-face meshoptimizer controls, but lost **8.14
  dB** on bronze ray. It is asset-sensitive, has no complete-frame evidence,
  and is closed as a method. [Screen](tools/mmgeo/TOPOLOGY_ONLY_GATE_SCREEN_20261205.md)
- An exhaustive scene-level screen of all **128** coarse-asset subsets found a
  quality-passing joint cut, but its two long Iris Xe repeats were only
  **-1.49%** and **-6.18%** GPU p50. Because both repeats must clear the 5%
  cost gate, joint cut selection is closed as a stable performance method;
  triangle reduction is not additive when it adds draws. [Joint frontier
  screen](tools/mmgeo/SCENE_JOINT_FRONTIER_SCREEN_20261205.md)
- The quality harness now records offscreen command submission and readback in
  addition to GPU timestamps. At matched budgets, ManyMesh was **6.19--7.15%
  faster** in this submit-and-wait diagnostic, but lost **5.38--6.55 dB PSNR**
  and failed every image-quality floor. This is not complete-frame or mobile
  evidence. [Diagnostic](tools/mmgeo/END_TO_END_SUBMIT_WAIT_SCREEN_20261204.md)
- The native Filament `mm_bench --headless` frame loop now runs in WSL, but only
  on Mesa llvmpipe. At 1,471 equal faces, ManyMesh was 3.65% slower in the
  software GPU frame median and remains a plumbing preflight, not hardware
  evidence. [Frame preflight](tools/mmgeo/FILAMENT_HEADLESS_FRAME_PREFLIGHT_20261204.md)
- The archived WASM simplifier read an incorrect vertex count, so earlier
  experiments using that wrapper retain their measured image scores as
  historical results. [Vertex-count and batch-order audit](tools/mmtrain/BASE_CUT_BC16_RESULT_20261203.md)

## Status

| Works in measured scope | Does not work in tested scope | Not measured |
|---|---|---|
| Reproducible CPU geometry and image-quality evaluation; fixed-view desktop comparisons; Vulkan and OpenGL compute tests under CPU llvmpipe. | Current ManyMesh cuts lose to matched-face QEM and meshoptimizer under native/full-resolution MSAA. The filtered-boundary proxy supplied enough ranking signal on only 4/18 models. | Equal-complete-frame-time quality, physical-phone performance and power, an untouched asset-held-out optimization win, user preference, and a validated custom temporal-method gain. |

On this laptop, the current D-drive WSL run passed **100/101** `test_manymesh`
tests; the only skip is the optional HTTP Range test without
`MANYMESH_HTTP_RANGE_TEST_URL`. The earlier loopback-fixture runner passed the
then-current suite including that transport case. The earlier `test_utils` run passed
336/336. Vulkan `compute_test` passed 7/7 on CPU llvmpipe; OpenGL passed 6/7
because the graphics-consumes-compute-output case is Vulkan-only. A full
desktop Debug build completed with parallelism 2 after repairing a zero-byte
generated Abseil object left by an interrupted build. The Iris Xe OpenGL route
still skips all seven compute tests because it exposes only Filament feature
level 1, so hardware GPU compute remains unverified. See the [latest WSL CPU
test record](tools/mmtrain/LOCAL_WORKSTATION_VERIFICATION_20261205.md),
[previous loopback record](tools/mmtrain/LOCAL_WORKSTATION_VERIFICATION_20261203.md),
[desktop build record](tools/mmtrain/LOCAL_WORKSTATION_VERIFICATION_20261129.md),
and [compute-test record](tools/mmtrain/LOCAL_WORKSTATION_VERIFICATION_20261126.md).

## Mobile validation handoff

An ordinary physical Android phone is sufficient for the first mobile
baseline; a flagship GPU and CUDA are not required. The minimum useful device
is Android 10 or newer on ARM64, with Vulkan 1.1 preferred (GLES 3.1 is an
accepted fallback), at least 4 GB of RAM, and USB debugging that works through
`adb`. The harness will replay the fixed Monkey/Dragon scenes and camera path,
then compare ManyMesh with meshoptimizer, MSAA, SMAA, and dynamic resolution at
the same complete-frame budget. It will record CPU/GPU time when available,
draws, triangles, memory, screenshots, and thermal observations. Emulator,
llvmpipe, and desktop timings cannot support a mobile-performance claim. See
the [device contract and preflight](tools/mmtrain/ANDROID_HARDWARE_PREFLIGHT_20261204.md).

## Research index

[SIGGRAPH submission gate](SIGGRAPH_2027_SUBMISSION_GATE.md)

[Current status and next gate](MANYMESH.md) ·
[SIGGRAPH 2027 direction](SIGGRAPH_2027_DIRECTION.md) ·
[Research roadmap](MANYMESH_RESEARCH_ROADMAP.md) ·
[Dated experiment history](MANYMESH_HISTORY.md) ·
[Prior-art screen](docs/manymesh/siggraph-prior-art-screen-20261123.md) ·
[Filament documentation](filament/README.md)

中文简介：[README.zh-CN.md](README.zh-CN.md)
