# Attribute-preserving FSR1 directional estimator gate

Status: **all-arm gate failed; stop before optimizer updates.** Four of five
arms passed the frozen directional-estimator thresholds. The 6,546-face Poly
Haven QEM control did not. This is a derivative-fidelity result, not a mesh
quality comparison.

## Protocol and verified inputs

The experiment used two reused development assets: Thingi10K item 84736 at
5,290 faces (ManyMesh and meshoptimizer), and Poly Haven
`crystalline_iceplant` at 6,546 faces (ManyMesh, meshoptimizer, and
boundary-locked QEM). The reference was the separately captured original
full-source mesh for each asset, not a DAG cut.

The geometry-only preflight serialized and re-read all 320 signed OBJ variants
while retaining UV and material records and recomputing Poly Haven face
normals. All five arms had 32 legal direction pairs. Epsilon was reduced as
needed without relaxing the normal/displacement rules; the smallest adjusted
epsilon was 0.0001464 source radii, above the 0.0001 floor.

Fresh source and base frames were captured with the pinned Filament renderer.
All five CPU FSR1 versus Filament FSR1 parity checks passed. The 640 candidate
captures contain 7,680 hashed frames; all capture and camera hashes passed an
independent audit. Each arm's score uses 32 direction-level derivatives,
averaging views 0–7 within a direction. Views 8–11 were rendered as part of
each camera ring but were not opened or used for statistics.

The renderer is Vulkan llvmpipe in the approved WSL2 `ManyMesh-Ubuntu-D`
environment. These are software-renderer development measurements, not GPU or
mobile performance evidence.

## Base parity

| Arm | Mean RGB RMSE | Max view RMSE | Mean RGB correlation | Pass |
| --- | ---: | ---: | ---: | --- |
| Thingi10K ManyMesh | 0.004148 | 0.004945 | 0.999078 | Yes |
| Thingi10K meshoptimizer | 0.003732 | 0.004593 | 0.999233 | Yes |
| Poly Haven ManyMesh | 0.001454 | 0.001992 | 0.997862 | Yes |
| Poly Haven meshoptimizer | 0.001888 | 0.002133 | 0.996170 | Yes |
| Poly Haven QEM | 0.001864 | 0.002296 | 0.996263 | Yes |

## Directional gate

The frozen thresholds were Spearman rho >= 0.50, direction-bootstrap 95%
lower bound > 0 from 2,000 resamples, and sign agreement >= 70%.

| Arm | Spearman rho | Bootstrap 95% lower | Sign agreement | Pass |
| --- | ---: | ---: | ---: | --- |
| Thingi10K ManyMesh | 0.878 | 0.615 | 90.6% | Yes |
| Thingi10K meshoptimizer | 0.956 | 0.889 | 96.9% | Yes |
| Poly Haven ManyMesh | 0.652 | 0.342 | 75.0% | Yes |
| Poly Haven meshoptimizer | 0.784 | 0.620 | 93.8% | Yes |
| Poly Haven QEM | 0.295 | -0.109 | 50.0% | No |

Because the QEM arm failed, the predeclared all-arm rule stops this FSR1
optimizer configuration before constructing any update. No candidate quality,
PSNR, SSIM, FLIP, silhouette, held-out, or user-preference score was measured.
The four passing arms only show that their CPU-FSR1 gradients predict local
training-loss direction under this renderer and these reused assets. They do
not show that optimization improves quality or beats a baseline.

The capture runner emitted a SciPy/NumPy version-range warning. An independent
audit recomputed Spearman and bootstrap values with stable NumPy average ranks
and Pearson correlation, with maximum absolute difference below `2e-16`; all
7,680 frame and camera hashes were also verified.

### Post-hoc 8-bit sensitivity diagnostic

An audit of the failed Poly Haven QEM arm verified the hashes of all 512
candidate FSR frames from training views 0-7 and the eight source-reference
frames. Across the 32 plus/minus direction pairs, a median 3.31% of RGB channel
values changed; the mean absolute plus/minus difference was 0.0545 code values
on the 8-bit scale. Fifteen directions changed fewer than 1% of channel values.
A conservative one-code-value uncertainty bound for both output and reference
makes all 32 derivative signs ambiguous. This cannot establish that quantization
caused the derivative-gate failure.

Source inspection also confirms that Filament sends an LDR RGB8/RGBA8 texture
to the selected FSR1 upscale pass: [`getLdrFormat`](../../filament/src/details/Renderer.cpp#L238)
chooses RGB8 or RGBA8, the [color-grading pass](../../filament/src/PostProcessManager.cpp#L2758)
emits that format, and the [`upscale` call](../../filament/src/details/Renderer.cpp#L1552)
consumes the resulting texture. Therefore, reading the same FSR input as float
would not recover precision absent from this render path. Keep the all-arm
derivative gate closed; no optimizer update or candidate quality score was
produced.

Reproduce the post-hoc diagnostic without opening views 8-11:

```powershell
python tools/mmtrain/audit_fsr1_attribute_preserving_qem_quantization.py
```

The audit runner is SHA-256
`0204d3b74928ab2d90e17ab68ab6b50c5a56c400778a81ed773a028ba6a7f5f2`, and its
[machine-readable receipt](filament_fsr1_attribute_preserving_qem_quantization_diagnostic_20261129.json)
is SHA-256
`414bc3d5272685612ebaa395bae350e9538942d4b2bb505cadf3861aaefc513d`.

## Reproduction artifacts

- [Frozen direction-gate protocol](FILAMENT_FSR1_ATTRIBUTE_PRESERVING_DIRECTION_GATE_PROTOCOL_20261129.md)
- [Geometry preflight receipt](filament_fsr1_attribute_preserving_preflight_20261128_V2.json)
- [Fresh paired base-capture protocol](FILAMENT_FSR1_ATTRIBUTE_PRESERVING_BASE_CAPTURE_PROTOCOL_20261129.md)
- [Fresh base parity receipt](filament_fsr1_attribute_preserving_base_capture_20261129.json)
- [Direction-gate runner](capture_fsr1_attribute_preserving_direction_gate.py)
- [Direction-gate receipt](filament_fsr1_attribute_preserving_direction_gate_20261129.json)
- [Independent NumPy hash/statistic audit](filament_fsr1_attribute_preserving_direction_gate_AUDIT_20261129.json)
- [Audit runner](audit_fsr1_attribute_preserving_direction_gate.py)

Only views 0–7 were opened for metrics. The assets are reused development
assets, and the experiment provides neither independent asset confirmation nor
mobile hardware evidence.
