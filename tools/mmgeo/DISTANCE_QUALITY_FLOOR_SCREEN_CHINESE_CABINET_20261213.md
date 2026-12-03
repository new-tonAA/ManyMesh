# Distance-aware quality-floor screen (2026-12-13)

## Decision

Distance improves the absolute appearance of the current ManyMesh cuts, but it
does not produce a quality-preserving win against the strong baseline. At a
far camera distance of 11.2, the 7,050-face ManyMesh cut reached mean LDR-FLIP
0.00802 and mean silhouette XOR 0.000361, yet same-face meshoptimizer reached
0.00125 FLIP and 0.000188 silhouette XOR while running 6.04% faster. The
5,484-face pair was similarly 7.96% slower for ManyMesh. Close distance-only
relaxation as a performance mechanism; a selector still needs a new geometry
construction or representation.

## Frozen comparison

- Asset: the same topology-clean PolyHaven `chinese_cabinet` development asset
  and original-source reference used by the cabinet frontier.
- Renderer: Iris Xe integrated GPU through D3D12, 256x256 grayscale shading,
  4x MSAA, three batches of 16 frames, and three views per distance.
- Distances: camera positions at z=2.8, 5.6, and 11.2, with x=+/-1.3 and 0
  and y=1.4. This is a diagnostic distance sweep, not a held-out camera path.
- Strong baseline: stock meshoptimizer at exactly the same face count.
- Metrics: PSNR, SSIM, LDR-FLIP, silhouette XOR, and GPU-pass p50. No absolute
  quality threshold was retroactively declared from this result.

## Distance sweep against the source

The 10,184-face ManyMesh cut improved as the camera receded, but its near and
middle views remained visibly poor (worst-view PSNR 27.35 dB at z=2.8 and
29.35 dB at z=5.6). At z=11.2 its three views were 34.60--35.62 dB PSNR,
0.00768--0.00823 FLIP, and 0.000214--0.000458 silhouette XOR. These values
show why an absolute floor cannot be inferred from one far view; the worst
view and the baseline still matter.

## Equal-budget far-view result

| Faces | Candidate | Mean PSNR | Mean FLIP | Mean silhouette XOR | p50 GPU (ms) | Delta vs meshopt |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 7,050 | meshoptimizer | 44.9659 | 0.001251 | 0.000188 | 0.12839 | baseline |
| 7,050 | ManyMesh | 35.0068 | 0.008020 | 0.000361 | 0.13615 | +6.04% slower |
| 5,484 | meshoptimizer | 43.1051 | 0.001781 | 0.000203 | 0.12544 | baseline |
| 5,484 | ManyMesh | 34.0813 | 0.008779 | 0.000387 | 0.13542 | +7.96% slower |

The ManyMesh cut is faster than the full source at these budgets, but that is
not the relevant claim: meshoptimizer delivers both the lower error and the
lower GPU-pass time at the same budget. Distance therefore does not reopen the
current hierarchy as a quality-constrained cost candidate.

## Receipts

| Artifact | SHA-256 |
| --- | --- |
| 10,184-face distance sweep | `1fbdd5b2c258cd6af6466fcc562b4034a8528024fa276448eba6e7aff61b8a4c` |
| Four-cut distance sweep | `e9459acf38c65248d44a1e6ccd58159e3ef58a50ed40f7db0b5c29a85dc2900b` |
| 7,050-face far comparison | `04bc3f6ee86c13abce670de0ee61d7cde248fec92b936eb8421e7f0eb7fdb33e` |
| 5,484-face far comparison | `5b485f4ff9e8ff84e27256613d96fce9b82e7f322406f45cf9695beb04256e49` |
| Benchmark script | `657d1e553766da7d55060bce5d9f4f1bc255d35a99f895df4634f7159e77dd5f` |

Raw JSON files are retained under `out/chinese-cabinet-frontier-20261212/`.

## Limits

This is one development asset and desktop offscreen GPU-pass evidence. It is
not phone, power, complete-frame, or held-out evidence. The result closes the
distance-only mechanism under this asset and protocol; it does not claim that
every possible screen-space controller is impossible.
