# Screen-area sensitivity policy (2026-12-05)

## Decision

The fixed `0.48` asset exclusion was too coarse: a sensitive asset was kept at
source even when its authored scale was below the calibration scale. The tested
extension converts isolated mean LDR-FLIP into a per-asset coarse-scale cap:

`cap = reference_scale * min(1, (flip_floor / isolated_flip) ** (1 / 2))`

The exponent `2` is frozen as a projected-area model, the reference scale is
`0.48`, and the absolute mean LDR-FLIP floor is `0.000100`. No threshold or
exponent sweep is reported.

On the 200-instance `display-wall` development scene, this area-aware policy
passed the local quality-and-cost screen in two long repeats. GPU p50 was
7.4133% and 6.8634% lower than source; PSNR changed by `-0.010944` dB and
LDR-FLIP by `+0.00006450`. The short repeat was also inside the image margins
but measured only 4.0045% faster, so the long repeats are the decision rows.

This is not yet a SIGGRAPH or generalization pass. The same frozen absolute
floor on `layered-aisles` derives caps of `0.48` for every asset, so it reduces
to the already-failed default policy: two repeats measured `-3.5211%` and
`-7.4406%`, with `-0.026093` dB PSNR and `+0.00016786` FLIP. The mechanism
therefore has one positive development scene and one negative transfer scene;
it remains conditional on an untouched licensed split, complete cost, and
additional assets.

## Protocol

Both scenes use the frozen source-versus-cluster2 renderer at 1280x720 with 4x
MSAA, three fixed eyes, 200 deterministic grid instances, 48 frames, five
timing batches, and Intel Iris Xe / D3D12 driver `31.0.101.4502`. The source
reference is the 2x supersampled full source with a linear-light 2x resolve.
The sensitivity prepass uses one isolated instance per asset at scale `0.48`.

## Display-wall long repeats

| Repeat | Source p50 (ms) | Area policy p50 (ms) | GPU delta | PSNR delta | SSIM delta | FLIP delta | Silhouette delta |
|---|---:|---:|---:|---:|---:|---:|---:|
| A | 13.220625 | 12.240547 | -7.4133% | -0.010944 dB | -0.00004807 | +0.00006450 | +0.00002206 |
| B | 13.300173 | 12.387326 | -6.8634% | -0.010944 dB | -0.00004807 | +0.00006450 | +0.00002206 |

The policy produced 13 indexed draws versus 7 source draws. The reported GPU
scope excludes CPU selection, buffer upload, presentation, and power.

## Layered-aisles transfer control

The same `0.000100` floor and exponent `2` produced no capped asset because all
seven isolated sensitivities were below the floor. Therefore the existing
layered-aisles long repeats are the exact control for this policy, not a tuned
replacement:

| Repeat | GPU delta | PSNR delta | SSIM delta | FLIP delta | Silhouette delta |
|---|---:|---:|---:|---:|---:|
| A | -3.5211% | -0.026093 dB | -0.00010739 | +0.00016786 | +0.00003255 |
| B | -7.4406% | -0.026093 dB | -0.00010739 | +0.00016786 | +0.00003255 |

This control fails both the quality-and-cost gate even though one timing repeat
exceeds 5%; it is retained to prevent promoting the display-wall result as a
general method.

## Cross-scene transfer

To test generalization without scene-local calibration, the mixed-scale
sensitivity receipt was used to derive the same floor/exponent-2 policy and
then applied unchanged to display-wall. The short screen was 6.3027% faster,
but lost 0.066155 dB PSNR, lost 0.00032286 SSIM, added 0.00035373 FLIP, and
added 0.00009187 silhouette XOR. This fails the quality floor. The display-wall
positive result therefore depends on scene-local calibration and is not a
held-out transfer result.

