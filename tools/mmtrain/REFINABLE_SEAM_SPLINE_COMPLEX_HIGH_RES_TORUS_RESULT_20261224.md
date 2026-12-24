# Refinable Seam Spline Complex: high-resolution torus quality result, 2026-12-24

**Decision.** Close the RSSC high-resolution torus quality direction under the
frozen protocol. All three seam-level arms matched the exact `3,072`-face
budget and passed closed-torus topology/Euler/source-seam checks. Seam level
`24` gave a small image/XOR gain over the locked source-resolution seam `48`,
but it missed the required `+0.5 dB` or `10%` MSE threshold and regressed normal
consistency; seam level `12` lost `1.61 dB` and regressed surface metrics. Do
not tune seam levels, zipper strips, or interior targets after this result.

## Tested configuration

The [frozen protocol](REFINABLE_SEAM_SPLINE_COMPLEX_HIGH_RES_TORUS_PROTOCOL_20261224.md)
uses an analytic torus of the exposed capture's radii (`R=1.0`, `r=0.25`) on a
regular `48 x 48` grid: `2,304` quads / `4,608` triangles, with 48 source
vertices on each shared seam loop. Two patches are split along major index;
local `ProgressiveQEM` simplifies each `2,112`-face interior band while its
48-vertex inner rings remain locked. A shared periodic cubic spline provides
seam levels `12`, `24`, and `48`, and a cyclic zipper connects the inner ring
to each seam level. The target is exactly `3,072` faces, with interior targets
`1,416`, `1,392`, and `1,344` faces per patch.

Scoring used 24 fixed direction views at 32x32 flat headlight shading,
silhouette XOR, 20,000-sample bidirectional surface statistics, and exact
closed-torus audits.

## Results

| Arm | Seam vertices/loop | Interior faces/patch | Strip faces/patch | Total faces | Euler | Image PSNR (dB) | Image MSE | Silhouette XOR | Chamfer L1 mean | Normal agreement | Time (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Global ProgressiveQEM | - | - | - | 3072 | 0 | **34.1282** | **0.00038653** | **0.000610** | 0.011126 | **0.997051** | 2.43 |
| RSSC seam 12 | 12 | 1416 | 120 | 3072 | 0 | 32.1422 | 0.00061064 | 0.001017 | 0.011155 | 0.996056 | 7.15 |
| RSSC seam 24 | 24 | 1392 | 144 | 3072 | 0 | 33.9278 | 0.00040478 | **0.000529** | 0.011080 | 0.996837 | 7.21 |
| RSSC seam 48 (locked source seam control) | 48 | 1344 | 192 | 3072 | 0 | 33.7521 | 0.00042149 | 0.000651 | 0.011119 | 0.996907 | 7.38 |

All three RSSC arms passed exact face count, closed-torus topology (zero
boundary/nonmanifold/degenerate/duplicate faces), orientation consistency, and
`eulerCharacteristic = 0`. The periodic spline matched the 48-vertex source
seam at level `48` with residual `2.37e-16`; chordal seam error decreased
`0.008519 -> 0.002139 -> 0.000535` with refinement.

Relative to the locked source-seam arm (`48`):

- seam `24` gained `+0.176 dB` PSNR, reduced MSE by `3.97%`, and improved XOR,
  but normal consistency fell `0.996907 -> 0.996837`; it missed the frozen
  `+0.5 dB` / `10%` quality threshold and failed the surface regression gate.
- seam `12` lost `1.61 dB`, increased MSE by `44.9%`, and worsened XOR,
  Chamfer, tail distance, and normal agreement.

## Failure mechanism and closure

Reducing seam vertices frees interior face budget, but the seam approximation
error trades against that gain. At level `24` the image gain is real but small
and normal consistency regresses; at level `12` the chordal seam error
dominates. The global `ProgressiveQEM` baseline remains `1.05–1.99 dB` ahead
of the two-patch RSSC arms at the same face count. The structural seam algebra
and two-patch topology prototypes remain recorded as evidence only; this
quality direction is closed without post-hoc tuning.

## Artifacts and reproduction

- Frozen protocol:
  [REFINABLE_SEAM_SPLINE_COMPLEX_HIGH_RES_TORUS_PROTOCOL_20261224.md](REFINABLE_SEAM_SPLINE_COMPLEX_HIGH_RES_TORUS_PROTOCOL_20261224.md)
- Prototype:
  [probe_rssc_high_res_torus.py](probe_rssc_high_res_torus.py)
- Create-only receipt: `out/rssc-high-res-torus-20261224.json`

Reproduce from the repository root:

```powershell
python -I tools/mmtrain/probe_rssc_high_res_torus.py `
  --output out/rssc-high-res-torus-replay.json
```

No production C++, held-out asset, hardware timing, or SIGGRAPH claim follows.
