# Thingi10K six-model matched-face screen (2026-12-19)

## Decision

The current ManyMesh chain setting does not pass a general quality-cost gate against the pinned meshoptimizer `LockBorder` control. Across six topology-eligible development assets and 24 fixed views per asset, ManyMesh averaged **-3.210 dB PSNR** (95% paired asset-bootstrap CI [-8.551, -0.016]) and was higher on only 2/6 assets. The interval is below zero. Mean SSIM, LDR-FLIP and silhouette XOR were mixed and their intervals cross zero. The narrow GPU draw pass averaged **-2.53%** for ManyMesh (95% CI [-6.84, +0.10]); the interval includes zero and the measurement is not full-frame cost. This configuration is closed as a general advantage; this result neither establishes a new algorithm nor rejects all future methods.

## Frozen comparison

- Eight licensed Thingi10K train/validation assets were selected before rendering scores; no test-split asset was used. Original STL SHA-256 and license are in the raw JSON.
- ManyMesh was built from each welded source PLY with `--mode chain --levels 2 --ratio 0.11182 --target-error 1000 --quality-gate 1 --lock-border 1 --dump-format ply --write-json 1`.
- For each asset, meshoptimizer was asked for exactly the realized ManyMesh face count with `LockBorder`; candidate topology and exact source-boundary preservation were audited before any image scoring.
- Six pairs passed both topology audits. Assets 84757 and 94990 were excluded because the meshoptimizer control failed the strict topology audit; they remain recorded in the raw receipt.
- Rendering used the original STL surface represented by exact-float32-welded indexed PLY as reference, identical source bounds and camera per arm, flat face normals, 512x512, 4x MSAA, 24 fixed orbit directions, Intel Iris Xe / D3D12 (driver 31.0.101.4502). Metrics are PSNR, SSIM, LDR-FLIP (lower is better) and silhouette XOR (lower is better).
- The image metrics average 24 correlated views within each asset. Uncertainty resamples assets (n=6), not views: 200,000 paired percentile bootstrap samples, seed 20261219. Per-view raw metrics and timings are preserved in the JSON receipt.
- GPU time is the median of 32 query frames in each of two order-reversed sweeps per view. It measures this offscreen draw pass only; it excludes full-frame work, CPU preparation, and asset loading.

## Per-asset results

Deltas are ManyMesh minus meshoptimizer. For PSNR and SSIM, positive favors ManyMesh; for LDR-FLIP and silhouette XOR, negative favors ManyMesh. GPU p50 is ManyMesh / meshoptimizer in milliseconds.

| Asset | Source faces | Matched faces (retention) | PSNR dB | SSIM | LDR-FLIP | Silhouette XOR | GPU p50 ms | GPU delta | Build |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 104559 | 47,330 | 5,282 (11.16%) | +0.713 | +0.00554 | -0.00262 | -0.00096 | 0.3723 / 0.3731 | -0.89% | 65.2 s |
| 32770 | 37,884 | 4,228 (11.16%) | -0.201 | -0.00003 | +0.00006 | +0.00001 | 0.3095 / 0.3085 | +0.21% | 57.3 s |
| 59301 | 11,716 | 1,294 (11.04%) | +0.039 | -0.00012 | -0.00010 | -0.00004 | 0.3243 / 0.3236 | +0.55% | 16.8 s |
| 73858 | 8,748 | 950 (10.86%) | -1.636 | -0.00598 | +0.00281 | +0.00047 | 0.3352 / 0.3340 | -0.01% | 8.8 s |
| 741525 | 21,370 | 2,042 (9.56%) | -2.072 | -0.00236 | +0.00110 | +0.00005 | 0.3423 / 0.3493 | -2.06% | 26.4 s |
| 97859 | 30,264 | 1,612 (5.33%) | -16.103 | -0.08783 | +0.05457 | +0.00770 | 0.3962 / 0.4401 | -12.98% | 50.4 s |

