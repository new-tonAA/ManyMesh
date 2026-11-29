# Equal-GPU-budget geometry versus reconstruction screen

Status: **post-hoc desktop screen; one configuration advances to a fresh local
capture, not to mobile or paper claims.**

## Question and measurement

At roughly matched GPU pass time, does a topology-eligible reduced-geometry
render with 4x MSAA improve image quality over full-source native, MSAA, SMAA,
or half-resolution upscaling?

This reanalyzes the existing three-scene, 720p Iris Xe/D3D12 quality and timing
receipt. It uses all 9 scene-view units and compares only geometry modes in
their recorded exact, near, or edge eligibility cohorts. Pairs match when
median per-frame GPU time is within 5%; the analyzer retains all 72 timings per
arm and records p50/p95. The strongest source-only control in the matching
band is chosen by lowest FLIP, then highest PSNR and SSIM. All pairwise results
remain in the receipt. An all-metric win requires ΔPSNR ≥−0.10 dB, ΔSSIM
≥−0.001, and ΔFLIP ≤−0.0001.

The 5% rule is a post-hoc analysis rule, and this is development data rather
than an untouched experiment. It is not an equal **complete-frame-time** result:
the timestamps measure GPU passes and omit CPU selection, submission, loading,
and presentation.

## Result

There are 38 topology-eligible geometry/source pairs within the GPU-time band;
25 satisfy the all-metric margins against their paired source mode. Against the
best matched source-only mode per view, 18 of 38 pairs pass. Most configurations
do not clear the predeclared layout-level screen:

| Eligibility / geometry mode | Matched views | All-metric wins vs best source | Median GPU-time ratio | Median ΔPSNR | Median ΔSSIM | Median ΔFLIP | Screen |
|---|---:|---:|---:|---:|---:|---:|---|
| Exact / `exact-match-qem-msaa4` | 9 | 4 | 0.974 | +0.442 dB | +0.000824 | −0.000068 | Fail: FLIP regressed in one scene |
| Exact / `exact-cluster2-msaa4` | 8 | 5 | 0.990 | +2.477 dB | +0.000864 | −0.000591 | Fail: FLIP regressed in one scene |
| Near / all three modes | 0 | 0 | — | — | — | — | No GPU-time-matched pair |
| Edge / `edge-match-qem-msaa4` | 7 | 3 | 0.968 | +3.191 dB | +0.006397 | −0.000067 | Fail: only one layout passes |
| Edge / `edge-cluster2-msaa4` | 7 | 6 | 0.980 | +5.063 dB | +0.009445 | −0.001040 | Passes the local screen in two layouts |

The edge-matched cluster cut has all-metric wins on all three `display-wall`
views and two of three `layered-aisles` views. It also has one matched view in
`mixed-scale`; that single view wins but cannot pass the layout rule. The
`layered-aisles` first view is a counterexample: against source MSAA at 0.98×
the GPU time, geometry is −0.130 dB PSNR and FLIP is worse by 0.000519. The
other two views match SMAA and improve all three metrics. Across the matched
views, GPU-time ratios range from 0.953 to 1.049. These results nominate this
one edge-cluster configuration for a newly frozen capture; they do not show a
general geometry-over-AA advantage.

The `exact-cluster2` configuration also improves several views, but its
display-wall FLIP median regresses. No near-budget pair exists, so near-budget
quality remains unmeasured. Keep all of these failures and eligibility gaps in
the result file.

## Limits and next gate

This is an offscreen WebGPU 0.33.0 flat-grayscale raster test on one Iris Xe
desktop, with 13 reused assets spread across overlapping synthetic layouts.
The layout/view units are correlated; there is no asset-level uncertainty
estimate, full Filament material evaluation, complete-frame timing, mobile
measurement, or user study. It is neither a fresh capture nor a method
novelty result.

The original preparation wrapper named by the receipt,
`bench_scene_face_budgets.py`, is absent from the current worktree. The tracked
shared renderer `bench_mixed_scenes.py` does match the hash in the face-budget
receipt, but its source/QEM/parts PLY exports and original mesh manifest are
missing, so the old raster capture cannot be replayed from current inputs. The
reanalysis itself is reproducible from the pinned JSON receipt and tracked
analyzer. See the [2026-11-28 replay preflight](EQUAL_GPU_BUDGET_GEOMETRY_VS_AA_REPLAY_PREFLIGHT_20261128.md).
Before using the screen to justify a mobile test, recreate the promising
edge-cluster2/SMAA comparison with a tracked capture script, freeze a wider
asset/view set and randomization, then measure complete GPU and CPU frame costs.
If that local reproduction loses its quality/cost signal or violates topology
eligibility, close this direction before device testing.

## Artifacts and hashes

- [Frozen analysis protocol](EQUAL_GPU_BUDGET_GEOMETRY_VS_AA_20261127_PROTOCOL.md)
- [Analyzer](analyze_equal_gpu_time_geometry_vs_aa.py)
- [Per-pair result JSON](EQUAL_GPU_BUDGET_GEOMETRY_VS_AA_20261127_RESULT.json)
- [Replay-input preflight](EQUAL_GPU_BUDGET_GEOMETRY_VS_AA_REPLAY_PREFLIGHT_20261128.md)
- Original local input: `out/mixed-scene/face-budgets-720p.json`

SHA-256:

- Protocol: `dce22c76fb82b7c7ef5e41dee0d501be403b163689add88da9a695df3eb7f310`
- Analyzer: `f2a0ce1056baa76883aceccbc2432044f194db0d1c8a2baede4e527beab1c4c4`
- Input receipt: `db50bc1dfc445521befd6ab8f856a1f2ef697afd89d7921c72ee2f116f14a07b`
- Per-pair result: `cb1ce7c28879cfe3ea6e33dbd376f2757f4342de753f99b0275f78f8187d5ff4`

Reproduce the analysis from the repository root:

```powershell
python tools/mmtrain/analyze_equal_gpu_time_geometry_vs_aa.py `
  --input out/mixed-scene/face-budgets-720p.json `
  --output out/equal-gpu-budget-geometry-aa-20261127/result.json
```
