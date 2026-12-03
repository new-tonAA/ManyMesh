# BC-18 global-locked hardware screen — 2026-12-04

## Decision question

Does the BC-18 global quality construction, with legal group interfaces
recovered, reduce the measured offscreen GPU pass at the same face budget as
the official meshoptimizer v1.3 cluster cut? This is a development control for
the active performance line. The harness does not measure CPU submission,
culling, or complete-frame time, so it cannot by itself pass the final cost
gate, held-out confirmation, or a mobile claim.

## Frozen comparison

The asset is the existing BC-18 `rock_09` development asset. The source,
`clusterlod_v13`, `v13_group_quota`, and `v13_global_locked` meshes were
normalized into the source frame, recomputed with the same area-weighted
normal convention, and exported with the renderer's binary PLY schema. Every
reduced candidate has exactly 6,204 triangles; the source has 12,416. The
official `clusterlod_v13` cut is the strongest comparator. All candidates use
the same three eyes, 256×256 grayscale render, native 4× MSAA, Iris Xe/D3D12,
32 timed frames and five batches. The second run repeats the protocol without
changing inputs or order.

Raw receipts (also tracked beside this report):

- first run: [`bc18_global_locked_hardware_20261204_run1.json`](bc18_global_locked_hardware_20261204_run1.json), SHA-256 `5E37F01B201FF34B2EB100AEB40EBF6374B20CB125AADF9C374BB851FA708519`
- repeat: [`bc18_global_locked_hardware_20261204_run2.json`](bc18_global_locked_hardware_20261204_run2.json), SHA-256 `0C1AA7ACF28DFFC8A410D47BA60B0766FA9D8DDF645552C8903FF9CEC1632DAC`
- harness SHA-256: `657D1E553766DA7D55060BCE5D9F4F1BC255D35A99F895DF4634F7159E77DD5F`
- candidate PLY SHA-256: cluster `8CF1DE2DFBEB60F3B1A29A94EF651FD0BDE9A9D40163B223FA3D91F63FD6C6A7`, global-locked `72DAC38543C4A7F1D73E0DE61C73AED3726B1A080F8116EBB51CA4CFA737F564`, source `F1E03ABF7C63A646B0AD5AC996E38CD3D9D91956B390F905A9286035FBBB0FF3`.

## Results

| Arm | Faces | Mean PSNR | Mean SSIM | Mean LDR-FLIP | Worst silhouette XOR | p50 GPU run 1 / run 2 (ms) |
|---|---:|---:|---:|---:|---:|---:|
| meshoptimizer cluster v1.3 | 6,204 | 36.6312 | 0.985350 | 0.0111869 | 0.0003204 | 0.20211 / 0.20052 |
| BC-18 group quota | 6,204 | 36.8984 | 0.985633 | 0.0106101 | 0.0002747 | 0.20870 / 0.20846 |
| BC-18 global locked | 6,204 | 36.4592 | 0.984655 | 0.0110721 | 0.0002747 | 0.20849 / 0.21078 |

Relative to the official cluster cut, global-locked is **3.16% to 5.12%
slower** in p50 GPU time, loses **0.1721 dB** mean PSNR and **0.000695** mean
SSIM, while improving mean LDR-FLIP by only **0.0001147** and silhouette XOR
by **0.0000407**. It therefore fails the preregistered gate requiring
non-inferior image quality on all primary metrics and at least a 5% complete
offscreen GPU reduction. The group-quota arm is also slower despite its small
PSNR gain.

## Decision and limits

Close **global quality construction with locked interfaces** as a performance
candidate under this offscreen hardware screen. The result is one reused
development asset and one desktop GPU; it does not close every possible
hierarchy construction, complete-frame cost, or mobile result. It does,
however, remove the most direct interpretation of the BC-18 offline quality
gain: that gain did not produce even an offscreen-GPU Pareto improvement under
the same hardware harness.
The active line remains the measured worst-view quality-floor selector, which
still lacks per-node receipts on untouched assets.
