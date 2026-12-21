# Coarse-budget Monkey endpoint stages after pillow repair (exploratory), 2026-12-31

**Decision.** Repairing the degenerate two-face pillow present in 43 of 132
meshoptimizer snapshots (removing the two reversed-orientation duplicate
faces) makes the entire Monkey grid from 7,872 down to 3,942 faces valid
(132/132 snapshots pass the boundary audit; 131/131 consecutive transitions
are eligible with peak <=128 and valid patch disks). On six clean coarse stage
pairs between 7,240 and 4,332 fine faces, the in-view exact-budget selection
still beats the same-face repaired stock snapshot on strict SSE in 41/48
cells, but the gain is small: mean SSE change is -1.05% to -3.46% per stage
with the plain linear cost and -0.88% to -2.46% with the relative geometric
penalty; the <=95% SSE threshold is met in only 7/48 cells. The large headroom
observed on the 50-100% budget grid does not carry into the coarse LOD regime.

## Pillow repair and grid validity

For each snapshot at targets `7872 - 30*i` (`i = 0..131`), any sorted vertex
triple that occurs twice is a pair of opposite-orientation triangles forming a
degenerate closed pillow. Removing both faces leaves a mesh with the same
boundary set (168 directed edges), exact remaining face count, and no other
defect. Counts: 132 snapshots, 43 with one pillow each (86 faces removed),
132/132 valid after repair. Consecutive valid pairs were
131/131 eligible. Clean stages (all operation savings positive, no
reversed-winding reuse, peak <=128, disks valid) number 46 among pairs up to
three grid levels apart.

## Six coarse stage results (8 diagonal views each)

| Fine -> coarse faces | Target faces | Ops | Linear: mean SSE change | Linear: SSE wins / <=95% / all checks | Relative: mean SSE change | Relative: SSE wins / <=95% / all checks |
|---|---:|---:|---:|---|---:|---|
| 7,240 -> 7,150 | 7,196 | 42 | -2.38% | 6 / 1 / 2 | -1.62% | 5 / 0 / 2 |
| 6,610 -> 6,580 | 6,596 | 15 | -1.18% | 6 / 0 / 0 | -0.88% | 5 / 0 / 0 |
| 6,012 -> 5,982 | 5,996 | 15 | -1.05% | 6 / 0 / 0 | -0.97% | 5 / 0 / 0 |
| 5,532 -> 5,442 | 5,488 | 45 | -2.78% | 7 / 3 / 4 | -2.11% | 7 / 1 / 4 |
| 4,812 -> 4,782 | 4,798 | 15 | -3.46% | 8 / 2 / 5 | -2.10% | 7 / 2 / 6 |
| 4,332 -> 4,272 | 4,302 | 29 | -2.97% | 8 / 1 / 8 | -2.46% | 8 / 1 / 8 |
| **Total (48 cells)** | | | | **41 / 7 / 19** | | **37 / 4 / 20** |

All checks are strict SSE, SSIM, gray LDR-FLIP, XOR, continuous distance and
continuous normal against the same-face stock mesh. SSIM passes 44/48 (linear)
and 39/48 (relative); FLIP 32/48 both; XOR 48/48 both; continuous distance
25/48 and 28/48; normal 32/48 and 40/48. For three of six stages the stock
mesh at the exact target face count required generating the snapshot two faces
higher (one pillow) and removing its pillow (`stockExtraFaces = 2`); the other
three were valid directly.

## Scope and limits

Exploratory development measurement on the single Monkey fixture at coarse
budgets (about 27-46% of source faces), using the pinned meshoptimizer v1.3
helper, pillow repair, and the frozen 48x48 four-sample rasterizer and
deterministic three-point surface quadrature. The selected relative-penalty
weights (5, 0.5) come from the earlier Monkey scans; no tuning was performed on
these coarse stages. No uncertainty interval, hardware timing, held-out asset,
or novelty claim. Receipt: `out/endpoint-coarse-stages-20261231.json`
(create-only, 196.5 s). Reproduction from the repository root:

```powershell
python -I tools/mmtrain/probe_endpoint_coarse_stage_selection.py
```
