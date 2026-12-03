# Global simplification chain hardware screen (2026-12-13)

## Decision

Replacing the current local DAG construction with a global simplification chain
does not close the quality gap. On the larger topology-clean `chinese_cabinet`
development asset, six exact same-face points were 13.37--26.37 dB below stock
meshoptimizer and had 0.0496--0.0514 higher mean LDR-FLIP. The chain was only
1.73--4.00% faster in the offscreen Iris Xe GPU pass. Close this global-chain
control; the next candidate must change the simplification objective or
representation, not merely replace the hierarchy shape.

## Frozen comparison

- Asset: PolyHaven `chinese_cabinet`, 15,668 source triangles and 8,389 source
  vertices. The source topology audit reports 1,112 boundary edges and zero
  non-manifold, duplicate, degenerate, or flipped faces.
- Candidate: `mmgeo --mode chain --levels 8 --ratio 0.8`, with global
  simplification and no DAG or cluster partition.
- Baseline: stock meshoptimizer simplification of the same imported source at
  each candidate's exact face count.
- Views and renderer: the same three fixed views, 256x256 grayscale shading,
  4x MSAA, 3 batches of 16 frames, Iris Xe integrated GPU through D3D12.
- Metrics: mean PSNR, mean LDR-FLIP, mean silhouette XOR, and p50 GPU pass
  time. Source is the original mesh, not a hierarchy full-detail cut.
- Eligibility: level 6 is excluded from the quality table because the
  meshoptimizer exporter returned 4,014 faces for a 4,016-face chain level.

## Results

| Chain level | Faces | Chain PSNR | Meshopt PSNR | dPSNR (dB) | dFLIP | d silhouette XOR | d p50 GPU |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 12,382 | 27.2885 | 53.6607 | -26.3722 | +0.05113 | +0.00012716 | -2.10% |
| 2 | 9,894 | 27.2888 | 49.7366 | -22.4478 | +0.05072 | +0.00012716 | -1.73% |
| 3 | 7,896 | 27.2901 | 47.7332 | -20.4432 | +0.05052 | +0.00012716 | -4.00% |
| 4 | 6,292 | 27.4096 | 46.0728 | -18.6632 | +0.04961 | +0.00012716 | -2.55% |
| 5 | 5,016 | 27.2298 | 43.9978 | -16.7680 | +0.05135 | +0.00012716 | -3.00% |
| 7 | 3,214 | 27.3791 | 40.7482 | -13.3692 | +0.05112 | +0.00012716 | -3.72% |

The chain's roughly constant PSNR is a diagnostic warning: the current global
chain is preserving neither the source shading attributes nor the geometry
placement in the same way as the matched meshoptimizer export. It is therefore
not a quality-preserving performance method, even before a clustered runtime
representation is attempted.

## Reproduction and receipts

```text
mmgeo geometry.obj --out <out-dir> --mode chain --levels 8 --ratio 0.8 \
  --dump-format ply --write-dag 0 --write-json 1
```

The chain build reported 64.39 s total CPU time and wrote `lod0.ply` through
`lod7.ply`. The hardware receipt is
`out/chinese-cabinet-chain-20261213/multiview_hardware.json`.

| Artifact | SHA-256 |
| --- | --- |
| Source OBJ | `570d8a1a774a982b9ea057250b8a8781d6c09f3180060ec6a504c400996d1697` |
| Chain build log | `c2d85087751dcdae025ebbba8906529decd58345420904db45ee1e4e94232f8d` |
| Hardware receipt | `a4e6319adc227a34ca6ba690d31823da8d617e8a741660150c2438cd2ba66daf` |
| Hardware benchmark script | `657d1e553766da7d55060bce5d9f4f1bc255d35a99f895df4634f7159e77dd5f` |
| WSL mmgeo binary | `42a40c4d8c87c712a097f86139b7e960bb079223cbabf1ec091aab9bd37cc339` |

## Limits

This is one development asset and desktop offscreen GPU-pass evidence, not
held-out, phone, power, or complete-frame evidence. It is a negative control
for the global-chain construction; it does not prove that every possible
global-first hierarchy is impossible.
