# Frozen static selector on position-welded PolyHaven assets, 2026-12-22

**Decision.** After exact-position welding of split source vertices, four
PolyHaven CC0 assets passed the endpoint audit and were tested with the frozen
static rule (12 fixed icosahedral rendered directions plus relative normal
penalty 0.01, no asset-specific tuning) on the Monkey-pattern stage path
(indices 0-2-4-8-11-15, snapshot step the largest even integer not exceeding
F/32). `ceramic_vase_01` (10,296 faces) has no eligible exchange stage (part
peaks 208-421, failed disks 1-5). On croissant (1,990 faces), sweet_potato
(2,042) and carved_wooden_elephant (2,752; three pillows repaired), all five
stages per asset were eligible (41-105 merged operations). Across 120 cells
the rule gives 86 strict SSE wins, 72 at <=95% SSE, SSIM 75, FLIP 84, XOR 90,
surface distance 56, surface normal 72 and 14 all-check cells. Transfer is
real but partial and asset/stage dependent, as on Lucy, torus and rounded_cube.

## Per-asset summary (40 cells each, 5 stages)

| Asset | Source faces | Pillows | Strict SSE | <=95% SSE | SSIM | FLIP | XOR | Distance | Normal | All checks | All-check views per stage (0-2, 2-4, 4-8, 8-11, 11-15) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| croissant | 1,990 | 0 | 32 | 25 | 29 | 28 | 26 | 24 | 24 | 6 | 0, 5, 0, 0, 1 |
| sweet_potato | 2,042 | 0 | 28 | 24 | 26 | 24 | 28 | 24 | 32 | 8 | 0, 3, 5, 0, 0 |
| carved_wooden_elephant | 2,752 | 3 | 26 | 23 | 20 | 32 | 36 | 8 | 16 | 0 | 0, 0, 0, 0, 0 |
| **Total** | | | **86** | **72** | **75** | **84** | **90** | **56** | **72** | **14** | |

`ceramic_vase_01` (10,296 faces): stages 0-2, 2-4, 4-8, 8-11 and 11-15 all
ineligible with peaks 374, 421, 308, 208 and 333 faces and failed-disk counts
1, 1, 3, 1 and 5; no selection was scored. Both sampled and continuous surface
statistics had to hold for distance and normal checks. Target savings were the
exact subset sums nearest half the stage total with an even, valid same-face
stock snapshot (all five stages of the three scored assets used the direct
stock at the target count).

## Interpretation

- Across five independent assets now (Monkey, Lucy, torus, rounded_cube, and
  these three welded PolyHaven meshes), the frozen static exchange selector
  frequently beats same-face meshopt on strict SSE (86/120 here, 27/40 on Lucy,
  48/64 on torus/rounded_cube with matched stages) but rarely clears every
  image and geometry check at once (14/120 here, 14/40 on Lucy, 16/64 on
  torus/rounded_cube). Best transfers remain upper-budget stages: Lucy 1-3
  (7/8) and 3-5 (6/8), croissant 2-4 (5/8), sweet_potato 4-8 (5/8).
- The limiting checks are surface distance and normal (56 and 72 of 120), plus
  SSIM or XOR on some stages; exchange eligibility itself can fail on a smooth
  closed asset (ceramic_vase_01) when forced components exceed 128 faces or
  patches are not disks.
- The candidate remains not cleared; a transferable constraint-aware selector,
  held-out licensed confirmation, strong baselines and hardware costs remain
  required.

## Scope and limits

Position-welded geometry only (attribute seams merged by exact position;
textures, normals and UVs are not carried); 48x48 four-sample CPU rasterizer;
eight oblique views; both surface metric definitions required; deterministic
three-point quadrature; no hardware timing, complete-frame cost, independent
licensed confirmation, or novelty claim. Receipts (create-only):

- `out/endpoint-welded-croissant_sweet_potato_carved_wooden_elephant-20261222.json`
  (169.2 s);
- `out/endpoint-welded-ceramic_vase_01-20261222.json` (1.6 s).

Reproduction from the repository root:

```powershell
python -I tools/mmtrain/probe_endpoint_welded_asset_selection.py ceramic_vase_01
python -I tools/mmtrain/probe_endpoint_welded_asset_selection.py croissant sweet_potato carved_wooden_elephant
```
