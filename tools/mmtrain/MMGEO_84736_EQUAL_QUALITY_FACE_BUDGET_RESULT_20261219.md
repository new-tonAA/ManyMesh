# Equal-quality face-budget screen on 84736 (2026-12-19)

## Frozen question and decision

Can the current ManyMesh chain retain the quality of the 1,024-face
meshoptimizer cut while spending fewer faces, then deliver at least 5% lower
Iris Xe GPU draw time? The screen rejected the tested 726-face candidate. It
used 29.10% fewer faces, passed the recorded topology/boundary audit, but
breached the predeclared image margins and was only 2.07% faster in the narrow
GPU pass. Close this 0.08 ratio configuration. This does not disprove every
quality-cost tradeoff, but do not tune this same asset/view set to recover the
failed margins.

Margins versus the 1,024-face meshoptimizer reference were fixed before
capturing the candidate:

- Mean PSNR no more than 0.25 dB lower.
- Mean SSIM no more than 0.002 lower.
- Mean LDR-FLIP no more than 0.0005 higher.
- Mean silhouette XOR no more than 0.00025 higher.
- At least 5% lower GPU timestamp p50.

The candidate passed only the silhouette margin.

## Protocol

- Reused development asset: Thingi10K 84736, original 10,580-face OBJ as the
  reference. The source PLY SHA-256 is
  `e99969d726d7aa8a3eee22fcd53b49c5c199c64ab03a249f37aac57ab5efb22f`.
- ManyMesh: current WSL `mmgeo`, `--mode chain --levels 2 --ratio 0.08`, which
  emitted 726 faces. It was compared with the same 1,024-face meshoptimizer
  control used in the earlier orbit screen.
- Rendering: Intel Iris Xe / D3D12, repository WGPU offscreen renderer,
  512x512, 4x MSAA, 24 predeclared orbit views (8 azimuths at 45-degree
  intervals, elevations -25/0/+35 degrees, radius 2.8), flat face normals.
  Quality was measured against the same original source at each view.
- Image scores: PSNR and SSIM from captured sRGB grayscale; official LDR-FLIP
  at 67 pixels per degree; silhouette XOR from coverage masks.
- Timing: two order-reversed 64-frame timestamp sweeps per view, summarized by
  the mean of per-view/sweep medians. This measures the isolated draw pass, not
  full-frame application cost, and does not establish mobile performance.

## Result

| Metric | ManyMesh, 726 faces | meshoptimizer, 1,024 faces | Delta |
|---|---:|---:|---:|
| PSNR, mean dB (higher better) | 40.5092 | 40.9211 | -0.4120 dB |
| SSIM, mean (higher better) | 0.989797 | 0.994528 | -0.004731 |
| LDR-FLIP, mean (lower better) | 0.004194 | 0.003193 | +0.001001 |
| Silhouette XOR fraction, mean (lower better) | 0.0003743 | 0.0004366 | -0.0000623 |
| GPU timestamp p50, mean across views and sweeps | 0.25480 ms | 0.26018 ms | -2.07% |

ManyMesh was better on silhouette XOR at 21/24 directions and slower at only
1/24, but it passed PSNR at 6/24, SSIM at 4/24, and FLIP at 6/24. The
predeclared practical time floor was missed. The positive silhouette result
does not offset failures on the three other quality measures.

The topology audit reports zero duplicate, repeated-vertex, zero-area,
nonmanifold, inconsistently oriented, or boundary-mismatch failures. It does
not test self-intersections or perceptual correctness.

This is one asset, selected from development work after earlier 84736 results;
the 24 views are correlated and do not provide asset-level uncertainty. The
screen therefore rejects this tested ratio, not the general proposition that
geometry can trade quality for cost. It produces no novel algorithm or
SIGGRAPH-ready result.

## Reproduction

The geometry was generated with:

```sh
/root/ManyMesh-build/tools/mmgeo/mmgeo \
  /mnt/e/ManyMesh/out/stream-rate-distortion-preflight-20261127/84736/source.obj \
  --out /mnt/e/ManyMesh/out/cwf-runs/84736-current-obj-20261219/eqquality-080 \
  --mode chain --levels 2 --ratio 0.08 --target-error 1000 \
  --quality-gate 1 --dump-format ply --write-json 1
```

The captured meshes were rendered with the committed
[`bench_mmgeo_orbit_quality.py`](bench_mmgeo_orbit_quality.py):

```powershell
out/msaa-quality-venv/Scripts/python.exe tools/mmtrain/bench_mmgeo_orbit_quality.py `
  --source out/cwf-runs/84736-current-obj-20261219/lod0.ply `
  --manymesh out/cwf-runs/84736-current-obj-20261219/eqquality-080/lod1.ply `
  --meshopt out/cwf-runs/84736-512-poisson/meshopt-1024.ply `
  --out out/cwf-runs/84736-current-obj-20261219/eqquality-080/orbit24 `
  --size 512 --frames 64 --orbit-views
```

The binary hash for `mmgeo` was
`2a6552eff7f14959dff6af7e1bf3e5b1e3976d696a4c0c1257e728d0f07cac15`;
the build used the worktree at base commit `46dd3a5fc49411a30c224115be4395613127734f`
with pre-existing local source modifications. Candidate PLY hash:
`1f5234a5ac9a1ca875a9425bffbfa4c2e3d5762adb698b40261fdd66d675057e`.
The per-view capture and topology audit are checked in as
[`raw capture JSON`](84736_equal_quality_face_budget_capture_20261219.json)
and [`topology audit JSON`](84736_equal_quality_face_budget_topology_20261219.json).
Their SHA-256 values are respectively
`adb6041b0e5b730fd0d94f14b0bc4406487ccb3261dbb6f5b8c3d5f265a84891` and
`6b8598bd599cdbb257b0b75faac592a8dd521104122d0d6825f27d6c80e98d87`.
The generated source/candidate PLYs and PNGs remain in ignored `out/`; their
hashes and the reproduction commands above identify the compared geometry.
