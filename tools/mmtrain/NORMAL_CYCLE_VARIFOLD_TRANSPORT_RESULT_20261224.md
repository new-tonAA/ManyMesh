# Normal-Cycle Varifold Transport: Monkey rank-gate result, 2026-12-24

**Decision.** Close the pre-registered **face-atom NCVT exchange metric** on
the frozen exposed Monkey trace. Its five-budget mean Spearman correlation
with the archived linear eight-view diagonal SSE terms was **0.3421**, below
the frozen `> 0.35` gate, and it beat archived `D` on only **3/5** budgets,
below the required **4/5**. The pre-registered gate also required beating
`XYZ` on at least 3/5 budgets; it met 3/5, so the mean and `D` conditions
fail. Do not tune the kernel bandwidths, mass normalization, or gate after
observing this result.

## What was tested

The [candidate card](NORMAL_CYCLE_VARIFOLD_TRANSPORT_CANDIDATE_CARD_20261224.md)
proposed an area-weighted position-normal measure

```text
mu_M = sum_f A_f delta_(c_f, n_f)
```

and the fixed kernel discrepancy

```text
K((x,n),(y,m)) = exp(-||x-y||^2/(2 sigma_x^2))
                 * exp(-(1 - n.m)/sigma_n^2),
D_K(a,b)^2 = <mu_a - mu_b, K (mu_a - mu_b)>.
```

Settings were frozen in the probe: `sigma_x` = median source edge length,
`sigma_n = 0.5`, unnormalized area mass, and signed normals. All 1,709
exchange groups across the five budgets (274, 286, 391, 372, 386) were
computed; no group was skipped and every kernel norm was numerically
nonnegative.

The reference costs are the archived linear eight-oblique-view diagonal SSE
coefficients in `out/endpoint-bucket-20261221.json`. The archived baseline
Spearman values come from
`out/endpoint-geometric-selection-20261226.json`. No scoring-view image was
rendered and no selection mesh was built.

## Per-budget rank results

| Budget key | Groups | NCVT Spearman | Archived D | Archived XYZ |
|---:|---:|---:|---:|---:|
| 1 | 274 | 0.3668 | 0.3848 | 0.3955 |
| 3 | 286 | 0.2443 | 0.2687 | 0.3963 |
| 6 | 391 | 0.3259 | 0.2397 | 0.2569 |
| 9 | 372 | 0.3820 | 0.1024 | 0.1247 |
| 13 | 386 | 0.3916 | 0.0613 | 0.1823 |
| mean | 1,709 | **0.3421** | 0.2114 | 0.2712 |

The metric is visibly stronger than the existing view-independent geometry
score at the three coarser budgets, where `D` and `XYZ` decay toward zero
(0.382 vs 0.102/0.125 at budget 9; 0.392 vs 0.061/0.182 at budget 13). It still
loses at the two finer budgets and misses the pre-registered aggregate gate.
This is a bounded metric result, not evidence that the normal-cycle
representation is useless; it says this face-only kernel and exchange-trace
configuration did not qualify.

## Runtime and artifacts

Cost construction took **1.75 s** for all 1,709 groups (including archive
loading and validation), under the frozen `5x` archived geometry-selector
budget (the archived geometry pass was 0.95 s). The rank gate failed on
quality, not cost.

- Candidate card:
  [NORMAL_CYCLE_VARIFOLD_TRANSPORT_CANDIDATE_CARD_20261224.md](NORMAL_CYCLE_VARIFOLD_TRANSPORT_CANDIDATE_CARD_20261224.md)
- Probe:
  [probe_normal_cycle_varifold_exchange.py](probe_normal_cycle_varifold_exchange.py)
- Receipt:
  `out/normal-cycle-varifold-exchange-20261224.json` (create-only)

Reproduction from the repository root:

```powershell
python -I tools/mmtrain/probe_normal_cycle_varifold_exchange.py
```

## What remains open

The all-view projected-area bound for an exact `W_1` normal-marginal
distance remains a mathematical property, not a cleared simplification
method. A future successor would need a materially different state or solver
operation (for example, a full normal-cycle edge/vertex measure with a
different legality/edit mechanism, or a local simplifier rather than an
exchange-cost ranking) and its own pre-registered gate. No production code or
SIGGRAPH claim follows.

