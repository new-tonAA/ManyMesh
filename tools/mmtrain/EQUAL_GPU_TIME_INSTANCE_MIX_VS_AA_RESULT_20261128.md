# Equal-GPU-time per-instance LOD mix screen

Status: **10% mix is closed under the stronger geometry-control cost check.**
The original screen passed only its source-reconstruction advancement rule;
the post-hoc QEM/meshoptimizer audit found no equal-time pairs. This is a local
desktop result on reused development assets, not a method win, mobile result,
perceptual-preference study, or SIGGRAPH contribution.

## Decision

The 10% target (actual face reductions 10.3%–14.2%) produced seven view-level
matches within the frozen ±5% GPU-pass-time band against source-only
reconstruction controls. Five of the seven passed all frozen PSNR, SSIM, and
LDR-FLIP margins against the best time-matched source arm. Two layouts met the
pre-registered rule of at least two passing views, with no qualifying layout
showing a median FLIP regression. This passed the source-only advancement rule,
but the stronger QEM/meshoptimizer time audit below found no eligible pairs and
closes this mix for the current budget and scene setup.

This result does not show a win over full-source 4x MSAA. A separate
post-hoc diagnostic compared the mix directly with source 4x MSAA in all nine
views: only two were within the frozen time band. Both met the PSNR and SSIM
non-regression margins, but neither met the frozen FLIP improvement threshold
of 0.0001; their FLIP deltas were -0.0000008 and -0.0000082. The other seven
views were over 5% faster, so their quality is not eligible for an equal-time
conclusion. All five passing rows in the primary screen compare against native
rendering or half-resolution cubic reconstruction. This is not a demonstrated
quality win over MSAA. The direct-arm review is post-hoc and descriptive; see
the [diagnostic script](analyze_instance_mix_vs_full_source_msaa_diagnostic.py)
and [nine-view output](equal_gpu_time_instance_mix_msaa_diagnostic_20261128.json).

A second post-hoc audit compared the same 10% mix to the captured same-scene
QEM and whole-mesh meshoptimizer arms. None of the nine views matched either
control within the frozen ±5% GPU-pass-time band. The mix took 2.32–2.84× the
QEM time (median 2.75×) and 2.34–2.85× the meshoptimizer time (median 2.72×).
Therefore equal-time quality against these stronger geometry controls is
**unavailable**; unpaired image scores are not ranked. This closes the 10% mix
as a candidate for advancement on the current budget and scene setup. The audit
is post-hoc on the existing capture, not an independent experiment. See the
[audit script](analyze_instance_mix_vs_mesh_simplifiers.py) and [per-view
receipt](equal_gpu_time_mix_vs_simplifiers_diagnostic_20261128.json).

This signal is narrow. The display-wall mix matches two views against
half-resolution cubic reconstruction and one against 4x MSAA; the latter fails
the quality margins. The layered-aisles mix has only one match, against native
source rendering. The mixed-scale matches include two views against native and
one against 4x MSAA. In particular, the large gains against half-resolution
cubic reconstruction should not be read as beating stronger geometry controls:
this experiment asks whether a standard mixed-detail scene can use its GPU
budget to preserve image quality versus source-only reconstruction, not whether
the LOD rule is novel or better than QEM/meshoptimizer at equal faces.

The 20% target matched only three views, all in display-wall; it fails the
frozen multi-layout gate and is closed for this budget variant. The 30% target
matched zero views, so it has no equal-time quality decision. Its image scores
must not be ranked as wins or losses.

## Matched 10% results

| Layout / view | Best matched source arm | Mix p50 (ms) | Source p50 (ms) | Δ PSNR (dB) | Δ SSIM | Δ LDR-FLIP | All margins |
|---|---:|---:|---:|---:|---:|---:|---|
| display-wall / 0 | source 4x MSAA | 1.8552 | 1.9397 | +0.0088 | +0.000002 | -0.000001 | Fail |
| display-wall / 1 | source cubic | 1.8431 | 1.8866 | +9.8953 | +0.019020 | -0.009769 | Pass |
| display-wall / 2 | source cubic | 1.8711 | 1.9208 | +9.5458 | +0.018281 | -0.009415 | Pass |
| layered-aisles / 1 | source native | 1.7619 | 1.8095 | +7.4511 | +0.006547 | -0.001857 | Pass |
| mixed-scale / 0 | source native | 2.3892 | 2.2796 | +7.6981 | +0.010458 | -0.003544 | Pass |
| mixed-scale / 1 | source native | 2.3875 | 2.2774 | +7.5360 | +0.009882 | -0.003196 | Pass |
| mixed-scale / 2 | source 4x MSAA | 2.6455 | 2.7594 | +0.0001 | +0.000007 | -0.000008 | Fail |

