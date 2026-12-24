# Refinable Seam Spline Complex: real-torus quality result, 2026-12-24

**Decision.** Close the RSSC real-torus quality direction under the frozen
protocol. All three seam-level arms matched the exact `768`-face budget and
passed closed-torus topology/orientation and source-seam checks, but seam
refinement monotonically worsened image and surface metrics: PSNR fell from
`30.8726` dB at level `12` to `29.5840` dB at `24` and `27.8964` dB at `48`.
All arms also lost to global `ProgressiveQEM` at `768` faces (`31.9219` dB). Do
not tune seam levels, strip allocation, or interior targets after this result.

## Tested configuration

The [frozen protocol](REFINABLE_SEAM_SPLINE_COMPLEX_REAL_TORUS_PROTOCOL_20261224.md)
uses the exposed torus capture (`1,152` faces, `576` vertices), reconstructs its
regular `48 x 12` grid, splits it into two patches along major index, and
simplifies the two interior bands with local `ProgressiveQEM` while locking
their inner rings. Patch boundary strips are reconstructed from a shared
periodic cubic seam spline at seam levels `12`, `24`, and `48`, with exact
total face count `768` (interior targets `336`, `312`, and `264` per patch).

Scoring used 24 fixed direction views at 32x32 flat headlight shading,
silhouette XOR, 20,000-sample bidirectional surface statistics, and exact
closed-torus audits.

## Results

| Arm | Seam vertices/loop | Interior faces/patch | Strip faces/patch | Total faces | Euler | Image PSNR (dB) | Image MSE | Silhouette XOR | Chamfer L1 mean | Normal agreement | Time (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Global ProgressiveQEM | - | - | - | 768 | 0 | **31.9219** | **0.00064241** | **0.001506** | 0.011112 | 0.991080 | 0.51 |
| RSSC seam 12 (source-resolution control) | 12 | 336 | 48 | 768 | 0 | 30.8726 | 0.00081797 | 0.002034 | **0.011107** | **0.991242** | 2.13 |
| RSSC seam 24 | 24 | 312 | 72 | 768 | 0 | 29.5840 | 0.00110053 | 0.002848 | 0.011193 | 0.990156 | 2.20 |
| RSSC seam 48 | 48 | 264 | 120 | 768 | 0 | 27.8964 | 0.00162316 | 0.003988 | 0.011324 | 0.989141 | 2.21 |

All three RSSC arms passed exact face count, closed-torus topology (zero
boundary/nonmanifold/degenerate/duplicate faces), orientation consistency, and
`eulerCharacteristic = 0`. The periodic spline matched the source seam loop at
level `12` with residual `2.39e-16`; seam chordal error decreased
`0.008466 -> 0.002136 -> 0.000540` with refinement.

The pre-registered quality gate required all topology/exact-budget checks and
at least one finer seam level to beat level `12` by `+0.5 dB` PSNR or `10%`
MSE without XOR/surface regression. Neither level `24` nor `48` passed:
relative to level `12`, `24` lost `1.289 dB` and `48` lost `2.976 dB`, with
worse XOR, Chamfer, tail distance, and normal consistency.

## Failure mechanism and closure

At a fixed `768`-face budget, increasing seam resolution spends more faces on
the two boundary strips (`48 -> 72 -> 120` per patch) and removes interior
budget (`336 -> 312 -> 264`). Because level `12` already matches the 12-vertex
source seam loop to machine precision, refining the spline does not recover
source detail that the locked source seam lacked; it only reduces the freedom
of the interior bands. The result rejects this real-torus RSSC quality
configuration, not the algebraic seam compatibility property.

The structural prototypes remain recorded as algebraic/topology evidence
only. A successor would need a genuinely different high-resolution seam source
or hierarchy operation and a new frozen gate; tuning this fixture would be
post-hoc.

## Artifacts and reproduction

- Frozen protocol:
  [REFINABLE_SEAM_SPLINE_COMPLEX_REAL_TORUS_PROTOCOL_20261224.md](REFINABLE_SEAM_SPLINE_COMPLEX_REAL_TORUS_PROTOCOL_20261224.md)
- Prototype:
  [probe_rssc_real_torus.py](probe_rssc_real_torus.py)
- Create-only receipt: `out/rssc-real-torus-20261224.json`

Reproduce from the repository root:

```powershell
python -I tools/mmtrain/probe_rssc_real_torus.py `
  --output out/rssc-real-torus-replay.json
```

No production C++, held-out asset, hardware timing, or SIGGRAPH claim follows.

**Follow-up.** The [high-resolution torus result](REFINABLE_SEAM_SPLINE_COMPLEX_HIGH_RES_TORUS_RESULT_20261224.md)
tests a 48-vertex source seam at exact 3,072 faces: seam level 24 gives only
`+0.176 dB` and a small surface/normal regression versus locked seam 48, while
level 12 loses `1.61 dB`. The RSSC quality direction is closed there.