An explicit conservative fallback was then tested: assets absent from the
mixed-scale policy (`Avocado`, `FlightHelmet`, `WaterBottle`) were forced to
source. This restored the short-run quality margin (`-0.005374` dB PSNR,
`+0.00002081` FLIP), but the long repeats were `-7.6910%` and `-3.2129%` GPU
p50. The quality-safe policy is therefore cost-inconclusive, not a pass. A
diagnostic that allowed only the small unknown `WaterBottle` to coarse-render
was just `-1.0443%` faster and still added `+0.00006192` FLIP; face count is not
a sufficient fallback model.

## Reproduction

```powershell
python tools/mmtrain/derive_sensitivity_policy.py `
  out/asset-lod-sensitivity-display-wall-20261205.json `
  --calibration-assets AntiqueCamera Avocado FlightHelmet GlassVaseFlowers `
  --heldout-assets SheenCloth ToyCar WaterBottle `
  --absolute-threshold 0.000100 --scale-exponent 2.0 `
  --out out/asset-lod-sensitivity-display-wall-area-policy-20261205.json

python tools/mmtrain/bench_scale_quality_floor_mix.py `
  --scene display-wall `
  --manifest out/geometry-refinement-pilot/motion-96.json `
  --meshes out/geometry-refinement-pilot/motion-meshes `
  --stock out/mixed-scene/stock --shader-root out/deps/bevy-smaa `
  --out out/scale-quality-floor-display-wall-area-long-a-20261205.json `
  --frames 48 --batches 5 --dense-count 200 --thresholds 0.48 `
  --sensitivity-policy out/asset-lod-sensitivity-display-wall-area-policy-20261205.json
```

Repeat B uses the same command with output suffix `long-b`.

The cross-scene check used the mixed-scale receipt and the same derivation
arguments, then ran the display-wall command with
`--sensitivity-policy out/asset-lod-sensitivity-mixed-area-transfer-policy-20261205.json`
and a 16-frame, two-batch output.

| Artifact | SHA-256 |
|---|---|
| Display-wall area policy | `c6184c55b138a684b5f41ca93867bf4edd5187b09ca0e9c39b650acfa9604b86` |
| Display-wall short | `fc5c2e7fcc5f6977c4e37c1839d99c0c0bc97014d56bcd15ac6e302acddfb8d1` |
| Display-wall long A | `adebe3f5376b7de891afd02de22c8817d4f2c59cfd69aea4613faa46ca918af1` |
| Display-wall long B | `334a147fbd96d90db66e3f601cbdb80c6a8945d155ea8aa0d8662c805d11801d` |
| Layered-aisles area policy | `9ea1977c25d021297c85ad82ec91209e90fcbc5ceeab2e926bb6d4d69fa4722d` |
| Layered-aisles long A control | `ffc31e9b89758f651d7754b9d7fa812ab38efc53770365244bc36c51c7609b0d` |
| Layered-aisles long B control | `c1bd01a4e1618b229fd8d8810a10061e72984c3d757fcec5fa0c4100b55ea69a` |
| Mixed-scale-derived transfer policy | `e7ef206ccb7fdc36c7b4d782d6ab45b03e43a87d45cbb9bc35c22f42dc04ce33` |
| Cross-scene transfer short | `bb9060adee8df3d71c3ba5b406ed848b9872682c9ed96093ab4946154eb6a985` |
| Unknown-source transfer short | `41fb6e3544edcd284c47f1bd1388bd75a7fbbd84505d1d4c1b890ebc91586a1e` |
| Unknown-source transfer long A | `91308ffb67a9fb2ac8e5d2574a7519fd4998664a9e66cfbca5d8e7451a3f72e0` |
| Unknown-source transfer long B | `d905945a589e92d98d2651b1f24adbd63626fc2f228c014533dc3628303baf9d` |
| WaterBottle fallback short | `97383c57d453efa800398e0a17054a74b949121223df9a3da6b2f2c3ec38ebac` |

Raw receipts remain under ignored `out/` paths. The source scripts and this
decision record are the reviewed artifacts.
