# Wild-mesh simplification baseline result (2026-12-17)

## Decision

The third-party implementation of Liu et al. (SIGGRAPH Asia 2025) is a much
stronger image-quality baseline than the current ManyMesh simplifier and
preserve-border QEM on this exposed development set. It does **not** dominate
meshoptimizer: it has a small, repeatable LDR-FLIP advantage, while PSNR and
silhouette/coverage differences are uncertain and SSIM favors meshoptimizer at
1024 px. This is a baseline diagnosis, not a ManyMesh method or a novelty
result.

Strict eligibility left 8 of 14 assets. All scored outputs use the same
normalized full-source reference, 12 frozen orthographic views, flat-normal
grayscale geometry-only rendering, four box samples per pixel, and exact
ManyMesh realized face budgets. Views were aggregated within each asset before
paired bootstrap over assets (10,000 draws, seed 20261217). Positive deltas
below mean Wild Mesh minus comparator: higher PSNR/SSIM is better; lower
FLIP/XOR/coverage error is better. Parentheses contain the paired 95% bootstrap
interval. Full per-view data and hashes are in the
[machine-readable receipt](wild_mesh_baseline_result_20261217.json).

## Strictly eligible set (n = 8)

| Asset | Faces | CPU ms | Eligible |
| --- | ---: | ---: | :---: |
| carved_wooden_elephant | 1,376 | 554.45 | yes |
| ceramic_vase_01 | 5,144 | 1,085.55 | yes |
| ceramic_vase_02 | 5,562 | 1,180.90 | yes |
| ceramic_vase_03 | 5,568 | 1,225.96 | yes |
| cross_pein_hammer | 1,060 | 493.95 | yes |
| crowbar_01 | 1,148 | 502.05 | yes |
| sweet_potato | 1,020 | 588.06 | yes |
| wooden_cutting_board | 1,744 | 719.57 | yes |

The other six are excluded from quality rankings: `Drill_01` has 16
nonmanifold edges and misses the target by one face; `croissant` has one
nonmanifold edge and misses by one; `brass_vase_03`, `brass_vase_04`,
`bronze_ray_statue`, and `ceramic_vase_04` violate the frozen boundary contract
(two of these also miss the target by one face). Overall, 9/14 achieved exact
face count, but only the eight listed assets passed the full eligibility gate.
The exclusion is a compatibility/budget failure, not a quality loss.

## Results at 512 px

| Comparator | Metric | Mean delta (95% paired asset CI) | Wild Mesh wins |
| --- | --- | ---: | ---: |
| Current ManyMesh | PSNR (dB) | +9.563 (+5.374, +15.058) | 8/8 |
|  | SSIM | +0.01004 (+0.00423, +0.01694) | 8/8 |
|  | LDR-FLIP | -0.00616 (-0.01027, -0.00271) | 8/8 |
|  | Silhouette XOR | -0.000880 (-0.001372, -0.000453) | 8/8 |
|  | Coverage MAE | -0.000881 (-0.001366, -0.000458) | 8/8 |
| Preserve-border QEM | PSNR (dB) | +4.540 (+1.283, +8.823) | 8/8 |
|  | SSIM | +0.00644 (+0.00283, +0.01062) | 8/8 |
|  | LDR-FLIP | -0.00291 (-0.00481, -0.00140) | 8/8 |
|  | Silhouette XOR | +0.000019 (-0.000081, +0.000159) | 5/8 |
|  | Coverage MAE | +0.000011 (-0.000096, +0.000157) | 6/8 |
| meshoptimizer LockBorder | PSNR (dB) | +0.724 (-0.790, +2.378) | 5/8 |
|  | SSIM | -0.000586 (-0.001722, +0.000308) | 5/8 |
|  | LDR-FLIP | -0.000843 (-0.001623, -0.000045) | 7/8 |
|  | Silhouette XOR | +0.000043 (-0.000022, +0.000126) | 4/8 |
|  | Coverage MAE | +0.000043 (-0.000024, +0.000121) | 4/8 |

Against meshoptimizer, PSNR and SSIM do not support a reliable advantage at
512 px. FLIP favors Wild Mesh by a small amount; silhouette XOR and coverage
MAE are directionally worse on average, but their intervals include zero.
At 1024 px, SSIM instead favors meshoptimizer (Wild Mesh delta -0.000905,
95% CI -0.001825 to -0.000125). At 256 and 1024 px, the PSNR intervals also
cross zero. Wild Mesh's FLIP interval remains slightly favorable at all three
resolutions. The receipt has exact aggregates for all metrics and resolutions.

## Cost, software, and test status

The asset-build timing includes OBJ parsing, virtual-edge setup, and
simplification, but excludes Node startup. Across all 14 assets it ranged from
469 ms to 1,397 ms (median 638 ms); on eligible assets it ranged from 494 ms to
1,226 ms (median 654 ms). This is offline CPU preprocessing, not rendering or
frame time. CPU model details were not captured, so these times are only a
within-run record, not a hardware-independent cost claim. No GPU or mobile
timing was measured.

