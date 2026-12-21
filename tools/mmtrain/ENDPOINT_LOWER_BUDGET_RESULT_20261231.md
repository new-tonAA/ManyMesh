# Lower-budget exchange-lattice feasibility probe, 2026-12-31

**Decision.** The commuting-exchange decomposition extends to 25% face counts
structurally on torus and rounded_cube (17 valid snapshots each; all 16
consecutive transitions eligible; max patch side 13 and 16 faces), but on the
Monkey fixture it stops at 7,362 faces (46.8% of source). A band of
meshoptimizer v1.3 `LockBorder` snapshots at targets 7,332-5,952 faces
fails the audit with duplicate faces (with one valid snapshot at 6,132 faces
inside the band), and every tested bridge from the valid
snapshot at 7,362 faces to the next valid snapshots below has three non-disk
patches. The 2026-12-28/31 in-view selection evidence therefore covers only
the upper budget half on the primary fixture; practical coarse LOD budgets are
not reachable by this decomposition without a different simplification path or
exchange construction.

## Monkey grid (step 30 faces, 132 targets from 7,872 down to 3,942)

- 89 of 132 snapshots pass the exact-quota and source-boundary audit; 43 fail
  with duplicate faces. The invalid snapshots span targets 7,332 down to 5,952
  faces (indices 18-57, 59-60 and 64), with one valid snapshot at 6,132 faces
  inside the band.
- Valid contiguous runs and their transitions (peak <= 128 and all patch disks
  valid required for eligibility):
  - indices 0-17 (7,872 -> 7,362 faces): 17/17 transitions eligible, max peak
    28;
  - indices 61-63 (6,042 -> 5,982 faces): 2/2 eligible, max peak 8;
  - indices 65-131 (5,922 -> 3,942 faces): 66/66 eligible, max peak 25.
- Bridging the two runs fails: all pairs from index 17 (7,362 faces) to valid
  snapshots below (6,132, 6,042, 6,012, 5,982, ...) have 3 non-disk patches
  (peak 65-101, failed disks 3), so no legal stage crosses the duplicate band.

## Torus and rounded_cube grids (step 18 faces)

| Asset | Top faces | Bottom faces | Valid / 17 | Eligible transitions | Max peak |
|---|---:|---:|---:|---:|---:|
| torus | 576 | 288 (25% of 1,152) | 17 | 16/16 | 13 |
| rounded_cube | 624 | 336 (28% of 1,200) | 17 | 16/16 | 16 |

Both grids are valid and eligible at every consecutive transition; no
duplicate-face snapshots occur in this range.

## Scope and limits

Structural feasibility probe only: no image or surface metrics were evaluated
at these newly generated lower levels. The result is specific to the pinned
meshoptimizer v1.3 position-only `LockBorder` helper and the frozen grid
steps; other simplification paths or helper modes could behave differently and
were not tested. No candidate or novelty claim. Receipt:
`out/endpoint-lower-budget-20261231.json` (create-only, 7.7 s). Reproduction
from the repository root:

```powershell
python -I tools/mmtrain/probe_endpoint_lower_budget.py
```
