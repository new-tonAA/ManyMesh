# View-Sphere Image-L2 Exchange: Monkey rank and selection result, 2026-12-24

**Decision.** The VSIE metric passed its pre-registered rank gate on the
exposed Monkey trace, but the exact-budget exchange selection built from it
does not clear the development quality gate (1/5 budgets pass). Record the
metric as a positive development signal and the selection as not advanced.
Do not tune quadrature directions, grid size, weights, or thresholds after
observing these results.

## What was tested

The [candidate card](VIEW_SPHERE_IMAGE_L2_EXCHANGE_CANDIDATE_CARD_20261224.md)
defines a patch image function `I_P(v,u)` under orthographic
flat-headlight shading and the full view-sphere image-L2 energy

```text
E_VSIE(a,b) = (1 / 4 pi) integral_{S^2}
              integral_{R^2} (I_a(v,u) - I_b(v,u))^2 du dv.
```

The prototype approximates the integral with 32 fixed Fibonacci directions,
16x16 local patch rasters, a patch z-buffer, the frozen 32/255 +
223/255*|n.v| shading, and projected bounding-box area weighting. The
maximum absolute cosine between any quadrature direction and the eight
archived scoring directions was 0.9647; no scoring view was used in the
cost.

## Rank gate: passed

Spearman correlation is against the archived linear eight-oblique-view
diagonal SSE coefficients. The frozen gate required mean `> 0.35`,
beating archived `D` on at least 4/5 budgets, and beating archived
`XYZ` on at least 3/5 budgets.

| Budget key | Target faces | VSIE | D | N | XYZ |
|---:|---:|---:|---:|---:|---:|
| 1 | 15,252 | 0.4826 | 0.3848 | 0.2549 | 0.3955 |
| 3 | 14,268 | 0.4684 | 0.2687 | 0.2867 | 0.3963 |
| 6 | 12,792 | 0.3984 | 0.2397 | 0.0704 | 0.2569 |
| 9 | 11,316 | 0.3048 | 0.1024 | -0.0746 | 0.1247 |
| 13 | 9,348 | 0.4732 | 0.0613 | 0.0460 | 0.1823 |
| mean | | **0.4255** | 0.2114 | 0.1167 | 0.2712 |

VSIE beat `D` on **5/5** budgets and `XYZ` on **5/5**
budgets. Cost construction took 11.08 s on the 1,709 groups, within the
frozen 60 s limit. The pass opens a development prototype; it does not
establish a method.

## Development selection/scoring: not advanced

The same VSIE costs were scaled to integers and passed to the exact 0-1
knapsack at each target. Every selected mesh hit the exact face count and
passed the directed-boundary/topology audit. The eight archived oblique
scoring views and 20,000-sample bidirectional surface statistics were then
measured; stock values came from the frozen quality receipt.

| Target faces | Pooled SSE vs stock | Strict wins | Failed checks | Pass |
|---:|---:|---:|---|---|
| 15,252 | -67.06% | 7/8 | none | **pass** |
| 14,268 | -34.41% | 8/8 | sampled distance | fail |
| 12,792 | -1.23% | 4/8 | SSE, wins, sampled distance | fail |
| 11,316 | -12.84% | 6/8 | sampled normal | fail |
| 9,348 | -7.48% | 3/8 | wins, XOR | fail |

The image-quality signal is large and consistent, but the full predeclared
gate fails at four budgets, generally by small sampled surface/normal margins
or one extra silhouette-XOR pixel. For context, the archived development
selectors passed 1/5 (D), 0/5 (N), and 0/5 (XYZ) budgets. VSIE therefore
improves the image ranking over the prior view-independent costs but does not
by itself produce a method that clears the full surface/silhouette contract.

## Why this may still matter

Unlike the closed 2026-12-23 analytic view-sphere kernel, which used only
normal dot products and lost the previous rank test, VSIE includes projected
spatial extent, overlap, and flat shading. Its mean Spearman 0.4255 is the
strongest view-independent patch-cost rank result in the repository so far.
The unresolved mechanism question is whether a **VSIE-guided local
simplifier** (rather than selecting between stock-snapshot exchange groups)
or a **context-/surface-certified VSIE solver** can retain this image signal
while satisfying the surface and silhouette contract. A second fixture is
still required before any transfer claim.

## Artifacts and reproduction

- Candidate card:
  [VIEW_SPHERE_IMAGE_L2_EXCHANGE_CANDIDATE_CARD_20261224.md](VIEW_SPHERE_IMAGE_L2_EXCHANGE_CANDIDATE_CARD_20261224.md)
- Rank probe:
  [probe_view_sphere_image_l2_exchange.py](probe_view_sphere_image_l2_exchange.py)
- Selection/scoring probe:
  [probe_view_sphere_image_l2_selection.py](probe_view_sphere_image_l2_selection.py)
- Receipts:
  `out/view-sphere-image-l2-exchange-20261224.json` and
  `out/view-sphere-image-l2-selection-20261224.json` (create-only).

Reproduce from the repository root:

```powershell
python -I tools/mmtrain/probe_view_sphere_image_l2_exchange.py
python -I tools/mmtrain/probe_view_sphere_image_l2_selection.py
```

No production C++, held-out asset, hardware timing, or novelty claim follows.
The overall SIGGRAPH method goal remains open.

## Second-asset replication (2026-12-24)

A fixed replication run on the exposed torus and rounded_cube endpoint stages
(the same VSIE 32-direction/16-grid settings and eight archived diagonal
views) produced:

| Asset stage | Groups | VSIE Spearman | D | N |
|---|---:|---:|---:|---:|
| torus 0-12 | 23 | 0.4335 | 0.4894 | 0.4978 |
| torus 12-16 | 61 | 0.5367 | 0.4594 | -0.0175 |
| rounded_cube 0-6 | 23 | 0.7748 | 0.2422 | 0.3442 |
| rounded_cube 6-7 | 18 | -0.3934 | 0.3830 | 0.3986 |
| rounded_cube 7-16 | 71 | 0.8416 | 0.7562 | -0.0665 |
| mean | 196 | 0.4387 | 0.4698 | 0.3187 |

VSIE beat both D and N on 3/5 stages, below the predeclared 4/5 replication
criterion. The 18-group rounded_cube 6-7 stage is strongly negative; the
larger rounded_cube 7-16 and 0-6 stages are strongly positive. Because the
fixed gate failed, the VSIE metric lead is closed as a general selection
metric; do not tune directions, grid, or weights to rescue it. The partial
large-stage signal is retained as a diagnostic for a future, materially
different formulation only.

Receipt: `out/vsie-second-asset-rank-20261224.json` (create-only,
27.73 s).
