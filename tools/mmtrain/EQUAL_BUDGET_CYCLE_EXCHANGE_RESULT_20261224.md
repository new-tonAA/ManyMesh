# Equal-budget zero-sum cycle exchange: structural preflight result (2026-12-24)

**Decision.** Close EBCE at this configuration on the exposed torus
(1,152 -> 768 faces). The equal-budget snapshots differ globally rather than
by the local rim-matching patches the zero-sum exchange lattice requires: only
2 of 12 pairs decomposed without sector-rim failures or over-cap peaks (sector
normalization rescued 2 individual groups, but both pairs still had another
ineligible group), only 2 of 40
tested legal swaps were continuous-surface non-inferior, and the per-view oracle
over the retained swaps improved pooled 8-view SSE by only `-0.23%` (about
0.01 dB) while no static swap improved 8-view SSE without per-view regressions.
Do not tune permutation seeds, caps, or simplifier choices.

## What was tested

- Fixture: `assets/models/torus/torus.obj`, 1,152 faces, closed, target 768.
- Reference: pinned meshoptimizer v1.3 position-only `LockBorder` at exact 768.
- Alternatives: 12 deterministic input permutations of the same simplifier
  (8 face-order shuffles `face-1..8`, 4 vertex+face shuffles `vertex-101..104`),
  all at exact 768 faces on the same source vertex coordinates.
- Decomposition: `probe_endpoint_refinement.components/analyze/disk` on the
  changed-face relation graph between reference and each alternative; group
  legality uses the required sector-normalized rim equivalence
  (`probe_endpoint_fans.valid_group`), not only the stricter disk test, and
  max side `<= 128`.
- Selection: zero-saving groups and zero-sum positive/negative pairs; the 40
  smallest candidate swaps were tested (runtime cap) and audited for exact face
  count, closed orientation and manifold links.
- Metrics: continuous bidirectional surface distance and normal agreement via
  `audit_endpoint_surface.Surface/directed`; image metrics on the eight frozen
  diagonal views, 48x48, four samples, via `score_endpoint_refinement`.

## Results

All 12 alternatives were distinct from the reference, with 345-415 changed
faces, so input-order permutations change global collapse choices rather than
only local tie-breaks.

| Variant | Changed | Groups | Rim failed | Over-128 | Rescued | Eligible | Zero-saving | Zero-sum pairs |
|---|---:|---:|---:|---:|---:|---|---:|---:|
| face-1 | 415 | 20 | 1 | 1 | 0 | no | 2 | 48 |
| face-2 | 397 | 13 | 1 | 1 | 1 | no | 1 | 16 |
| face-3 | 381 | 19 | 0 | 0 | 0 | yes | 1 | 51 |
| face-4 | 392 | 11 | 1 | 0 | 0 | no | 1 | 12 |
| face-5 | 384 | 16 | 0 | 1 | 0 | no | 0 | 40 |
| face-6 | 383 | 12 | 0 | 1 | 1 | no | 1 | 20 |
| face-7 | 356 | 14 | 0 | 1 | 0 | no | 2 | 14 |
| face-8 | 345 | 13 | 0 | 0 | 0 | yes | 1 | 20 |
| vertex-101 | 407 | 17 | 1 | 0 | 0 | no | 0 | 40 |
| vertex-102 | 355 | 15 | 0 | 1 | 0 | no | 1 | 24 |
| vertex-103 | 394 | 7 | 2 | 0 | 0 | no | 1 | 3 |
| vertex-104 | 395 | 11 | 1 | 0 | 0 | no | 0 | 18 |

Across all variants there were 11 valid zero-saving groups and 306 zero-sum
pairs. The sector-normalized test rescued 2 individual groups that the strict
disk test rejected, but did not make their containing pairs eligible. All 40
tested smallest candidate swaps were legal at exactly 768 faces
with a closed-manifold audit. Only 2 of 40 were non-inferior in both continuous
distance and normal agreement against the reference
(reference `distance 0.00150220`, `normal 0.9948955`):

| Retained swap | Groups (a,b) | Distance | Normal | Views strict SSE | Views all checks | Static pooled SSE |
|---|---|---:|---:|---:|---:|---:|
| vertex-101 pair | (5,3)+(3,5) | 0.00150205 | 0.9949001 | 5/8 | 2/8 | +0.0327% (worse) |
| face-2 pair | (5,3)+(4,6) | 0.00150007 | 0.9948979 | 4/8 | 4/8 | -0.0088% |

The `face-2` swap regressed per-view SSE on three views (up to `+1.434%`) and
regressed other image metrics there, so it fails the non-regression condition.
The per-view oracle over the two retained swaps and the empty (reference)
selection gives pooled 8-view SSE change `-0.2291%` and improves 4 of 8 views;
this is about 0.01 dB and does not constitute a method signal.

## Gate

- Distinct alternatives: **pass** (12/12).
- Every pair decomposed into valid sector-normalized rim groups with matching
  rims and peak side `<= 128`: **fail** (only 2/12 eligible; 10/12 had rim-
  failed groups and/or over-128 peaks; 2 groups were sector-rescued).
- At least one geometry-noninferior swap: **pass** (2/40).
- At least one static swap improving 8-view rendered SSE without per-view image
  regressions: **fail** (0/2; the only pooled-SSE gain regresses per-view
  metrics).

`passAll = false` in the receipt. Reversed-winding face reuse was not separately
audited after the structural gate failed.

## Interpretation and limits

The reference-inclusion guarantee works as designed (the empty selection is the
reference and all 40 tested swaps were legal), but the equal-budget permutation
library supplies little usable headroom: the differences are global collapse-
order changes, so the changed-face relation graph rarely forms valid local
disks, and the few valid zero-sum swaps are mostly geometry-neutral or worse.
This is a preflight on one exposed fixture with 40 of 317 candidates tested
(smallest first); the structural ineligibility (10/12) is independent of that
cap. No held-out asset, hardware timing, or full evaluation was performed.

Receipts: `out/equal-budget-cycle-exchange-v3-20261224.json` (authoritative;
uses `valid_group` sector-normalized rims and contains the frozen gate
booleans), `out/equal-budget-cycle-exchange-v2-20261224.json` (strict-disk
development check), and `out/equal-budget-cycle-exchange-20261224.json` (initial
raw-flag development receipt). The v3 result preserves the v2 closure.

Reproduction from the repository root:

```powershell
python -I tools/mmtrain/probe_equal_budget_cycle_exchange.py
```