The pinned checkout was `3b9195cb75cf32014bf7a0ff0b1e42f94ecc5fe9` under its
MIT license. The focused simplification test suite passed again in WSL Ubuntu:
8 files and 51 tests. The broader third-party suite had 3 failures among 458
tests (two 5-second timeouts and one texture-worker progress assertion); it is
not represented as fully passing. This is third-party test coverage, not a
ManyMesh C++ test result.

The 14 assets are exposed development assets, not a held-out confirmation set.
The package is an agent-engineered third-party implementation, not Liu et al.'s
author reference implementation. This run tests geometry only, with flat
grayscale normals. It does not test textured appearance, shared cluster-DAG
cuts, locked ManyMesh cluster boundaries, temporal stability, subjective
preference, or real-time rendering. Its handling of wild inputs is relevant
prior art; this result does not establish that its implementation reproduces
the paper's method.

## Follow-up implementation-conformance audit

The eight strictly eligible assets all entered the port's simplifier as one
physical connected component and generated zero virtual edges. Therefore this
quality screen did not exercise the paper's triangle-distance virtual-edge
construction for joining disconnected components. The radius heuristic is
present in the port, but it had no effect on the eight ranked outputs. The
source receipt reports `componentCount: 1` and `generatedVirtualEdges: 0` for
each of them.

Across all 14 receipt entries, four inputs generated virtual edges:
`Drill_01` (2,261 edges, 22 components), `brass_vase_04` (293, 2),
`bronze_ray_statue` (29, 3), and `ceramic_vase_04` (944, 2). None passed the
strict gate. `brass_vase_04` reached its exact 1,380-face target but changed
the boundary; `Drill_01` had 16 non-manifold edges, changed the boundary, and
missed the target by one; the other two changed the boundary and missed by one.
Thus the screen has **0/4 strict-eligible virtual-edge outputs**, while all
eight ranked outputs have zero virtual edges. The reported image-quality
ranking cannot be used as evidence for or against the paper's defining
multi-component operation. These are outcomes for this community port and
asset/budget configuration, not the authors' method.

The inspected code does implement the paper's broad quadric pattern: accumulated
plane quadrics are combined across collapses, while a boundary area quadric is
computed for each candidate rather than accumulated into the vertex state.
The port also adds sliver-collapse rejection with its own scale-invariant
threshold. The published score does not isolate how much that extra guard
changes the collapse history. See the pinned
[candidate and area-quadric code](https://github.com/illusioneering/textured-mesh-simplification/blob/3b9195cb75cf32014bf7a0ff0b1e42f94ecc5fe9/src/simplification/simplifier.ts),
[quadric accumulation code](https://github.com/illusioneering/textured-mesh-simplification/blob/3b9195cb75cf32014bf7a0ff0b1e42f94ecc5fe9/src/simplification/mesh.ts),
and [port-specific adaptations](https://github.com/illusioneering/textured-mesh-simplification/blob/3b9195cb75cf32014bf7a0ff0b1e42f94ecc5fe9/README.md).

The author publication page inspected for this audit links the paper and
publisher but lists no source-code artifact; the paper PDF likewise contains
no code link. This is a bounded public-source check, not proof that no private
or unindexed implementation exists. Treat the current result as a comparison
against this identified third-party configuration, not as a reproduction of
the complete 2025 method or evidence about its defining virtual-edge mechanism.

## Reproduction and hashes

See the [frozen protocol](WILD_MESH_BASELINE_PROTOCOL_20261217.md) and the
checked-in [raw receipt](wild_mesh_baseline_result_20261217.json). The screen
used the scripts [build_wild_mesh_baseline_batch.py](build_wild_mesh_baseline_batch.py),
[run_wild_mesh_baseline.ts](run_wild_mesh_baseline.ts), and
[score_wild_mesh_baseline.py](score_wild_mesh_baseline.py). The JSON records
SHA-256 hashes for the source screen, ManyMesh geometry report, reference
renderer, protocol, scripts, per-asset source/reference/output meshes, and the
baseline checkout receipt. Recreate the third-party checkout at the pinned
revision and install its lockfile dependencies before invoking the batch
runner; output paths and required input report paths are documented in the
protocol and script help.

## Research consequence

Do not continue generic experiments that only improve over current ManyMesh or
QEM. Any candidate must be compared against both meshoptimizer and a
paper-faithful or author-validated implementation of this 2025 method, under
the same exact face and topology/boundary constraints. The open research gap
remains whether a genuinely distinct cluster-DAG operation can satisfy those
constraints and create a repeatable quality-cost Pareto improvement. This
screen provides no evidence that such an operation has been found.
