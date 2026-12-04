# Current-source regroup diagnostic — 2026-12-05

## Decision

**Close witness/regroup repair under this implementation (0/3 assets with a
qualifying trial).** The diagnostic was rerun with the current WSL `mmgeo`
binary rather than the archived Windows executable. It found no legal
triangle-reducing regroup on Monkey or Torus, and no qualifying regroup among
37 strict trials on Shapes. This is a construction diagnostic, not a complete
render or mobile-performance result, but it removes the only previously
observed local regroup signal from the current-head queue.

## Frozen diagnostic

The command used the existing `--dag-diagnostics` path with DAG mode, five
levels, ratio 0.7, `dag-group=8`, corner-seam simplification, the strict
quality gate, no mesh export, and a 50,000 input-triangle diagnostic budget.
The diagnostic's `improves` predicate requires a trial parent to have fewer
assembled triangles than its production group while keeping the accumulated
geometric error no larger. All witnesses and retry work are charged to the
ledger; this screen does not change the production graph.

- Source commit: `42722ad70`.
- Linux binary SHA-256: `cb718d7c8b9be9943fb7c62a3d77ef1fa67219ebe4cb6aede2b4a043b035bfa3`.
- Assets are repository development fixtures, not the reserved held-out set.

## Results

| asset | source triangles | production groups | failed groups | trials | qualifying improvements | trial work | trial seconds |
|---|---:|---:|---:|---:|---:|---:|---:|
| Monkey | 15,744 | 41 | 2 | 0 | 0 | 0 | 0.00 |
| Torus | 1,152 | 5 | 1 | 0 | 0 | 0 | 0.00 |
| Shapes | 73,728 | 147 | 31 | 37 | 0 | 49,460 | 45.07 |

Shapes completed its current build in 85.37 seconds. Its trial ledger shows
the expected failure mode: for example, a production group with 955 triangles
had trial alternatives of 1,113, 1,093, 1,093, and 1,091 triangles. Some
alternatives had lower local error, but none met the required triangle
reduction and error predicate. Monkey and Torus had no eligible trial pairs,
so their zero-trial rows are no-sample outcomes rather than proof that every
partition is optimal.

## Reproduction

The full helper `tools/mmgeo/regroup_diagnostics.py` was not used because its
manifest step performs `git diff --binary HEAD` over the Windows-mounted tree
and remained in WSL 9P I/O for more than five minutes. The underlying command
was run directly for each asset:

```text
mmgeo --mode dag --levels 5 --ratio 0.7 --dag-group 8 \
  --corner-seam 1 --quality-gate 1 --dump-obj 0 --write-dag 0 \
  --dag-diagnostics <ledger.json> --dag-diagnostic-work 50000 <asset.obj>
```

Raw ledgers are ignored under
`out/regroup-current-direct-20261205/{monkey,torus,shapes}.json`.

## Research consequence

Do not implement a witness-directed partitioner or present local regroup
trials as a method. Generic failed-merge repair is already adjacent to DAG2,
meshoptimizer fallback, and progressive-boundary HLOD work. A surviving
candidate must change the hierarchy representation or objective and beat the
same-face meshoptimizer control on complete image quality and hardware cost.
