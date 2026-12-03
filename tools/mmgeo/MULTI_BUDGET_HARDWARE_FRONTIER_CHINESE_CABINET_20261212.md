# Multi-budget hardware frontier: Chinese cabinet (2026-12-12)

## Decision

This is a scale check for the current default ManyMesh DAG construction, not a
new algorithm. A larger, topology-clean PolyHaven asset did not rescue the
quality gap. At all four matched face budgets, ManyMesh was 18.34--22.74 dB
below stock meshoptimizer and had 0.0467--0.0501 higher mean LDR-FLIP. It was
8.28--13.46% faster in this offscreen Iris Xe pass, but that speed does not
qualify as a quality-preserving reduction. The active line therefore remains
performance-first with an explicit quality floor; this asset closes the
"small asset scale" explanation for the current construction, but does not
establish a SIGGRAPH-ready method.

## Frozen comparison

- Asset: PolyHaven `chinese_cabinet`, the frozen development-pool OBJ. The
  source has 15,668 triangles, 8,389 vertices, 1,112 boundary edges, and zero
  non-manifold, duplicate, degenerate, or flipped faces in the topology audit.
- Reference: the original imported source mesh, not the DAG's full-detail cut.
- Candidate: the default `mmgeo --mode dag` construction with
  `cluster-verts=128`, `cluster-tris=128`, `dag-group=8`, and `tier=balanced`.
- Baseline: stock meshoptimizer simplification of the same imported source,
  exported at the candidate's exact face count.
- Budgets: 5,484, 7,050, 8,618, and 10,184 faces (35%, 45%, 55%, and 65% of
  the source). All pairs are exactly face-matched. The graph and the selected
  default cut report zero non-manifold, duplicate, degenerate, and flipped
  faces; boundary edges remain explicit in the receipt.
- Views and renderer: three fixed views at 256x256, grayscale shading, 4x
  MSAA, 3 batches of 16 frames, Iris Xe integrated GPU through D3D12. The
  number is an offscreen GPU-pass p50, not complete frame time.
- Metrics: mean PSNR, mean LDR-FLIP, mean silhouette XOR fraction, and p50 GPU
  time over the three views. Source-relative and meshoptimizer-relative values
  use the same reference image and transfer function.

## Results

| Faces | ManyMesh PSNR | Meshopt PSNR | dPSNR (dB) | ManyMesh FLIP | Meshopt FLIP | dFLIP | d silhouette XOR | d p50 GPU |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5,484 | 27.1915 | 45.5363 | -18.3448 | 0.051189 | 0.001495 | +0.049694 | +0.00013224 | -8.42% |
| 7,050 | 27.2343 | 47.3346 | -20.1003 | 0.051107 | 0.001278 | +0.049829 | +0.00013224 | -8.28% |
| 8,618 | 27.2213 | 48.2299 | -21.0086 | 0.051255 | 0.001143 | +0.050112 | +0.00013224 | -10.90% |
| 10,184 | 27.3340 | 50.0744 | -22.7404 | 0.047751 | 0.001038 | +0.046713 | +0.00013224 | -13.46% |

The candidate's speed advantage is real for this measured GPU pass, but the
quality loss is far outside the declared floor. The result is not a reason to
trade away quality; it identifies the missing work as a hierarchy construction
or representation that preserves image quality while capturing the same cost
reduction.

## Reproduction and receipts

The DAG was built with:

```text
mmgeo geometry.obj --mode dag --levels 10 --ratio 0.7 \
  --target-ratio-cut 0.35,0.45,0.55,0.65 \
  --cluster-verts 128 --cluster-tris 128 --dag-group 8 --tier balanced \
  --dump-format ply --write-dag 1 --write-json 1
```

The raw hardware receipt is
`out/chinese-cabinet-frontier-20261212/multiview_hardware.json`.

| Artifact | SHA-256 |
| --- | --- |
| Source OBJ | `570d8a1a774a982b9ea057250b8a8781d6c09f3180060ec6a504c400996d1697` |
| `lod_graph.json` | `0fc4504a06aa3e320f15fc9e1a628d3bb60d70744a63e91557c98360b8e871f3` |
| `lod_graph.mmb` | `f4cc7d40c81528753bc35778101f802202c20d58ba10da923a1201f76df8d047` |
| Hardware receipt | `212f7195f37c1e5f59ab67c253b0d5ffaa1ddaf53626961973c87d852839eb83` |
| Benchmark script | `657d1e553766da7d55060bce5d9f4f1bc255d35a99f895df4634f7159e77dd5f` |

## Limits

`chinese_cabinet` is a development asset, not the held-out confirmation set.
The run is desktop-only and measures an offscreen GPU pass; it is not a phone,
power, or complete-frame-time result. No CUDA or neural network is involved.
The separate `industrial_microscope` probe was excluded because its source
topology audit found 19 non-manifold edges.
