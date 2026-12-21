# View-independent geometric selection on the endpoint trace, 2026-12-26

**Decision.** No pre-registered view-independent geometric selector advances:
the best, symmetric surface distance (D), passes the frozen full gate at one
of five budgets (9,348 faces). Uniform, area-change, normal-disagreement and
combined selectors pass zero. Close this view-independent selection
configuration on the frozen Monkey trace. The representation and the
diagonal-view oracle remain development fixtures, not a method.

## Prerequisites and replay identity

The [pre-registered protocol](ENDPOINT_GEOMETRIC_SELECTION_PROTOCOL_20261226.md)
was written before the run. The script verified the packed stream binary and
script hashes, rebuilt the five task groups from the decoded events, and
recomputed every archived quantity it reused:

- recomputed XYZ-additive per-operation costs and their 0-1 knapsack choices
  equal the archived `endpoint-quality-20261221.json` values exactly at all
  five budgets (`fitSeconds` 3.69 s);
- recomputed eight diagonal-view stock metrics equal the archived quality
  receipt's `stock.views[3:]` exactly;
- the recomputed diagonal additive per-operation terms and choice equal the
  archived bucket-elimination receipt's additive arm exactly;
- all 25 selected meshes (5 budgets × 5 selectors) reached the exact target
  face count and passed `base.audit(sorted(mesh), pos) == rim`, so every arm
  entered scoring.

All operations and the implemented distances were checked against analytic
point-triangle cases before the run. The frozen truncation of the selector costs
to integer units of `max/10^12` per task group is recorded in the protocol.

## Transfer results

Pooled eight-direction SSE in integer four-sample sums; the percentage is
relative to the same-face stock snapshot `levels[k]`. Strict wins count the
eight directions with lower SSE than stock. A budget passes only when all seven
frozen checks hold (pooled SSE ≤ 95% stock, ≥ 6 strict wins, SSIM ≥, gray FLIP
≤, XOR ≤, sampled distance ≤, sampled normal agreement ≥ stock).

| Faces | Stock SSE | D | N | A | C | U |
|---:|---:|---:|---:|---:|---:|---:|
| 15,252 | 18,915 | 15,640 (−17.3%) | 11,503 (−39.2%) | 16,434 (−13.1%) | 11,503 (−39.2%) | 21,848 (+15.5%) |
| 14,268 | 62,666 | 56,335 (−10.1%) | 46,595 (−25.6%) | 45,759 (−27.0%) | 46,409 (−25.9%) | 80,829 (+29.0%) |
| 12,792 | 133,621 | 134,637 (+0.8%) | 145,263 (+8.7%) | 137,002 (+2.5%) | 144,805 (+8.4%) | 166,536 (+24.6%) |
| 11,316 | 293,771 | 258,074 (−12.2%) | 263,604 (−10.3%) | 264,361 (−10.0%) | 263,473 (−10.3%) | 318,155 (+8.3%) |
| 9,348 | 633,610 | 552,520 (−12.8%) | 666,636 (+5.2%) | 615,389 (−2.9%) | 617,752 (−2.5%) | 729,401 (+15.1%) |

| Faces | D wins / pass | N wins / pass | A wins / pass | C wins / pass | U wins / pass | Passed selectors |
|---:|---|---|---|---|---|---:|
| 15,252 | 6 / no | 4 / no | 5 / no | 4 / no | 3 / no | 0 |
| 14,268 | 7 / no | 5 / no | 7 / no | 6 / no | 4 / no | 0 |
| 12,792 | 4 / no | 2 / no | 2 / no | 2 / no | 3 / no | 0 |
| 11,316 | 6 / no | 6 / no | 6 / no | 6 / no | 3 / no | 0 |
| 9,348 | 6 / **yes** | 3 / no | 4 / no | 4 / no | 1 / no | 1 |

**D pass count: 1/5. N, A, C, U: 0/5.** The frozen advance condition (≥ 4/5)
fails.

## Why each budget fails

- **15,252:** D and N clear SSE, SSIM, FLIP, XOR and normal checks, but sampled
  symmetric distance is slightly above stock (D .011586, N .011575, A .011599
  versus stock .011573); N and C also miss the six-win count (4).
- **14,268:** every geometric selector misses sampled distance (.011576–.011593
  versus .011561); N and C also miss six wins (5).
- **12,792:** no selector reaches six wins (best is D with 4); D is +0.8% in
  pooled SSE and N, A, C also regress SSE; D, N and C miss distance while A
  clears it; all four miss the normal check (e.g. D .990552 versus stock
  .990766).
- **11,316:** all five selectors miss the normal check (D .990066, best A
  .990347, versus stock .990680); N and C also miss FLIP.