The realized retention varies because the chain sometimes stops well above or below the nominal 11.182% request; the exact realized face count is used for the paired control and all counts are reported. This particularly affects asset 97859 (5.33% retention), so the pooled average should be read as a screen of this frozen chain behavior, not a single uniform retention experiment.

### Post-hoc leave-one-asset sensitivity

Because asset 97859 has the most severe retention shortfall and the largest
negative PSNR delta, a descriptive leave-one-asset-out check was computed from
the six asset means in the raw receipt. This was not pre-registered and is not
a replacement for the primary pooled result or an additional confirmation
test. The mean PSNR delta remains negative in all six subsets (n=5): omitting
104559, 32770, 59301, 73858, 741525, or 97859 gives -3.995, -3.812, -3.860,
-3.525, -3.438, and -0.632 dB, respectively. ManyMesh wins PSNR on only 1–2
of the five remaining assets in each subset. Thus 97859 materially increases
the magnitude of the pooled regression, but it does not account for its sign.
The corresponding mean draw-time delta ranges from -3.15% to -0.44%; these
descriptive means still do not establish a full-frame performance advantage.

The calculation is reproducible from `summary.assets[*].metrics.psnr_db.delta_manymesh_minus_meshoptimizer`
and `summary.assets[*].time_ms.delta_percent` in the adjacent JSON receipt by
averaging each field after omitting one asset at a time.

## Interpretation and limits

The six-model result does not show a quality win that justifies the measured draw-time difference. PSNR favors meshoptimizer under this cohort; the other image metrics do not provide a stable alternative ranking. The measured speed change is small, noisy and limited to one draw pass. No human preference test, mobile device, temporal sequence, full-frame cost, payload-byte comparison or independent held-out confirmation is included. The asset cohort is development data.

The two excluded meshoptimizer outputs are budget-eligible but topologically ineligible; they are not quality failures. The topology audit does not test self-intersections. PLY output size is not presented as compressed payload size.

## Reproduction and provenance

- Raw protocol, per-view metrics and image hashes, face counts, complete topology audit receipts, source licenses/hashes, binary and source hashes: [raw JSON receipt](thingi10k_8_model_matched_budget_raw_20261219.json).
- Image capture runner: [`bench_manymesh_transfer_orbit.py`](bench_manymesh_transfer_orbit.py); meshoptimizer implementation: [`meshopt_simplify.cjs`](meshopt_simplify.cjs). The local meshoptimizer PLY adapter and strict topology audit used in this run are included in the result snapshot; see their tool hashes in the receipt.
- `mmgeo` SHA-256: `2a6552eff7f14959dff6af7e1bf3e5b1e3976d696a4c0c1257e728d0f07cac15`. It was built from repository HEAD `dc649f3daddcaddd3dc0ff9a28016347f31f0e18` with a dirty worktree. The exact nine compiled-source files and six run-specific tools are included in this archive and pinned by SHA-256 in the receipt; the image capture itself was not rerun from a clean checkout.
- **Local reproducibility recheck (2026-12-19):** all nine compiled-source files and six tool files listed in the receipt match the current worktree hashes. In WSL, `cmake --build /root/ManyMesh-build --target mmgeo --parallel 2` reported no work, and the existing binary hash matched the recorded SHA-256 exactly. The current-source `test_manymesh` binary also ran 117 tests: 116 passed, one optional HTTP integration test was skipped because its URL was unset, and zero failed. This local recheck matched the archived source hashes and binary before publication; the image captures were not rerun from a clean checkout.
- Original STL files and generated geometry/captures are local under ignored `out/thingi-multimodel-screen-20261219/`; the raw JSON receipt preserves per-view metrics and image hashes, not PNG files.

No production API, file format, or mobile claim follows from this experiment. The image captures and licensed source assets remain local under ignored `out/`; the JSON receipt records their hashes and per-view metrics. This archive pins the compiled source and run-specific tools, but does not include the captures or redistribute the assets.
