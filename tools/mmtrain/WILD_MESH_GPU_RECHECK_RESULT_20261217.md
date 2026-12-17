# Wild Mesh Iris Xe GPU recheck (2026-12-17)

## Result

The pinned community Wild Mesh implementation did not pass the frozen local
quality-cost screen on the eight eligible development assets. At exact matched
face counts, its geometric-mean Iris Xe/D3D12 offscreen GPU p50 was **1.0074x**
meshoptimizer (95% asset-bootstrap interval **0.9990–1.0158x**), so it was about
0.7% slower on average; **0/8** assets were at least 5% faster, and only 2/8
were nominally faster.

Compared with meshoptimizer, Wild Mesh had mean source-relative deltas of
**−1.365 dB PSNR** (95% CI **−1.948 to −0.802**), **+0.001235 LDR-FLIP**
(**+0.000643 to +0.001898**), and **+0.000076 silhouette XOR**
(**−0.000017 to +0.000171**). The paired intervals resample assets after
averaging the three views within each asset. Thus the measured quality and
cost both miss the predeclared margins. The method is not promoted as a
ManyMesh direction or as a better baseline for this local contract.

| Asset | Faces | Wild / meshoptimizer GPU p50 | ΔPSNR (dB) | ΔLDR-FLIP | Δsilhouette XOR |
|---|---:|---:|---:|---:|---:|
| carved wooden elephant | 1,376 | 0.9857x | −0.910 | +0.000557 | +0.000239 |
| ceramic vase 01 | 5,144 | 1.0187x | −2.376 | +0.001669 | +0.000203 |
| ceramic vase 02 | 5,562 | 1.0063x | −0.182 | +0.002828 | −0.000056 |
| ceramic vase 03 | 5,568 | 1.0123x | −2.112 | +0.000059 | −0.000010 |
| cross pein hammer | 1,060 | 1.0273x | −1.415 | +0.000959 | −0.000107 |
| crowbar 01 | 1,148 | 1.0037x | −0.807 | +0.000694 | −0.000051 |
| sweet potato | 1,020 | 0.9955x | −0.582 | +0.000686 | +0.000183 |
| wooden cutting board | 1,744 | 1.0101x | −2.539 | +0.002429 | +0.000209 |

SSIM averaged **−0.002606** (95% CI **−0.004294 to −0.001081**) versus
meshoptimizer. The workstation emitted a SciPy warning because its NumPy 2.5.4
is outside SciPy's declared `<2.5` range. PSNR, FLIP, silhouette, and GPU time
do not depend on that SciPy path; treat SSIM as provisional until recomputed in
a compatible pinned environment. This warning does not change the gate outcome.

## Frozen setup and scope

The cohort is the eight exact-face, manifold, consistently oriented, source-
boundary-preserving assets from the exposed 14-asset Wild Mesh development
screen. Per asset, the full normalized source render is the reference; all
three simplified outputs have the same face count. The same three fixed views,
256×256 viewport, 4× MSAA, vertex-normal grayscale shader, and Iris Xe D3D12
timestamp-query harness were used for source, meshoptimizer, Wild Mesh, and
current ManyMesh. Timings use 16 frames per batch and three batches. Quality
uses PSNR, SSIM, LDR-FLIP, and silhouette XOR. Asset bootstrap intervals use
20,000 paired draws with seed `20261217`.

This is a controlled offscreen single-mesh pass. It does not measure full
application frame time, mobile hardware, power, textured/PBR appearance,
temporal behavior, user preference, or held-out generalization. The Wild Mesh
code is the pinned agent-engineered community port, not an author-validated
implementation. The earlier 12-view software study used a different camera and
flat-normal operator, so its quality values are not pooled with this hardware
screen.

The first GPU export pilot omitted the source-to-reference normalization and
rendered Wild Mesh at a tiny scale; it was rejected before analysis. The
corrected exporter applies the exact affine transform audited by the prior
quality scorer. Only the corrected source-referenced captures appear in the
aggregate receipt.

## Reproduction and evidence

- [Frozen protocol](WILD_MESH_GPU_RECHECK_PROTOCOL_20261217.md)
- [Aggregate and per-view raw capture receipt](wild_mesh_gpu_recheck_20261217.json)
- [Input geometry export](make_wild_mesh_gpu_inputs.py)
- [GPU capture runner](run_wild_mesh_gpu_recheck.py)
- [Receipt aggregator and hash audit](aggregate_wild_mesh_gpu_recheck.py)
- [Earlier 14-asset software quality screen](WILD_MESH_BASELINE_RESULT_20261217.md)

Run from the repository root after reproducing the cached asset and geometry
outputs described in the linked screen:

```powershell
python tools/mmtrain/make_wild_mesh_gpu_inputs.py
python tools/mmtrain/run_wild_mesh_gpu_recheck.py
python tools/mmtrain/aggregate_wild_mesh_gpu_recheck.py
```

The aggregate script checks all 32 PLY hashes against the input manifest,
confirms arm labels and equal face budgets for every asset, recomputes paired
asset statistics, and writes the JSON receipt. This negative comparator result
does not supply a new simplification algorithm; the paper objective remains
open.
