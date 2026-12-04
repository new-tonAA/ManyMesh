# Official ClusterLOD hierarchy preflight (2026-12-04)

## Purpose

The active performance hypothesis is defined over the official meshoptimizer
v1.3 ClusterLOD hierarchy, not only over a ManyMesh DAG.  This preflight
exports that hierarchy from the pinned demo, generates its native level cuts,
and checks the baseline with the same normal-parity hardware scorer.

The exporter is a research-only instrumentation of the pinned upstream demo;
it does not modify Filament, ManyMesh production code, `.mmb`, or the public
renderer API.  It records source vertices, groups, cluster refinement links,
cluster indices, and the hierarchy nodes to JSON.

## Frozen inputs

- Upstream meshoptimizer revision: `9e1f07b159d3cb777f1c67ed31fc11fd117986f4`.
- Asset: PolyHaven `chinese_armchair`, 2,675 source triangles.
- ClusterLOD configuration: pinned `clodDefaultConfig(128)` and upstream
  `DUMP=0..5` level cuts.
- Hardware scorer: Intel Iris Xe/D3D12, 256x256 grayscale, 4x MSAA, three
  fixed views, 16 frames and 3 batches.
- All source and candidate meshes use the same area-weighted normal pass.

## Native level result

The official level-one cut has 1,336 faces, nearly the 1,337-face fair
meshoptimizer control, but it is not a quality-cost win:

| arm | faces | p50 GPU ms | mean PSNR | mean SSIM | mean LDR-FLIP | mean silhouette XOR |
|---|---:|---:|---:|---:|---:|---:|
| fair meshoptimizer control | 1,337 | 0.125417 | 39.1457 dB | 0.996912 | 0.007875 | 0.000539 |
| official ClusterLOD level 1 | 1,336 | 0.133906 | 36.1505 dB | 0.993596 | 0.011269 | 0.001389 |

At nearly identical face count, level 1 is 2.995 dB lower in PSNR, has
0.003393 higher FLIP, and is 6.77% slower.  This is a baseline diagnostic, not
the final quality-aware controller; it does not test per-group reallocation
under a measured quality floor.

## Graph-structure check

For this pinned asset/configuration the exported refinement graph is a
whole-asset level chain, not a spatial set of independently refinable groups:

| depth | group | triangles | refines to |
|---:|---:|---:|---|
| 0 | 0 + 1 | 2,675 | — |
| 1 | 2 | 1,336 | 0 + 1 |
| 2 | 3 | 668 | 2 |
| 3 | 4 | 333 | 3 |
| 4 | 5 | 163 | 4 |
| 5 | 6 | 79 | 5 |

The root forest therefore selects a complete-asset level; it does not expose
legal spatial mixed cuts whose regions can be independently refined. A future
quality-constrained cost controller must first construct or import a hierarchy
with disjoint spatial refinement groups and explicit crack-free boundaries.
Until that prerequisite exists, a mixed-cut claim would be unsupported.

## Reproduction artifacts

The raw files remain in the ignored `out/` tree:

- `out/armchair-official-clod-20261204/hierarchy.json`
- `out/armchair-official-clod-20261204/normal_parity_hardware.json`
- `out/armchair-official-clod-20261204/level-1.ply`
- `out/armchair-official-clod-20261204/selector_meshopt_fair.ply`

| artifact | SHA-256 |
|---|---|
| instrumented `nanite.cpp` | `61b8a0b7dd18393af8624c8c4d6dd96c632107a9ab239bb349215628f99e8545` |
| instrumented Linux demo | `b924cb893f1fa944af4f8c267c081d996305670dc26ed4fb61f285fc892ad11e` |
| exported hierarchy | `bcbf23eb26dcfef596d095ad222e36f37adec8f7e04381df98f4e7599d025c2c` |
| normal-parity hardware receipt | `0d1e3deaea3ba0aab012d4347a76e7a542063832f43da5be82482aeb17ff41c3` |

## Gate status

The exporter and graph-audit prerequisites are now satisfied. The active
candidate is still unvalidated: the next experiment must use a spatially
partitioned hierarchy (the pinned asset's graph is a complete-asset chain),
then attach measured worst-view quality and complete cost to each admissible
refinement and compare against the fair meshoptimizer control. If no cut
clears the quality floor while reducing complete cost, this line closes as a
negative result.
