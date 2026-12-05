# Compact vertex-layout screen (2026-12-05)

## Decision

A research-only 12-byte vertex record halves resident vertex bytes relative to
the 24-byte float32 position/normal record while preserving the input topology.
It is not a performance method on the local Iris Xe: the armchair run became
3.91% slower and bronze was statistically neutral at -0.09%. The decoded images
remain close to the float32 input, but the extra octahedral-normal decode does
not repay the bandwidth reduction. Close this layout as a standalone candidate;
retain it only as a possible implementation control after a real mobile device
is available. No `.mmb` format or Filament API change was made.

## Frozen protocol

- Inputs: the same normalized, fair-normal 1,337-face Chinese armchair and
  922-face bronze-ray meshes used by the prior 22,500-instance vertex/index
  screen. Source-relative quality is not claimed; the float32 arm is the image
  reference for this layout test.
- Layout: 3 affine-quantized `u16` position components and an octahedrally
  encoded `u16x2` normal, in a 12-byte vertex record. The index buffer,
  topology, transforms, shader lighting, camera, and draw are unchanged.
- Workload: 22,500 rigid instances (150x150), 256x256, three fixed eyes, 48
  timestamped frames and five batches per eye. Hardware is Intel Iris Xe,
  D3D12, driver `31.0.101.4502`.
- Metrics: mean p50 GPU pass, vertex bytes, PSNR, SSIM, LDR-FLIP, and
  silhouette XOR against the float32 draw. The pass is an offscreen stress
  measurement, not complete frame time, mobile timing, or power.

## Results

| Asset | Float32 p50 (ms) | Compact12 p50 (ms) | GPU delta | Vertex bytes | PSNR | SSIM | LDR-FLIP | Silhouette XOR |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Chinese armchair | 21.208289 | 22.036831 | **+3.9067%** | 18,768 -> 9,384 (-50%) | 53.7280 dB | 0.999769 | 0.0005269 | 0.00916% |
| Bronze ray | 15.361840 | 15.348246 | **-0.0885%** | 11,376 -> 5,688 (-50%) | 56.6320 dB | 0.999566 | 0.0001577 | 0.00610% |

The armchair result rejects a stable GPU win; bronze does not provide a
repeatable improvement. The quality numbers are useful validation that the
octahedral representation itself is accurate, not evidence of a simplification
gain. The older 16-byte packed layout remains the stronger control on this
desktop: it measured +0.60% on armchair and -1.37% on bronze, also below the
5% cost gate.

## Reproduction

```powershell
python tools/mmgeo/bench_compact_vertex_gpu.py `
  --input out/armchair-compaction-screen-20261211/selected_fair.ply `
  --output out/compact12-armchair-22500-20261205.json `
  --asset chinese_armchair_fair --size 256 --frames 48 --batches 5 --columns 150

python tools/mmgeo/bench_compact_vertex_gpu.py `
  --input out/bronze-compaction-screen-20261211/selected_fair.ply `
  --output out/compact12-bronze-22500-20261205.json `
  --asset bronze_ray_fair --size 256 --frames 48 --batches 5 --columns 150
```

| Artifact | SHA-256 |
|---|---|
| Benchmark script | `86a6a774a067d1ecc50455f0e34a9f2446cdf7b7ab447cbacf07f1b1dffb86d7` |
| Armchair input | `da5ffbb79669d5347ea31d47197188bfdcc5242a11a56b22fb5f519cf8f93b0e` |
| Bronze input | `0369e13ae8136b0fff6489c86acb346bce0613ea82e24940662fe43f0888720e` |

Raw receipts remain under ignored `out/compact12-*-22500-20261205.json`.
