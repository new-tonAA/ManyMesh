# Threshold-cut software quality curve

This is a bounded quality-only calibration for the selector prototype. It
uses one pirate development asset and one camera. The renderer is Vulkan
llvmpipe in WSL, so the receipt contains no valid hardware performance claim.

## Geometry and render setup

`mmgeo` built a 180-node DAG from the 5,010-triangle pirate source. It exported
three legal screen-error cuts and two uniform-ratio controls. Every image was
rendered by the existing WSL `mm_bench` at 256x256, with eye `(0, 0.951,
2.640)`, target `(0, 0.951, 0)`, one view, fixed timestep, and shadows off.
The full source OBJ is the image reference.

## Quality result

| Cut | Faces | PSNR (dB) | SSIM | LDR-FLIP | Silhouette XOR |
|---|---:|---:|---:|---:|---:|
| screen error 8 px | 3,034 | 20.9329 | 0.895308 | 0.095183 | 0.4288% |
| screen error 12 px | 2,738 | 20.8232 | 0.890630 | 0.096340 | 0.6760% |
| screen error 16 px | 2,700 | 20.8193 | 0.890313 | 0.096362 | 0.6836% |
| uniform ratio 0.55 | 2,756 | 20.8241 | 0.890756 | 0.096378 | 0.6607% |
| uniform ratio 0.60 | 3,006 | 20.8347 | 0.892869 | 0.095867 | 0.5569% |

The curve is a calibration receipt, not a win: it has one asset, one view, no
held-out split, and software rendering. It does show that the selector can
generate legal candidates whose image metrics are scored by the same pipeline.
The next step is to collect these metrics over held-out views and attach the
result to per-node cost/quality receipts rather than selecting from a geometric
proxy alone.

## Reproduction

The DAG build used:

```sh
/root/ManyMesh-build/tools/mmgeo/mmgeo pirate.obj --mode dag \
  --target-ratio 0.55 --screen-error-cut 8,12,16 \
  --target-ratio-cut 0.55,0.60 --dump-format ply --dump-obj 0 \
  --oracle-swaps 0 --oracle-composites 0 --write-dag 1 --write-json 1
```

The scoring command is recorded in
`tools/mmgeo/score_quality_curve.py`. The device was Mesa llvmpipe 26.0.8-1ubuntu0.3
(LLVM 21.1.8); `mm_bench` reported no GPU samples.

| Artifact | SHA-256 |
|---|---|
| DAG graph | `8408424a963d541001c44e4482b2463b96d375588e5930991287b94d87cc4134` |
| Scoring script | `218dd7285057ac53fc369141ddc32e1eb793f18637109932695a2d44f3fa5bda` |
| Quality receipt | `9d813021dd28db38fefe5c92674774de6a63870eea2b7eae51b5eb90e8e28120` |
| Reference PNG | `5d780a5f455804271daf9003d89a7d6e5c78d6f7873ebed371204195e1d12681` |

