# Continuous-surface diagnostic of view-dependent endpoint selections, 2026-12-30

**Decision.** The sampled surface-metric regressions reported for the 2026-12-28
in-view selections are not merely sampling noise. Under the deterministic
continuous-triangle quadrature of the earlier
[surface protocol](ENDPOINT_SURFACE_PROTOCOL_20261221.md), the selected meshes
beat the same-face stock snapshot on surface distance in 12 of 40 cells and on
normal agreement in 6 of 40 (both 0/40), versus 17/40 and 21/40 under the
sampled statistics. Selected and sampled signs disagree in 19/40 distance and
27/40 normal cells. Constraint-preserving selection remains required. This is
a post-hoc diagnostic; no gate or candidate changes.

## Per-budget summary

Continuous quadrature means over changed faces (three barycentric samples per
face at permutations of 2/3, 1/6, 1/6; area-weighted directed means, symmetric
average), compared with the same-face stock snapshot at the same face count.

| Faces | Stock distance | Selected mean distance | Distance passes | Stock normal | Selected mean normal | Normal passes |
|---:|---:|---:|---:|---:|---:|---:|
| 15,252 | 3.70e-6 | 3.60e-6 | 4/8 | 0.999981 | 0.999971 | 0/8 |
| 14,268 | 1.13e-5 | 1.13e-5 | 4/8 | 0.999933 | 0.999929 | 0/8 |
| 12,792 | 2.63e-5 | 2.73e-5 | 0/8 | 0.999871 | 0.999861 | 4/8 |
| 11,316 | 4.89e-5 | 5.23e-5 | 0/8 | 0.999753 | 0.999746 | 1/8 |
| 9,348 | 1.16e-4 | 1.18e-4 | 4/8 | 0.999388 | 0.999357 | 1/8 |
| **Total** | | | **12/40** | | | **6/40** |

Mean selected distance exceeds stock at 12,792, 11,316 and 9,348 faces, and
mean selected normal agreement is below stock at every budget. The continuous
and sampled checks disagree on sign in roughly half the cells, so single-cell
sampled surface signs should not be over-interpreted; the aggregate direction
is consistent across both diagnostics.

## Scope and receipt

Post-hoc diagnostic on the same frozen Monkey fixture and 40 selected meshes
of `endpoint-view-dependent-selection-20261228.json`; the three-point
quadrature is a deterministic estimate, not a surface integral or a bound. No
novelty, hardware or confirmation claim. Receipt:
`out/endpoint-view-dependent-surface-20261230.json` (create-only, 48.5 s).
Reproduction from the repository root:

```powershell
python -I tools/mmtrain/audit_view_dependent_surface.py
```
