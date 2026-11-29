# Equal-GPU-budget replay preflight

Date: 2026-11-28. This is an input-recovery audit, not a new capture or a
quality result.

## Findings

The post-hoc analyzer's input, `out/mixed-scene/face-budgets-720p.json`, is
present and hashes to
`db50bc1dfc445521befd6ab8f856a1f2ef697afd89d7921c72ee2f116f14a07b`. The
receipt records 13 assets and three scene layouts. The tracked shared renderer,
`tools/mmtrain/bench_mixed_scenes.py`, is present and its SHA-256 exactly
matches the receipt:
`5b43dc011e6dbd4685fe5d643e1030e9d5b2fc19c4efc176c4cfbcf0831bc82f`. The
higher-level preparation wrapper, `bench_scene_face_budgets.py`, is absent;
its recorded SHA-256 is
`d6984ee83c8a7844c8f1d6079424a15b6dd82488b02b54807f688d6a9f79e979`.

Partial geometry inputs remain under `out/mixed-scene/stock`: all 13
`input.obj` files and 26 cluster-index `.npy` files are present. The original
mesh-export manifest and all renderer-ready binary PLY exports required by the
renderer are absent (0 PLY files in this directory). The old PNG captures
remain (45 files), so saved frames can be inspected, but they do not permit
timing or image metrics to be recaptured. The stock cut metadata is bound to
the old manifest hash
`328f1efeecfb5b6e0221a2f0665aed1a7e180f50b000f3da5f44a609563ea825`.

The default `D:\anaconda\python.exe` has NumPy, scikit-image, and WGPU 0.33.0;
`fast_simplification` is not installed in its default import path. A local
offline dependency directory was later found at
`out/manymesh-research-pydeps-20261123`; setting `PYTHONPATH` to it successfully
loaded NumPy 2.3.4, fast-simplification 0.2.0, flip-evaluator 1.7, WGPU 0.33.0,
SciPy 1.15.3, and scikit-image 0.25.2. No package installation or network
request was needed. A reconstructed-input geometry preflight then rebuilt all
13 source meshes and cluster indices. Its QEM arm reproduced the historical
face counts and topology counts on 13/13 assets. QEM individually matched the
cluster2 face count on 5/13 assets and whole-mesh meshoptimizer on 7/13; only
3/13 had exact three-way face count agreement. The regenerated source
PLY bytes matched the receipt hash on 0/13 assets. A conservative stop-before-
scoring check requiring exact three-way face counts, no new topology defects,
and exact source boundary-edge sets had 0/13 eligible assets. No image quality
or GPU timing was scored in that preflight. See the
[reconstruction diagnostic](EQUAL_GPU_BUDGET_GEOMETRY_VS_AA_RECONSTRUCTION_PREFLIGHT_20261128.md).

## Decision

Keep the existing post-hoc result as an auditable development analysis, not a
reproduction. The offline simplifier dependency is recovered, but the original
preparation code and source PLY exports are not. The strict preflight has no
eligible geometry pairs, and its boundary rule was introduced for this audit,
not the historical capture; it does not retroactively qualify or invalidate
the old result. Any new image comparison needs a frozen, geometrically
justified boundary correspondence tolerance and reproduced source identity
before scoring. Do not advance to a phone test based on the old 6/7 screen
alone.

## Audit scope

The inventory used Python's standard library, file enumeration, the receipt's
recorded hashes, and repository HEAD
`825fd6c1dfdf90ae937d0dfafe3e9f308d762d3d`. No renderer, simplifier, test
binary, or network download was run for this preflight.
