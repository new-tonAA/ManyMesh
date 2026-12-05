# Scene-level joint cut frontier screen (2026-12-05)

## Decision

Joint scene selection is a better test than adding isolated asset marginals:
all `2^7 = 128` subsets of the seven `layered-aisles` assets were rendered on
the Iris Xe / D3D12 path. The short screen found a quality-passing candidate
that coarsens `BarramundiFish`, `FlightHelmet`, `Lantern`, and `ToyCar` below
scale `0.48`. Its short-screen GPU p50 was `-17.11%` with PSNR `-0.00224 dB`
and LDR-FLIP `+0.0000273` relative to the all-source scene.

The candidate does **not** pass the performance gate. Two preregistered long
repeats measured `-1.49%` and `-6.18%` GPU p50, respectively, while preserving
the same image deltas. Since both repeats must clear the 5% cost floor, the
joint controller is closed as a local performance method. The short result is
kept as evidence that scene-level combinations can be non-additive, not as a
SIGGRAPH claim.

## Protocol

The screen uses 200 deterministic instances, 1280x720, 4x MSAA, three fixed
eyes, and a full-source 2x supersampled reference with a linear-light 2x box.
The exploratory screen uses 4 frames and one timing batch for all 128 subsets.
The selected candidate is then rerun with 48 frames and five timing batches in
two independent long runs. Quality gates are PSNR delta >= `-0.10 dB`, SSIM
delta >= `-0.001`, LDR-FLIP delta <= `+0.0001`, and silhouette XOR delta <=
`+0.0001`; the cost gate is at least 5% lower GPU p50 in both long repeats.

## Results

| Run | GPU p50 delta | PSNR delta | SSIM delta | FLIP delta | Silhouette delta | Decision |
|---|---:|---:|---:|---:|---:|---|
| 128-subset short screen | **-17.11%** | -0.002244 dB | -0.00001097 | +0.00002735 | +0.00000326 | exploratory pass |
| Selected candidate, long A | -1.49% | -0.002244 dB | -0.00001097 | +0.00002735 | +0.00000326 | cost fail |
| Selected candidate, long B | **-6.18%** | -0.002244 dB | -0.00001097 | +0.00002735 | +0.00000326 | cost pass alone |

The long-repeat spread is too large to claim a stable frame-time improvement.
The candidate also increases the scene draw count from 7 to 11, confirming that
triangle reduction alone is not a sufficient mobile or desktop cost model.

## Reproduction

```powershell
python tools/mmtrain/bench_scene_joint_frontier.py `
  --scene layered-aisles `
  --manifest out/geometry-refinement-pilot/motion-96.json `
  --meshes out/geometry-refinement-pilot/motion-meshes `
  --stock out/mixed-scene/stock --shader-root out/deps/bevy-smaa `
  --out out/scene-joint-frontier-layered-short-20261205.json `
  --frames 4 --batches 1

python tools/mmtrain/bench_scene_joint_frontier.py `
  --scene layered-aisles `
  --manifest out/geometry-refinement-pilot/motion-96.json `
  --meshes out/geometry-refinement-pilot/motion-meshes `
  --stock out/mixed-scene/stock --shader-root out/deps/bevy-smaa `
  --out out/scene-joint-frontier-layered-winner-a-20261205.json `
  --frames 48 --batches 5 `
  --only-subset BarramundiFish,FlightHelmet,Lantern,ToyCar
```

| Artifact | SHA-256 |
|---|---|
| Harness | `10cdc61698b5cc67f79c1d39d2f8291071a2e7a7faa3fa8d41c9a9ba86d72078` |
| Short screen | `1325b06f3cad439fb7ff633cbb00cfac86a56d1c4bcdcf64509d71cb1e47c252` |
| Long A | `0a4eb1c7c695366db8f7a6b5df116f539940a70a731053af1015818f55bbcef8` |
| Long B | `eb568ddc574a370c0baba092064a4f5994f08d0fa19df378ab2c51575ce0ecf5` |

Raw receipts remain under ignored `out/` paths. CPU selection, upload,
presentation, power, and physical-phone tiler costs are not measured.
