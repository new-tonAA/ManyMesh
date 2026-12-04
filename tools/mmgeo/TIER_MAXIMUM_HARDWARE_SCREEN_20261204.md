# DAG maximum-tier hardware screen (2026-12-04)

## Decision

The pre-registered `tier=maximum` DAG selection does not produce a
quality-preserving performance reduction on the armchair development asset.
At four exact face budgets, **1/4** pairs passed the complete image-quality
floor, **0/4** passed the 5% GPU-pass cost floor, and **0/4** passed both. The
control is closed; no tier sweep or parameter retuning is justified.

This is a construction-control result, not a SIGGRAPH contribution or a mobile
claim. The only remaining path is a new hierarchy objective or representation
tested on untouched assets.

## Frozen comparison

- Asset: `chinese_armchair`, using the existing `source_fair.ply` development
  input and the same three fixed eyes, 256x256 raster, 4x MSAA, 16 frames and
  three timing batches as the prior armchair screen.
- Candidate: same `mmgeo` DAG construction and cluster limits as the balanced
  control, but `--tier maximum`.
- Controls: stock meshoptimizer at the candidate's exact face count. The prior
  `tier=balanced` rows are retained descriptively and are not substituted for
  the matched control.
- Gate: candidate must be no worse in mean PSNR, SSIM, LDR-FLIP and silhouette
  XOR, and at least 5% faster in Iris Xe/D3D12 GPU pass time.

## Results

The deltas are `maximum - meshoptimizer` at the same face count. Negative PSNR
and SSIM, positive FLIP and silhouette, or negative time are regressions.

| Faces | dPSNR (dB) | dSSIM | dLDR-FLIP | dSilhouette XOR | GPU p50 change | Quality | Cost | Gate |
| ---: | ---: | ---: | ---: | ---: | ---: | :---: | :---: | :---: |
| 937  | -2.0021 | -0.003702 | +0.002277 | +0.001760 | -3.82% | fail | fail | fail |
| 1,203 | -0.3378 | -0.000477 | -0.000293 | +0.000229 | -2.24% | fail | fail | fail |
| 1,471 | -0.2223 | -0.000373 | -0.000562 | +0.000346 | -4.61% | fail | fail | fail |
| 1,737 | +3.7861 | +0.000845 | -0.002889 | -0.000117 | -6.39% | pass | fail | fail |

The highest-budget row is the only quality pass, but it is 6.39% slower than
meshoptimizer. No row is a Pareto improvement.

## Reproduction and receipts

Candidate generation (Linux binary in the D-drive WSL distro):

```text
mmgeo out/armchair-quality-frontier-20261210/source_fair.ply \
  --out out/tier-maximum-armchair-20261204 --mode dag --levels 10 --ratio 0.7 \
  --target-ratio-cut 0.35,0.45,0.55,0.65 --cluster-verts 128 --cluster-tris 128 \
  --dag-group 8 --tier maximum --dump-format ply --write-dag 1 --write-json 1
```

Hardware capture and gate audit:

```text
python tools/mmgeo/bench_multiview_quality_floor_gpu.py ...
python tools/mmgeo/audit_tier_hardware_screen.py \
  --receipt out/tier-maximum-armchair-20261204/multiview_hardware.json \
  --output out/tier-maximum-armchair-20261204/gate.json
```

| Artifact | SHA-256 |
| --- | --- |
| DAG JSON | `08691CAE72C532167B9EFAB5FA0D21A2DD9988B5AFE4E8F9C7A3DEFDC94D14EF` |
| DAG MMB | `99D68A38213A1FE366FEFC66D30EBB7D89A0E7F2CE7F2674E0FCA165089A1544` |
| Hardware receipt | `687F4FEA8819F527E33FA3674A7DD5F0F64CF8CC8DC7EB71F0D8E951032DB9ED` |
| Gate receipt | `18060F745A22D1477103440A107A2AC21A2C84BCF7FF06996DC893E00D709B28` |
| Audit script | `B546B7C9AE4FCD8996E571D22B366A03597FE059D18258B4E40D656C8ECD62DE` |

The capture used Intel Iris Xe Graphics, D3D12 driver `31.0.101.4502`. The
measurement is an offscreen GPU pass, not complete-frame time, phone evidence,
power, or a held-out confirmation result.
