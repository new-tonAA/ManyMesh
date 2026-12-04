# Rate-adaptive attribute sidecar preflight (2026-12-05)

## Decision question

At a fixed cluster cut and a fixed attribute-sidecar byte budget, can assigning
precision per cluster preserve more rendered quality than one global bit width?
This is a representation-level extension of the single quality-constrained
cost line, not a new geometry hierarchy. It keeps triangle topology, cluster
boundaries, materials, and submesh IDs unchanged.

The closest codec controls remain the repository's attribute-complete Draco
screen and meshoptimizer geometry codec recheck. Per-cluster quantization and
rate--distortion allocation are established compression ideas; this preflight
does not claim a novelty boundary. The only question tested here is whether a
small, explicit allocation rule gives a useful local rate--distortion point
before investing in a production decoder or phone harness.

## Frozen protocol

- Inputs: the existing fair selected cuts for `chinese_armchair` (1,337 faces)
  and `bronze_ray_statue` (922 faces). These are development assets, not the
  held-out confirmation set.
- Cluster partition: deterministic contiguous batches of at most 128 faces.
- Precision choices: 8, 10, 11, 12, or 14 bits for position, normal, and UV
  scalars within a cluster. The baseline uses 11 bits for every cluster.
- Budget: the adaptive stream may not exceed the uniform 11-bit stream's
  complete sidecar payload. The reported adaptive streams are slightly below
  that bound because byte packing is discrete.
- Allocation objective: exact dynamic programming over cluster payload bytes,
  minimizing a fixed proxy equal to mean projected position MSE over three
  256x256, 45-degree views plus normalized normal and UV MSE. The views are
  `(1.3,0.55,2.8)`, `(-1.3,0.55,2.8)`, and `(0,1.4,2.8)`; no result-tuned
  camera or weight is used.
- Render check: the existing three-view, 4x-MSAA Iris Xe/D3D12 harness, 16
  frames and three timing batches. The exact unquantized selected PLY is the
  reference, so this isolates codec distortion from the known ManyMesh versus
  meshoptimizer geometry gap.

## Result at the equal-byte budget

| Asset | Uniform bytes | Adaptive bytes | Proxy change | PSNR change (dB) | SSIM change | LDR-FLIP change | Silhouette XOR change | GPU p50 change |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Chinese armchair | 29,832 | 29,825 (-0.02%) | -15.8% | +0.1627 | +0.0000115 | -0.0000695 | -0.0000356 | +0.000417 ms (+0.32%) |
| Bronze ray | 21,198 | 21,180 (-0.08%) | -27.9% | +3.6181 | +0.0001517 | -0.0001382 | -0.0000203 | +0.000781 ms (+0.72%) |

The adaptive allocations were 10/11/12-bit mixtures rather than uniform 11
bits. Both assets improved every reported image metric against their uniform
11-bit control in this two-asset screen. The GPU draw was statistically the
same or slightly slower because both decoded PLYs expand back to float32; this
run therefore demonstrates a rate--distortion signal, **not** a GPU or mobile
performance win.

## Limits and next gate

This is not a SIGGRAPH result. The sidecar is a research-only `MMCA2` stream;
there is no production loader, GPU-side decode, upload measurement, network
trace, power measurement, phone result, or complete-frame timing. The two
assets are reused development inputs, and the quality proxy was not calibrated
to human preference. Draco and meshopt remain required strong baselines for a
complete attribute stream.

Keep this as a conditional preflight under the single performance line. Reopen
it only if a production-style packed/GPU-decoded implementation, at least eight
untouched assets, and a physical-phone complete-load/frame protocol show a
repeatable byte or frame-time reduction at non-inferior LDR-FLIP, SSIM,
silhouette, topology, and boundary metrics. Otherwise close it as an
engineering codec baseline and do not change `.mmb`.

## Reproduction

```text
python -I tools/mmgeo/rate_adaptive_attribute_sidecar.py \
  --input out/armchair-compaction-screen-20261211/selected_fair.ply \
  --output-dir out/rate-adaptive-armchair-20261205-q11 \
  --cluster-faces 128 --bits 8 10 11 12 14 --reference-bits 11

python -I tools/mmgeo/bench_multiview_quality_floor_gpu.py \
  --candidate selected=out/armchair-compaction-screen-20261211/selected_fair.ply \
  --candidate uniform11=out/rate-adaptive-armchair-20261205-q11/uniform_q11.ply \
  --candidate adaptive=out/rate-adaptive-armchair-20261205-q11/adaptive.ply \
  --asset rate_adaptive_armchair_q11_20261205 \
  --output out/rate-adaptive-armchair-20261205-q11/hardware.json \
  --size 256 --frames 16 --batches 3
```

Run the same commands with the bronze-ray paths to reproduce the second row.

| Artifact | SHA-256 |
|---|---|
| Allocation script | `4d9de755b9ffaa77ba457b5c8277e74b91f06ff421ea4422e3f55cdab107c00f` |
| Armchair allocation receipt | `af9c0add94f7299d5b8b282693a8c13682d2b926ff811471b3dd0a53ef3c2f2d` |
| Armchair hardware receipt | `32a77b649acf3fc2d3668fc6efca61879a2bce2505c88ef9101452d88af90d51` |
| Bronze allocation receipt | `e4f161d0aafee600e7db44370295f63a369c6e5e195b01e9ec738a53c75aedc0` |
| Bronze hardware receipt | `61db03ca948e6284604488246f9f091109912b71ed9f90e0d9b92e5b54bd892b` |

