# Second-asset exchange-lattice surface feasibility sampling, 2026-12-22

**Decision.** Sampling 250 random exact-savings subsets per stage on the five
torus and rounded_cube exchange stages shows that meeting the stock snapshot's
continuous surface distance and normal agreement is rare: joint feasibility is
0/250 on torus 0-12 (no sampled subset meets either stock check), 1/250 on
torus 12-16 and rounded_cube 6-7, 10/250 on rounded_cube 0-6 and 15/250 on
rounded_cube 7-16. Among the sampled jointly feasible subsets only one
(rounded_cube 6-7) improves pooled image SSE (-11.7%, 7/8 view wins); the
others selected by minimum distance are worse than stock. The frozen static
rule's transfer failure on these assets is therefore dominated by lattice
surface-quality feasibility relative to the stock snapshot, with selector
difficulty as a secondary factor.

## Feasibility table (250 random exact-savings subsets per stage)

| Asset, stage | Target faces | Distance feasible | Normal feasible | Both feasible | Stock continuous dist / normal | Best jointly feasible subset image |
|---|---:|---:|---:|---:|---|---|
| torus 0-12 | 936 | 0 | 0 | 0 | 0.000550 / 0.999563 | none |
| torus 12-16 | 648 | 23 | 2 | 1 | 0.002130 / 0.994441 | +2.7% SSE, 3/8 wins |
| rounded_cube 0-6 | 1,092 | 12 | 206 | 10 | 0.000105 / 0.999975 | +80.5% SSE, 2/8 wins |
| rounded_cube 6-7 | 966 | 241 | 1 | 1 | 0.000444 / 0.999975 | -11.7% SSE, 7/8 wins |
| rounded_cube 7-16 | 786 | 15 | 250 | 15 | 0.000638 / 0.999712 | +5.9% SSE, 3/8 wins |

"Best jointly feasible subset" is the feasible sample with minimum continuous
distance; its image change was measured on the eight diagonal scoring views.
Sampling uses exact subset-sum reachability with deterministic seeds; it is not
exhaustive and rare better subsets may exist.

## Interpretation

- Torus 0-12 cannot meet even the stock continuous distance among 250 sampled
  subsets (the minimum-distance geometry-only subset also fails: 0.000804 vs
  0.000550), so no selector over these exchange groups can clear the surface
  gate there.
- Where feasible subsets are rare but exist (rounded_cube 6-7: 1/250), a
  selector need not be infeasible but must find a small feasible region; the
  frozen static ico12 + N(0.01) rule did not.
- Combined with the earlier transfer result (21/40 strict SSE wins, 0/40
  all-check cells), the static form remains fixture-specific and is not
  cleared.

## Scope, limits and reproduction

Random sampling on two small closed repository assets; one midpoint target per
stage; deterministic random seed; continuous quadrature is the frozen
three-point estimate; no sampled-surface checks, hardware timing, held-out
confirmation asset, or novelty claim. Receipt:
`out/endpoint-second-asset-feasibility-20261222.json` (create-only, 53.2 s).
Reproduction from the repository root:

```powershell
python -I tools/mmtrain/probe_endpoint_second_asset_feasibility.py
```
