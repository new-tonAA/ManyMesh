# Topology-only simplification gate screen (2026-12-05)

## Decision

**Closed as a cross-asset method (1/3 usable quality screens).** The research
variant recovers quality lost by the conservative attribute/position caps on
two assets when the input carries the original normals, but it fails badly on
bronze ray and has no measured complete-frame win. It remains an explicit
research switch only; the production gate is unchanged.

## Method

`--topology-only-gate 1` keeps the existing topology, boundary, and locked-mask
checks while allowing a meshoptimizer candidate to pass without the geometric
error and attribute-error rejection. Attribute QEM and corner seam simplifiers
were disabled (`--attribute-qem 0 --corner-seam 0`) so this screen isolates the
meshoptimizer hierarchy path. Clusters were 255 vertices / 512 triangles and
parents grouped up to 64 children. Each asset was built from its `source_fair`
PLY so source normals were preserved. This switch does not alter `.mmb` or the
runtime API.

The matched control is an exact-face meshoptimizer simplification from the same
source. Quality uses the frozen three-eye, 256x256, 4x MSAA, 16-frame x 3-batch
Intel Iris Xe/D3D12 harness. GPU timestamps are offscreen raster timings, not a
complete frame.

## Results

| asset / faces | candidate | mean PSNR (dB) | mean SSIM | mean LDR-FLIP | silhouette XOR | p50 GPU (ms) | decision |
|---|---|---:|---:|---:|---:|---:|---|
| Chinese armchair / 1,333 | meshoptimizer | 37.6130 | 0.994880 | 0.009732 | 0.000524 | 0.12758 | control |
|  | topology-only | 38.0598 | 0.995048 | 0.008671 | 0.000849 | 0.13156 | quality mixed, **3.12% slower** |
| Chinese cabinet / 7,834 | meshoptimizer | 48.4063 | 0.995762 | 0.001036 | 0.000005 | 0.16586 | control |
|  | topology-only | 48.5098 | 0.997629 | 0.000623 | 0.000000 | 0.15312 | quality better, **7.68% lower timestamp** |
| Bronze ray / 1,654 | meshoptimizer | 55.9280 | 0.999835 | 0.000375 | 0.000031 | 0.11013 | control |
|  | topology-only | 47.7856 | 0.999239 | 0.001373 | 0.000036 | 0.11750 | **-8.14 dB, 6.69% slower** |

The cabinet timestamp is not a complete-frame claim: its selected cut contains
247 graph nodes/draws, while the PLY control is one draw. The armchair and
bronze cuts likewise have multiple nodes. A real renderer measurement would
include submission, culling, and presentation and could reverse the apparent
offscreen timestamp advantage.

## Failure analysis

Topology-only acceptance is not a sufficient perceptual contract. On bronze
ray, the legal cluster-local simplifications retain topology but introduce much
larger image/shading error than the global meshoptimizer cut. The result is
asset-sensitive and therefore cannot be promoted to the active SIGGRAPH line.
The differentiable fixed-topology placement probe was also discarded: its
soft-raster loss fell, but the hardware candidate regressed from 32.60 to
31.43 dB PSNR and worsened silhouette XOR.

Next work must change the hierarchy geometry/objective or measure a real
complete-frame performance mechanism; another gate-threshold or cluster-size
sweep is not justified by this screen.
