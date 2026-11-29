# Contour-priority QEM: 18-asset development validation

Status: **frozen before scoring**. This is a replication/validation screen for
one fixed heuristic, not independent confirmation and not a novelty claim.
The 18 meshes were used in an earlier ManyMesh/QEM/meshoptimizer baseline
study. They were not used in the three-asset contour-priority preflight or the
seven-asset Khronos contour study. The 30-model Poly Haven confirmation pool
remains untouched.

## Question and decision

Does the already-fixed `lambda=1` contour-frequency multiplier improve image
quality over the same current `ProgressiveQEM` implementation at identical
face counts across the remaining 18 Poly Haven development assets? The only
primary comparison is contour-priority QEM versus plain QEM. No parameter
tuning or asset exclusion is allowed after scoring begins.

An asset is eligible only if both arms reach the exact frozen face count and
pass the existing manifold/edge-topology audit with the source's directed
boundary preserved. If fewer than 12 assets are eligible, the screen is
inconclusive for quality. Otherwise, advance only to a new stronger-control
development comparison if all conditions hold:

- equal-family mean LDR-FLIP delta (contour minus QEM) is at most `-0.0001`,
  and the 95% source-family bootstrap interval's upper endpoint is below zero;
- pooled-MSE PSNR delta is at least `-0.10 dB`;
- mean SSIM delta is at least `-0.001`;
- mean silhouette-XOR fraction delta is at most `+0.0001`.

A failure closes this `lambda=1` configuration. A pass does not establish a
contribution and does not permit scoring the reserved confirmation pool.

## Frozen assets and method

The machine-readable [manifest](contour_priority_qem_polyhaven_18_validation_20261128.json)
pins 18 CC0 Poly Haven `reference.obj` files, source hashes, source face counts,
the exact face targets from the earlier matched-face screen (near 50% retention),
and source-family groups. The three assets already
scored in the current preflight (`crystalline_iceplant`, `food_apple_01`, and
`rock_09`) are excluded before scoring. Their source-family groups do not
overlap the 18-asset set.

For each input, normalize into the source's unit-radius frame and weld exact
coincident positions as in the preflight. Compute importance from 64 fixed
Fibonacci-sphere directions. A vertex is marked in a direction when it touches
an edge whose two incident faces have opposite facing signs. Multiply each
QEM queue cost by `1 + max(endpoint importance)` and propagate the larger
importance to the surviving endpoint. The control uses the same current QEM,
placement candidates, legality checks, and boundary locks with no multiplier.
The multiplier and all camera/metric code are frozen at `lambda=1`.

## Views and image metrics

Render every eligible asset against its complete source geometry at 192x192,
12 fixed view directions and orthographic scales 1.0 and 0.55. Use the same
fixed light, flat-shaded CPU rasterizer, and four coverage samples per pixel
for reference and both candidates. Report all 24 paired views and every asset.
The primary metric is LDR-FLIP at 67 pixels/degree; also report pooled-MSE
PSNR, SSIM, and binary silhouette XOR. These are static CPU-rendered
development metrics, not hardware MSAA, a phone result, or a preference study.

Aggregate views within each asset, assets within each source-family group,
then bootstrap the family groups (10,000 draws, seed `20261128`). Views and
assets within one family are not independent samples. Keep per-view values and
all topology exclusions in the receipt.

## Reproduction and limits

Run the manifest freezer before scoring, then run the frozen scorer with the
same Python dependencies used by the preflight:

```powershell
$env:PYTHONPATH = 'out/manymesh-research-pydeps-20261123'
python tools/mmtrain/freeze_contour_priority_validation.py `
  --output tools/mmtrain/contour_priority_qem_polyhaven_18_validation_20261128.json
python -m py_compile tools/mmtrain/run_contour_priority_validation.py
python tools/mmtrain/run_contour_priority_validation.py `
  --manifest tools/mmtrain/contour_priority_qem_polyhaven_18_validation_20261128.json `
  --out-dir out/contour-priority-validation-20261128
python tools/mmtrain/summarize_contour_priority_validation.py `
  --manifest tools/mmtrain/contour_priority_qem_polyhaven_18_validation_20261128.json `
  --run-dir out/contour-priority-validation-20261128 `
  --output tools/mmtrain/contour_priority_qem_polyhaven_18_validation_RESULT_20261128.json
```

The final result path is distinct from the frozen input-manifest path so that
summarization cannot overwrite the manifest.

The cohort is conditioned on earlier source-topology and exact-face checks and
was previously used for a baseline quality study. This screen therefore
cannot support asset-generalization claims. There is no MSAA/SMAA/upscaler,
meshoptimizer arm, GPU timing, dynamic sequence, or human evaluation here. A
pass would require a newly frozen, stronger-control development protocol
before any use of the reserved confirmation pool.
