# BC-20 cross-asset screen: lower-budget boundary-locked cuts

This is the eight-asset extension of [BC-20](BASE_CUT_BC20_RESULT_20261204.md)
using the same frozen mechanism and gate.  Each asset uses the second lower
quota step available in its archived BC-16 group grid.  The source ownership,
shared-position pins, physical boundaries, meshoptimizer v1.3 worker, and the
three-view Iris Xe/D3D12 measurement path remain unchanged.

The locked candidate is compared with the original stock cluster cut for that
asset.  The unpinned whole-mesh solve is included only as a strong-baseline
control.  The predeclared gate requires at least 5% lower GPU-pass p50 and no
worse than 0.10 dB PSNR (mean and worst view), 0.001 SSIM, 0.0001 LDR-FLIP, or
0.0001 silhouette XOR.

## Result

The boundary-locked arm passed the complete gate on **1/8** assets and failed
on the other seven.  Its equal-asset mean was **−0.562 dB PSNR**, **+0.000404
LDR-FLIP**, and **−4.86% GPU p50**.  The speed reduction therefore did not
preserve image quality.  The unrestricted whole-mesh control passed on 2/8;
its equal-asset mean was still −0.344 dB, so even that strong baseline is not a
general quality-preserving 0.5% reduction under this small three-view screen.

| Asset | Stock→locked faces | Locked ΔPSNR | Locked ΔFLIP | Locked ΔGPU | Locked gate |
|---|---:|---:|---:|---:|---|
| rock_09 | 6,204 → 6,168 | −0.196 | −0.000188 | +2.1% | fail |
| moon_rock_03 | 2,796 → 2,782 | −0.207 | +0.001170 | −10.4% | fail |
| food_pears_asian_01 | 6,284 → 6,242 | −0.490 | +0.000098 | −7.5% | fail |
| lemon | 2,004 → 1,990 | −0.194 | −0.000364 | −1.7% | fail |
| drain_cleaner | 2,168 → 2,152 | +0.528 | −0.000172 | −1.5% | fail |
| antique_ceramic_vase_01 | 4,704 → 4,680 | −2.718 | +0.001421 | +4.8% | fail |
| bull_head | 8,570 → 8,502 | −1.430 | +0.001496 | −11.2% | fail |
| concrete_cat_statue | 5,974 → 5,942 | +0.207 | −0.000228 | −13.3% | **pass** |

The effect is strongly asset-dependent and not a stable Pareto improvement.
This closes the tested lower-budget boundary-locked global v1.3 mechanism; it
does not close every possible hierarchy-construction algorithm.

## Scope and limitations

- Reused BC-16 development cohort; no untouched confirmation assets.
- Three fixed eyes at 256x256 grayscale MSAA4, three batches of 16 samples.
- Adapter: Intel Iris Xe Graphics, D3D12, driver `31.0.101.4502`.
- GPU time is an offscreen pass, not complete frame time, power, or mobile
  performance.
- The equal-asset mean is descriptive; no claim of cross-asset statistical
  generalization is made.

## Decision

Do not promote boundary-locked global budget reduction to the active method.
The remaining SIGGRAPH path requires a different hierarchy-construction
mechanism with a predeclared quality-cost gate, not another target or quota
sweep. If no such mechanism is found, the defensible paper is a reproducible
quality/cost benchmark and negative-result analysis rather than a new
simplification method.

## Reproduction

```powershell
python tools/mmtrain/analyze_bc20_cross_asset.py `
  --output out/probe-v13-budget-20261204-s2-summary.json
```

The analyzer expects the eight per-asset receipts under
`out/probe-v13-budget-<asset>-20261204-s2/`. It recomputes every delta and gate
decision from the raw JSON; it does not use the table above as input.

| Artifact | SHA-256 |
|---|---|
| Cross-asset analyzer | `0b06de98b4ea28b9af2092eb2ac8bb8c2e9db64c3726b15616d507b863c5b030` |
| Aggregate receipt | `94e46a7d591f9adcc26bf59972e38cd2e2e4ac63d66bb75edfab5be842b8f1e3` |