- **9,348:** D passes all seven checks (SSE −12.8%, 6 wins, SSIM .999162,
  FLIP .006500, XOR 16, distance .011569, normal .990352 versus stock .999078,
  .006852, 22, .011646, .990042). N, C regress SSE; A, C miss six wins.

The distance misses are small in absolute terms (tens of millionths to 1e-5 in
sampled mean distance) but the frozen gate is strict, as in the archived screen.
No threshold or sample seed was changed after observing them.

## Diagnostics

Per-operation Spearman rank correlation between each selector cost and the
additive eight-view diagonal SSE term inside the same task group (scoring-view
quantities; diagnostic only):

| Faces | D | N | A | C | XYZ (archived) |
|---:|---:|---:|---:|---:|---:|
| 15,252 | 0.385 | 0.255 | 0.057 | 0.257 | 0.396 |
| 14,268 | 0.269 | 0.287 | 0.081 | 0.288 | 0.396 |
| 12,792 | 0.240 | 0.070 | −0.035 | 0.071 | 0.257 |
| 11,316 | 0.102 | −0.075 | −0.128 | −0.074 | 0.125 |
| 9,348 | 0.061 | 0.046 | −0.072 | 0.048 | 0.182 |

Geometric discrepancy carries only weak rank signal even at the finest budget,
and it decays toward zero as the exchange patches grow and become
context-dependent. The archived three-axis view-fitted XYZ cost shows the same
decay, so the transfer limit is not specific to geometry-only costs: local
per-operation image impact stops tracking additive geometry as the trace gets
coarser. Under this trace the diagonal-view oracle still reaches 1,709;
35,444; 84,097; 203,366 and 409,951 pooled SSE (−91.0%, −43.4%, −37.1%,
−30.8% and −35.3% versus stock) but is non-deployable because it uses the
scoring views, and its own sampled distance or normal metric regresses at
several budgets (normal .989557 versus .990042 at 9,348; distance .011591 and
.011574 versus .011561 and .011571 at 14,268 and 12,792).

## Post-hoc directional reliability ceiling (not pre-registered)

`audit_endpoint_view_transfer_ceiling.py` recomputed the eight diagonal-view
per-operation additive SSE terms from the same frozen trace and measured how
well one direction sample predicts another. Within each task group, pairwise
Spearman correlation among the eight individual views has median 0.047–0.080
(min −0.212 to −0.131, max 0.316–0.516). A single view against the summed
remaining seven has median 0.123–0.210. Splitting the eight directions into two
disjoint sums gives median rank correlations:

| Faces | 4 vs 4 | 3 vs 5 | 2 vs 6 | 1 vs 7 |
|---:|---:|---:|---:|---:|
| 15,252 | 0.377 | 0.373 | 0.357 | 0.210 |
| 14,268 | 0.266 | 0.246 | 0.228 | 0.123 |
| 12,792 | 0.203 | 0.199 | 0.181 | 0.124 |
| 11,316 | 0.207 | 0.208 | 0.183 | 0.129 |
| 9,348 | 0.234 | 0.226 | 0.188 | 0.144 |

Thus even an ideal image-based per-operation score evaluated on an independent
direction sample of the same size transfers to the other half at only about
0.20–0.38 rank correlation. This is a descriptive ceiling for additive
per-operation selectors whose view sample is disjoint from the scoring views;
it carries no decision threshold. Receipt:
`out/endpoint-view-transfer-ceiling-20261226.json` (create-only, 8.72 s, peak
Python working set 250,478,592 bytes).

## Scope, limits and reproduction

One exposed repository Monkey fixture, one packed trace, the frozen 48×48
four-sample gray headlight CPU rasterizer, eight diagonal directions, and
20,000-sample-per-direction surface statistics (seed 20261221). There is no
asset replication, uncertainty interval, full renderer, hardware timing, or
novelty claim. The previous prior-art caveat for the exchange representation
(patch exchange, Multi-Triangulation, progressive meshes) is unchanged.

Receipt: `out/endpoint-geometric-selection-20261226.json` (create-only,
19.62 s total, peak Python working set 243,224,576 bytes; Python 3.12.3,
NumPy 2.5.4, SciPy 1.15.3 with its NumPy-range warning, scikit-image 0.25.2,
Node v22.16.0). Reproduction from the repository root:

```powershell
python -I tools/mmtrain/screen_endpoint_geometric_selection.py
```

**Open.** Selection on this trace needs a contextual, pose-aware or explicitly
statistical estimate of per-exchange rendered error; pure source-patch geometry
is insufficient. The representation's novelty distinction from progressive
meshes and Multi-Triangulation, independently licensed assets, stock cluster
LOD and CornerSimplifier comparisons, and hardware evidence remain unresolved.
No method gate changes.
