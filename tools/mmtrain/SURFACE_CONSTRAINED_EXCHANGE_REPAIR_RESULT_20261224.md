# Surface-constrained exchange repair: prototype result (2026-12-24)

**Decision.** Close the tested SCER configuration on exposed torus stage 0-12
(1,152 -> 936 faces, view 0). The archived exact-budget exchange selection
had a large image gain (`SSE 133,539` versus stock `372,514`) but continuous
surface metrics of `distance 0.000856`, `normal 0.997257`, versus stock
`0.000550`, `0.999563`. Optimizing the 31 free interior vertices of the added
patches with L-BFGS-B on continuous distance/normal reduced the objective only
from `7.833` to `7.375` (4 iterations, 5,265 function evaluations, 108.4 s);
continuous distance worsened to `0.001088`, normal improved only to `0.997641`,
and the topology audit still passed. Image SSE improved slightly to `130,367`,
but the repair cannot close the 1.56x distance / 6.28x normal-loss gap.

## Scope and limits

The selected subset contains 11 exchange groups; only 31 vertices are free
under the fixed fine-face/rim locks. The objective normalized by stock
`D/D_stock + (1-N)/(1-N_stock)` and added a small displacement regularizer
(`reg = 0.001`, maximum displacement `0.00959`). Finite-difference L-BFGS on
the nearest-point metric is slow/noisy (5,265 evaluations); moving rim/fine
vertices, changing the selected subset, reweighting the objective, or adding
topology would be a different configuration and was not tested after this
frozen failure. This is a negative result for local free-vertex repair of an
image-selected exchange cut, not a rejection of discrete-continuous methods
that generate geometry-feasible patches directly.

Receipt: `out/scer-torus-0-12-view0-20261224.json`.

```powershell
python -I tools/mmtrain/probe_scer_exchange_repair.py --max-iter 20
```
