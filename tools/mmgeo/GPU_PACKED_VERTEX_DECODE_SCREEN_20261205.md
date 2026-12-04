# GPU-packed vertex decode screen (2026-12-05)

## Decision question

Can the selected mesh's position and normal attributes stay packed on the GPU
and be reconstructed in the vertex shader, reducing vertex bandwidth without
changing topology or visible quality? This is the missing implementation step
after the earlier sidecar screens: the previous Python sidecar expanded to
float32 before drawing, so its byte reduction could not affect the draw.

This is an engineering representation preflight, not a new simplification
hierarchy. It keeps the exact selected PLY, index buffer, camera, lighting,
4x MSAA, and raster pipeline fixed. The float32 path is the image reference;
the screen does not claim quality against the original source mesh.

## Frozen protocol

- Inputs: the existing fair selected cuts for `chinese_armchair` (782
  vertices, 1,337 faces) and `bronze_ray_statue` (474 vertices, 922 faces).
- Float32 control: position and normal attributes in the existing 24-byte
  vertex record.
- Packed candidate: position and normalized normal each stored as three
  unsigned 16-bit values in a 16-byte record; one affine position box is bound
  as a uniform and the vertex shader reconstructs both attributes.
- Topology and index buffer: byte-identical between the two paths.
- Views: `(1.3,0.55,2.8)`, `(-1.3,0.55,2.8)`, `(0,1.4,2.8)` at 256x256,
  45-degree calibration camera, 4x MSAA.
- Timing: 48 timestamped frames in five batches per view on the Intel Iris Xe
  D3D12 adapter, driver `31.0.101.4502`.

## Result

| Asset | Vertex bytes | Position RMSE | Normal RMSE | PSNR vs float32 | SSIM | LDR-FLIP | Silhouette XOR | GPU p50 delta |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Chinese armchair | -33.33% (18,768 to 12,512) | 5.01e-6 | 7.37e-6 | 68.237 dB | 0.9999924 | 0.0001043 | 0.00153% | +1.55% (+0.00202 ms) |
| Bronze ray | -33.33% (11,376 to 7,584) | 2.66e-6 | 7.16e-6 | 72.097 dB | 0.9999975 | 0.0000344 | 0% | -0.37% (-0.00040 ms) |

The longer samples put the GPU delta inside timing noise: one asset is slightly
slower and one slightly faster. The packed path therefore demonstrates a
real one-third vertex-attribute bandwidth reduction with non-inferior rendered
quality, but not a measured frame-time win yet. The 16-bit quantization error
is far below the visible difference in this fixed-resolution screen.

As a stress check, the same two meshes were rendered as 10,000 instances
(100x100 grid) with 48 frames and five batches. The GPU p50 deltas were only
+0.0087% for armchair and +0.0033% for bronze. This larger workload still did
not expose a stable raster-time benefit, so the packed representation is not
advanced as a performance method on this adapter.

A higher-resolution repeat at 640x640 produced the same conclusion. The long
samples measured 9.05 ms (float32) versus 9.05 ms (packed) for armchair, a
−0.0077% delta, and 6.25 ms versus 6.25 ms for bronze, a +0.0042% delta.
An earlier three-batch bronze capture showed a transient −9.9% value; the
long paired run did not reproduce it, so that short result is explicitly not
used as evidence.

A further 22,500-instance stress run (150x150 at 256x256) used the existing
12-bit armchair sidecar PLY as both the float32 and packed-input control. It
reduced the vertex record from 24 to 16 bytes, but the long three-batch mean
GPU p50 was **20.2995 ms** for float32 versus **20.4171 ms** for packed
(**+0.579%**). The packed-versus-float image delta was 47.63 dB PSNR,
0.998946 SSIM, 0.001246 LDR-FLIP, and 0.0244% silhouette XOR. This is a
decode-overhead stress result, not a source-quality claim: the input PLY
already contains 12-bit quantization error. It further fails to show a stable
raster-time win at higher instance density.

## Limits and next gate

