# Reconstructed-input geometry preflight

Date: 2026-11-28. This is a geometry preparation and eligibility preflight.
It contains no rendered quality result and no GPU timing result.

## Recovered local inputs

The offline Python dependencies are available in
`out/manymesh-research-pydeps-20261123`; setting `PYTHONPATH` to that directory
successfully imports fast-simplification 0.2.0, flip-evaluator 1.7, NumPy
2.3.4, WGPU 0.33.0, SciPy 1.15.3, and scikit-image 0.25.2. The laptop exposes
an Intel Iris Xe D3D12 adapter with timestamp queries. No CUDA or package
download was needed.

The [preflight script](bench_equal_budget_reconstructed_inputs.py) parsed the
13 surviving Khronos OBJ files, verified their source vertex/face counts
against the receipt, checked all 26 cluster-index arrays against their hashes,
and rebuilt QEM and whole-mesh meshoptimizer candidates at each cluster2 face
budget. The QEM simplifier reproduced the stored QEM face and topology counts
on all 13 assets. The new source PLY serializer did not reproduce any of the
13 stored PLY byte hashes, so these are reconstructed arrays, not proven exact
replays of the historical renderer inputs.

## Stop-before-scoring result

Before any image capture, this preflight required all three reduced geometry
arms—QEM, whole-mesh meshoptimizer, and stock cluster2—to have the same face
count and no increases in repeated-index faces, duplicate faces, degenerate
faces, or nonmanifold edges relative to source. It also required each arm's
source-boundary edge set to match the source exactly. **Zero of 13 assets passed
all conditions.** QEM individually matched the cluster2 face count on 5/13
assets and whole-mesh meshoptimizer on 7/13; only 3/13 had exact three-way
face-count agreement. The remaining assets failed that budget check before
topology and boundary checks.

The three exact-count assets are `BarramundiFish`, `CesiumMilkTruck`, and
`GlassVaseFlowers`. Of these, only `GlassVaseFlowers` passes the no-new-topology
check in all three reduced arms, but its QEM and cluster2 boundary-edge sets
still fail exact equality. Thus there is no asset that passes even the exact
budget plus topology subset, before applying the boundary requirement. Six
additional assets have all three counts within one face, but that tolerance was
not part of the frozen screen and is not used to claim eligibility.

The program therefore emitted a preparation receipt only. It did not construct
the GPU context, render a frame, calculate PSNR/SSIM/FLIP, or inspect the saved
historical screenshots. The local JSON receipt is
`out/equal-gpu-reconstructed-20261128/preflight.json` (SHA-256
`3a07d270ce18a969f07f12d5c963bf6c14f97548a76426f7d645d1afb85c3d24`). The
script SHA-256 at the strict-preflight run was
`c31ec6f69b714cef8b2a473b24467ab7efb53519b1bff903a7327c63a2eb5baa`.
It was later extended in place for the separate prospective equal-time screen;
the capture records that later script hash. The strict-preflight raw JSON
remains unchanged. Re-running the current script in `--prepare-only` mode
recomputes both strict and equal-time eligibility lists, but does not recreate
the original JSON byte-for-byte.

This exact boundary-edge rule is a conservative stop condition introduced for
this preparation check; it is not the historical screen's frozen boundary
criterion. Zero eligibility is not a quality loss and does not invalidate the
old post-hoc result. A future prospective capture would need a frozen,
geometrically justified boundary correspondence tolerance, recovered source
identity, and matched-budget controls before any quality scoring. The old 6/7
post-hoc result remains insufficient to justify a phone test.

## Reproduction

From the repository root in PowerShell:

```powershell
$env:PYTHONPATH = (Resolve-Path 'out/manymesh-research-pydeps-20261123').Path
python -m py_compile tools/mmtrain/bench_equal_budget_reconstructed_inputs.py
python tools/mmtrain/bench_equal_budget_reconstructed_inputs.py `
  --prepare-only `
  --out out/equal-gpu-reconstructed-20261128/preflight.json
```

The source receipt is `out/mixed-scene/baseline-720p.json`; the face-budget
receipt used for the prior equal-time analysis is
`out/mixed-scene/face-budgets-720p.json`. These are reused development inputs.
