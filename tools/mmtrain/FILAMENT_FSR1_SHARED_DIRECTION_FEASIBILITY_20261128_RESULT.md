# FSR1 shared-direction training-feasibility diagnostic

Completed 2026-11-28. **The frozen candidate pool contains joint training
descents, and the original choice is already the minimax candidate.** This is a
training-only reanalysis; it does not reopen or change the failed held-out
quality decision.

## Result

The frozen 32 signed MMLG candidates were joined by direction and sign across
the 2,286-, 5,290-, and 7,934-face cuts. Seven candidates (21.875%) strictly
reduced actual Filament FSR1 training MSE on all three cuts. The original
equal-mean training choice, direction 16 minus, was also the candidate with
the smallest worst per-cut relative training-loss change:

| Cut | Relative training MSE change |
|---:|---:|
| 2,286 faces | -0.1439% |
| 5,290 faces | -0.2560% |
| 7,934 faces | -0.2255% |

The alternative minimax rule therefore selects the same geometry that the
frozen equal-mean rule selected. The low-budget held-out regression is not
explained by a shared direction failing to descend on that cut during training.
This narrows the observed issue to training-to-held-out behavior in this one
asset and camera split; it does not establish why the 2,286-face metrics
regress or generalize that pattern to other assets.

## Scope and reproduction

The analyzer read only the three MMLG arms' recorded training losses, their
actual-FSR training baselines, and the frozen shared choice. It did not read
held-out image or metric fields, render geometry, or score any new candidate.
The source is one previously used Thingi10K asset and a finite pre-generated
direction pool. The reserved confirmation set remains unscored.

Reproduce with `python tools/mmtrain/analyze_fsr1_shared_direction_feasibility.py`.
The [protocol](FILAMENT_FSR1_SHARED_DIRECTION_FEASIBILITY_20261128_PROTOCOL.md)
freezes the join and ranking. The machine receipt is written under the ignored
`out/fsr1-random-feasible-search-20261128-v3/` directory.

### Provenance

- Input screen receipt SHA-256: `6d7a7a45079ba7fb65001fde657dba9eb2403ea2aef98b58004eae5d38a2ad99`
- Protocol SHA-256: `6219f62746495c3fd097e651dbd7aedabb56e45bbe89e734b103b301c0517e0d`
- Analyzer SHA-256: `2541a8e3999ef7db4f58024e562789a4fb8cfdf893627dc96915963e0fff7db2`
- Machine receipt SHA-256: `ae3706c08457479b44c8faf0159b59cee1c1de7db37b7065376485e64b99b789`