The shader is research-only. It has no `.mmb` loader, Filament integration,
cluster-local bounds, complete-frame upload accounting, power measurement, or
phone result. The bounds are global per mesh rather than the rate-adaptive
per-cluster allocator. The two inputs are reused development assets and the
float32 reference is not a source-quality comparison.

Keep this as the single performance-first representation line. Reopen it only
with a production-style packed loader, cluster-local metadata, complete upload
and frame timing, at least eight untouched assets, and a physical-phone
comparison against float32/meshopt plus MSAA, SMAA, and dynamic resolution.
Do not change `.mmb` or the public renderer API before that gate.

## Reproduction

```text
python -I tools/mmgeo/bench_packed_vertex_gpu.py \
  --input out/armchair-compaction-screen-20261211/selected_fair.ply \
  --output out/packed-vertex-armchair-20261205/hardware_long.json \
  --asset armchair --frames 48 --batches 5

python -I tools/mmgeo/bench_packed_vertex_gpu.py \
  --input out/bronze-compaction-screen-20261211/selected_fair.ply \
  --output out/packed-vertex-bronze-20261205/hardware_long.json \
  --asset bronze --frames 48 --batches 5

# 10,000-instance stress variants
python -I tools/mmgeo/bench_packed_vertex_gpu.py \
  --input out/armchair-compaction-screen-20261211/selected_fair.ply \
  --output out/packed-vertex-armchair-20261205/instances10000_long.json \
  --asset armchair --frames 48 --batches 5 --columns 100

python -I tools/mmgeo/bench_packed_vertex_gpu.py \
  --input out/bronze-compaction-screen-20261211/selected_fair.ply \
  --output out/packed-vertex-bronze-20261205/instances10000_long.json \
  --asset bronze --frames 48 --batches 5 --columns 100

# Higher-resolution repeat
python -I tools/mmgeo/bench_packed_vertex_gpu.py \
  --input out/armchair-compaction-screen-20261211/selected_fair.ply \
  --output out/packed-vertex-armchair-20261205/instances10000_640_long.json \
  --asset armchair --size 640 --frames 48 --batches 5 --columns 100

python -I tools/mmgeo/bench_packed_vertex_gpu.py \
  --input out/bronze-compaction-screen-20261211/selected_fair.ply \
  --output out/packed-vertex-bronze-20261205/instances10000_640_long.json \
  --asset bronze --size 640 --frames 48 --batches 5 --columns 100

# Higher-density decode-overhead stress (pre-quantized armchair input)
python -I tools/mmgeo/bench_packed_vertex_gpu.py \
  --input out/cluster-quant-sidecar-armchair-20261204/cluster_q12.ply \
  --output out/gpu-packed-armchair-22500-20261205.json \
  --asset chinese_armchair_q12 --size 256 --frames 8 --batches 3 --columns 150
```

| Artifact | SHA-256 |
|---|---|
| Benchmark script | `f4b6449122ef0f970643881b04509d90bb10aced2e91fb3191e0fd1640258713` |
| Armchair long receipt | `2550762da461a0f36addbeda8960c6777ec775004bdad3a94bcecaeb0eca197c` |
| Bronze long receipt | `238544238c675777453ed61ab0a3bbf1c1119b24ca0e06d17afc81bfc434ba86` |
| Armchair 10,000-instance receipt | `55b45e6db27f36e64b146131096e5f45db5ed20c2c9321d5f72681d6ba4ad43c` |
| Bronze 10,000-instance receipt | `6a0de37ba045ce7a2fc2125082c70ff25bb034b2bc9df2aaf99fd5f912d32c5b` |
| Armchair 640px 10,000-instance receipt | `b36b741fdecfc1e39e69f901ccdc8d27c31d33d` |
| Bronze 640px 10,000-instance receipt | `02e77e7309d3458ffdcda0a81a787a3a5d5d0533f4535fbf5cccf145eb1bb9b3` |
| Armchair q12 22,500-instance receipt | `061807863be2ee0e3dc35be38e88fb1d4e2adddb95a4076b406d306ce03900188` |
