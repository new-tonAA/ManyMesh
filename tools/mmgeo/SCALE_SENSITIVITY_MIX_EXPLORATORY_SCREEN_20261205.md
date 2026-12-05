# Scale/sensitivity mixed-LOD exploratory screen (2026-12-05)

## Decision

The scale-threshold controller produces a useful local performance signal, but
it is **not yet a passed method**. On a dense 200-instance mixed-scale scene,
coarsening instances at authored scale `<= 0.48` while keeping
`StainedGlassLamp` at source produced a 5.0--6.0% lower mean GPU p50 in two
long repeats, with a 0.0083 dB mean PSNR loss and a 0.000050 mean LDR-FLIP
increase. The exclusion list was chosen after the short development sweep, so
this is a post-hoc exploratory arm rather than a frozen generalization result.
The next valid experiment must derive the sensitivity decision on a calibration
split and apply it once to untouched assets.

This is a quality-constrained LOD allocation control, not a novelty claim. It
uses the existing meshoptimizer v1.3 cluster-depth-2 geometry and changes only
which instances use source versus cluster2. No `.mmb` format or renderer API
change was made.

## Frozen measurement conditions

- Scene: 200 instances of the existing `mixed-scale` asset set, placed on a
  fixed 18x13 world-space grid. The scale sequence is deterministic:
  `0.42 + 0.78 * ((index * 37) mod 101) / 100`.
- Policy: use cluster2 when scale `<= 0.48`, except `StainedGlassLamp`, which
  remains source in this exploratory arm. The resulting policy has 15 indexed
  draws versus 8 source draws.
- Reference: full source geometry, 4x MSAA at 2x resolution, linear-light 2x
  box reduction. Candidate uses the same 4x MSAA output path.
- Hardware: Intel Iris Xe Graphics, D3D12, driver `31.0.101.4502`, 1280x720
  output, three fixed eyes, 48 frames and five timing batches.
- Metrics: mean p50/p95 GPU pass time, PSNR, SSIM, LDR-FLIP, and silhouette XOR.
  CPU selection, upload, presentation, power, and phone behavior are not
  measured.

## Long-repeat result

| Repeat | Source p50 (ms) | Mixed p50 (ms) | GPU delta | PSNR delta | SSIM delta | FLIP delta | Silhouette delta |
|---|---:|---:|---:|---:|---:|---:|---:|
| A | 12.077691 | 11.472179 | −5.013% | −0.008298 dB | −0.0000446 | +0.0000501 | +0.0000213 |
| B | 12.283533 | 11.543646 | −6.024% | −0.008298 dB | −0.0000446 | +0.0000501 | +0.0000213 |

The quality changes are inside the current development margins, but the two
timing repeats are not an asset-level confidence interval and the policy was
not selected blindly. Therefore this does not pass the SIGGRAPH gate or support
a mobile claim.

## Reproduction

```powershell
python tools/mmtrain/bench_scale_quality_floor_mix.py `
  --manifest out/geometry-refinement-pilot/motion-96.json `
  --meshes out/geometry-refinement-pilot/motion-meshes `
  --stock out/mixed-scene/stock `
  --shader-root out/deps/bevy-smaa `
  --out out/scale-quality-floor-mix-dense200-stained-excluded-long-a-20261205.json `
  --frames 48 --batches 5 --dense-count 200 --thresholds 0.48 `
  --exclude-coarse-assets StainedGlassLamp
```

The same command with output suffix `long-b` produced repeat B. Artifact hashes:

| Artifact | SHA-256 |
|---|---|
| Benchmark script | `d307a4b76cec5ade071780394359c016961d6ecb21dc590e427a1d67259b7cba` |
| Long repeat A | `21667e2b2148f297aafa1ea049a1beedd2f1e4a7e7837a359bc510ac42fb4cf` |
| Long repeat B | `512a05009df545aca7f1774235a8e681f90b371304a427515ff68ed7eb3f10d` |

The short threshold sweep, the unexcluded control, and all raw receipts remain
under ignored `out/` paths. The next screen must use an independent
calibration/confirmation split and an automatic sensitivity-derived exclusion;
manually naming another asset after seeing its score is not admissible.