The per-view table follows the frozen choice rule: among time-matched source
arms, choose lowest FLIP, then highest PSNR, then highest SSIM. The pass margins
are ΔPSNR ≥ -0.10 dB, ΔSSIM ≥ -0.001, and ΔFLIP ≤ -0.0001. Every matched pair,
including non-selected source arms, is retained in the machine-readable
analysis. "Fail" means the row missed at least one strict improvement margin;
the two source-4x-MSAA rows passed PSNR/SSIM non-regression margins and had
small FLIP improvements that were below the frozen effect threshold.

## Budget and scope

| Candidate | Actual face reduction by layout | Matched views | Passing views | Layouts meeting gate | Disposition |
|---|---|---:|---:|---:|---|
| 10% target | 14.21%, 10.26%, 12.70% | 7 | 5 | 2 | Advance to held-out development screen |
| 20% target | 23.68%, 20.52%, 22.06% | 3 | 3 | 1 | Close this budget variant |
| 30% target | 32.63%, 30.79%, 31.07% | 0 | N/A | 0 | Budget mismatch; no quality decision |

The capture used nine reused CC0 development assets in three overlapping
layouts and nine views at 1280×720 on Intel Iris Xe/D3D12. Each measurement
contains three batches of 24 GPU timestamp samples. It uses a flat grayscale
shader and a 2x-rendered 4x-MSAA source reference resolved to 1280×720. Timing
is the offscreen GPU pass only; it excludes CPU selection, asset loading,
submission, presentation, power, and mobile hardware. Views and layouts are
not independent asset samples. No asset-bootstrap confidence interval,
LPIPS, full-color shading result, or human preference was measured.

The per-instance budget allocator is a conventional deterministic control.
It chooses instances by face savings before capture, without using views,
quality, or timing. This screen does not establish a new simplification
method. The later same-capture audit found no equal-time pair against QEM or
meshoptimizer, so the 10% mix is closed for this budget and scene setup. Reopen
it only with a new budget/scene design that first establishes equal-time
eligibility against the strong geometry controls. Do not proceed to confirmation
assets, a phone, or production integration on the current result.

## Reproduction and hashes

Frozen protocol: [prospective specification](EQUAL_GPU_TIME_INSTANCE_MIX_VS_AA_PROSPECTIVE_20261128.md).
The full raw capture and selection preflight remain in the local ignored `out/`
directory (75 MB each). The checked-in [compact capture receipt](equal_gpu_time_instance_mix_capture_20261128.json)
retains all per-view, per-mode metrics and 72 timing samples, together with
selection and topology metadata; [analysis output](equal_gpu_time_instance_mix_analysis_20261128.json)
can be regenerated without the large raw files. To rebuild the compact receipt
from the original raw capture and rerun analysis:

```powershell
$env:PYTHONPATH = (Resolve-Path 'out/manymesh-research-pydeps-20261123').Path
python -m py_compile tools/mmtrain/analyze_equal_time_instance_mix_vs_aa.py
python tools/mmtrain/compact_equal_time_instance_mix_receipt.py
python tools/mmtrain/analyze_equal_time_instance_mix_vs_aa.py
python tools/mmtrain/analyze_instance_mix_vs_full_source_msaa_diagnostic.py
```

| Artifact | SHA-256 |
|---|---|
| Frozen protocol | `53bfeacec3b1aab131d78d6c2ccda09a03c4a8ef2b3621a5a096a67107663002` |
| Input preflight | `1c06d6eaefeb2c6931d14684999dad47f92fbeddeab93b33c19d37845a89e5f0` |
| Capture script | `d8c35a7970e825552025116b18cf538c94acd809200e08359ce52e31d49c2c41` |
| Raw capture receipt | `4a1ba34dce4a3a54cb9a730e64770f00c2feda3bdb4d7a397057e65cd2a4aba1` |
| Compact checked-in capture receipt | `5dba9ac7f5ec918c2dd0fd94db79a7982d1a984c22e49bb99e3666eedc7a4fbb` |
| Compact receipt exporter | `3e4e72f9b103c4cf5a2a453a3b71f0789f62bbe6d52865550000c873a8a20fba` |
| Analyzer script | `730dcae434f70f6ddada7496f98e4a52f0ba2dd6010d389d73eef49a5560e480` |
| Analyzer output | `6991a5a89b6f3faeed91f4c72683573a95e59157463dc3f34ca315f27b589182` |
| Direct-MSAA diagnostic script | `b6f464c0b3fdbf6992c2f17094056d4f332224fd879cc1cca43eacc2170e758a` |
| Direct-MSAA diagnostic output | `b6b13cb931aa417e4cef2e4c3d80e6217a1caf3411cfd2551d64094abd87cd26` |

The protocol's pre-capture status records its state when frozen. This dated
result records the later completed capture; the protocol is left unchanged to
preserve its hash.
