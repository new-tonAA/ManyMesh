# Vertex/index width interaction screen (2026-12-05)

## Decision

The joint `u16` vertex plus `u16` index representation is **not a stable
5%-plus frame-time improvement** on the local Iris Xe/D3D12 adapter. It halves
index bytes and removes one third of the position/normal vertex bytes, while
preserving the packed-vs-float image within the expected quantization error,
but the fair-source long runs move GPU p50 by **+0.60%** on Chinese armchair
and **-1.37%** on bronze ray. This closes the interaction as an engineering
performance candidate under the current desktop gate. It does not change the
active research direction, `.mmb` format, or Filament API.

## Frozen comparison

The four arms are a 2x2 factor screen:

| arm | vertex record | index element |
|---|---|---|
| `float32_u32` | 24-byte position/normal | uint32 |
| `float32_u16` | 24-byte position/normal | uint16 |
| `packed_u16_u32` | 16-byte affine-packed position/normal | uint32 |
| `packed_u16_u16` | 16-byte affine-packed position/normal | uint16 |

Topology, lighting shader, camera, 4x MSAA, instance grid, and draw count are
identical. Runs use 22,500 instances (150x150), 256x256, three fixed eyes,
48 timestamped frames, and five batches per eye on Intel Iris Xe Graphics,
D3D12, driver `31.0.101.4502`. The `float32_u32` arm is the image reference.
The fair selected meshes are the source-quality check; the q12 meshes are an
additional stress check and are not source-quality evidence.

## Fair selected-mesh result

| asset | faces / vertices | `float32_u32` p50 | `packed_u16_u16` p50 | GPU delta | PSNR vs float | SSIM | LDR-FLIP | silhouette XOR |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Chinese armchair | 1,337 / 782 | 21.2714 ms | 21.3980 ms | **+0.595%** | 53.732 dB | 0.999769 | 0.000513 | 0.00916% |
| Bronze ray | 922 / 474 | 14.9548 ms | 14.7506 ms | **-1.365%** | 56.634 dB | 0.999566 | 0.000150 | 0.00610% |

The packed arm is not identical to float32 because it quantizes attributes; the
reported image metrics are against the float32 selected mesh, not the original
source. Both fair inputs use the same topology and normal data in every arm.

## q12 stress result

| asset | `float32_u32` p50 | `packed_u16_u16` p50 | GPU delta | PSNR vs float |
|---|---:|---:|---:|---:|
| Chinese armchair q12 | 22.2449 ms | 21.5134 ms | **-3.288%** | 47.630 dB |
| Bronze ray q12 | 15.5053 ms | 15.2262 ms | **-1.800%** | 59.161 dB |

The q12 input already contains 12-bit quantization, so these PSNR values are
not source-quality results. They only test the high-instance bandwidth stress.

## Bytes and reproducibility

For the fair armchair, vertex bytes fall from 18,768 to 12,512 and index bytes
from 16,044 to 8,022. For fair bronze, vertex bytes fall from 11,376 to 7,584
and index bytes from 11,064 to 5,532. The combined arm is therefore lossless in
topology and substantially smaller in buffers, but the local GPU does not turn
that reduction into the required 5% complete-cost proxy win.

```powershell
python -I tools/mmgeo/bench_vertex_index_factor_gpu.py `
  --input out/armchair-compaction-screen-20261211/selected_fair.ply `
  --output out/vertex-index-factor-armchair-fair-22500-20261205.json `
  --asset chinese_armchair_fair --size 256 --frames 48 --batches 5 --columns 150

python -I tools/mmgeo/bench_vertex_index_factor_gpu.py `
  --input out/bronze-compaction-screen-20261211/selected_fair.ply `
  --output out/vertex-index-factor-bronze-fair-22500-20261205.json `
  --asset bronze_ray_fair --size 256 --frames 48 --batches 5 --columns 150
```

| artifact | SHA-256 |
|---|---|
| benchmark script | `747ba99651ae273f34f1d4ceb071b3b53011918025c87509e0a5b1d3f76a1994` |
| protocol | `4d174ed61eff966d450a552104f752dd16c530d69102e205d0d5edbbcd002fd0` |
| armchair fair receipt | `d5ef4434ad224e212ef9513aded1efa1687420cc2d8f54aa7886601fed3ee90f` |
| bronze fair receipt | `b1f7df284d91afe466e50ac83c6e0100289ef026a53ace309fc7643d32f3ac0e` |
| armchair q12 receipt | `0a93380b397ad8eb073daf05636eb19a3e7199c04c1665971a13addb68276dad` |
| bronze q12 receipt | `0465b6ef4bb4663e2cf96118fd25bc0ff220ab55ac3d2e495750043cfee6d73e` |

The raw JSON receipts remain under the ignored `out/` tree. This is an
offscreen desktop measurement, not complete-frame, mobile, power, or SIGGRAPH
evidence.
