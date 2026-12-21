# View-dependent exact-budget endpoint selection: measurement result, 2026-12-28

**Decision.** In-view exact-budget selection is a strong image-quality proxy
for a runtime view-dependent selector on the frozen trace: it beats the
same-face stock snapshot in all 40 (budget, view) cells on SSE (by 14.1–100%),
SSIM, gray LDR-FLIP and XOR, and all 40 meshes are exact-face and
boundary-eligible. It is not a deployable method: sampled mean surface
distance is no worse in only 17/40 cells and normal agreement in 21/40 (all
six checks pass in 9/40), and the per-operation terms are not stable under
small view rotations (a 1–5 degree rotation can flip a +143% SSE regression).
The mechanism is recorded as an open lead with an explicit deployment gap; no
method or novelty gate passes.

## In-view selection versus same-face stock

Each budget has eight diagonal views. The selector sees each view's own exact
per-operation additive SSE term (oracle proxy). Change is the selected mesh's
SSE relative to the same-face stock snapshot in that view.

| Faces | Mean SSE change | Min | Max | Strict SSE wins | <=95% SSE | SSIM / FLIP / XOR no worse | Distance / normal no worse | All checks |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 15,252 | −99.5% | −100.0% | −98.5% | 8/8 | 8/8 | 8 / 8 / 8 | 1 / 7 | 1/8 |
| 14,268 | −53.9% | −91.9% | −16.0% | 8/8 | 8/8 | 8 / 8 / 8 | 3 / 8 | 3/8 |
| 12,792 | −48.5% | −87.2% | −14.1% | 8/8 | 8/8 | 8 / 8 / 8 | 2 / 1 | 0/8 |
| 11,316 | −38.7% | −77.5% | −20.9% | 8/8 | 8/8 | 8 / 8 / 8 | 3 / 0 | 0/8 |
| 9,348 | −41.2% | −53.8% | −26.9% | 8/8 | 8/8 | 8 / 8 / 8 | 8 / 5 | 5/8 |
| **All** | — | — | — | **40/40** | **40/40** | **40 / 40 / 40** | **17 / 21** | **9/40** |

All 40 selected meshes reached the exact target face count and passed
`base.audit(sorted(mesh), pos) == rim`. The image metrics improve in every cell
(selected SSIM and FLIP were computed with the same frozen code against the
source reference). Sampled surface distance fails most often at 12,792 and
11,316 faces, and normal agreement fails on all eight views at 11,316 faces;
the absolute regressions are small (distance increments on the order of
1e-5, normal-dot decrements on the order of 1e-3) but the checks are strict.

## Directional stability of per-operation terms

Rotating the viewing direction by 1, 3 or 5 degrees while keeping the view's
projection box fixed changes the per-operation ranking substantially. Rank
correlation between original and rotated linear terms ranged from 0.194 to
0.871 across the 24 tested cells (budgets 6 and 13, views 0–3). Selecting with
the rotated costs and scoring at the unrotated view produced SSE changes from
−56.3% to +143.5% at budget 6 (budget 13 stayed negative, −33.3% to −9.4%).
In particular budget 6 view 1 regressed by +137.7% (Spearman 0.295) at a
1-degree rotation. A coarse precomputed direction table is therefore not a
safe deployment path on this trace and raster scale; a deployable version
would need to evaluate per-exchange current-view terms at (or very near) the
current camera, or a smooth analytic approximation with an error bound.

## Scope, limits and open question

One exposed Monkey fixture, budgets between 7,872 and 15,744 faces, 48×48
four-sample gray headlight CPU rasterization, eight diagonal directions,
20,000-sample-per-direction surface statistics (seed 20261221). There is no
asset replication, uncertainty interval, hardware timing, or held-out data.
View-dependent selective refinement (Hoppe 1997) and image-driven
simplification (Lindstrom and Turk 2000) are close prior art for the
components; the exact-budget knapsack over commuting exchanges and any
legality/optimality guarantee remain to be reviewed at source level before any
novelty claim.

Receipt: `out/endpoint-view-dependent-selection-20261228.json` (create-only,
38.68 s, peak Python working set 234,496,000 bytes; Python 3.12.3, NumPy
2.5.4, SciPy 1.15.3 with its NumPy-range warning, scikit-image 0.25.2).
Reproduction from the repository root:

```powershell
python -I tools/mmtrain/measure_endpoint_view_dependent_selection.py
```

**Open.** Can per-exchange current-view rendered error be computed or
compressed with a bounded runtime budget (exact GPU evaluation or bounded-error
spherical model), and can the exact knapsack be additionally constrained so
sampled surface distance and normal agreement do not regress? Both must be
demonstrated before any candidate is pre-registered, with the strongest
view-dependent and image-driven baselines.
