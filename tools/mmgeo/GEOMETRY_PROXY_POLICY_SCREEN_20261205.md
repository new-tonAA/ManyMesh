# Geometry-only sensitivity proxy screen (2026-12-05)

## Decision

The first geometry-only quality model transfers better than the asset-name
policy, but it does not yet produce a performance method. For each asset, the
policy measures the fraction of source triangle area absent from the pinned
cluster2 cut. A conservative FLIP-per-area upper envelope is calibrated on four
mixed-scale assets, then applied to every asset in the stock manifest,
including assets not present in the calibration receipt:

`predicted_flip = area_loss_fraction * max(calibration_flip / area_loss_fraction)`

The coarse-scale cap uses the frozen absolute FLIP floor `0.000100`, reference
scale `0.48`, and exponent `2`. No asset-name, face-count, or scene-local
fallback is used.

On display-wall, the policy preserved image quality in two long repeats but
cost was unstable: GPU p50 was `-4.8357%` and `-7.0016%`, with PSNR `-0.004474`
dB and FLIP `+0.00004468`. On layered-aisles, image quality also transferred
(PSNR `-0.002817` dB, FLIP `+0.00004432`), but GPU p50 was `+0.2316%` and
`-1.2272%`. The geometry proxy is therefore retained as a **quality-transfer
baseline**, not advanced as a performance candidate. It shows that a
geometry-derived risk estimate can avoid the large cross-scene quality failure,
but it does not predict enough GPU savings.

## Protocol

The policy is derived from the mixed-scale isolated sensitivity receipt and
then applied unchanged to display-wall and layered-aisles. Each scene uses 200
deterministic instances, 1280x720, 4x MSAA, three fixed eyes, 48 frames, five
timing batches, and Intel Iris Xe / D3D12 driver `31.0.101.4502`. The reference
is the full source rendered at 2x resolution and resolved with a linear-light
2x box. Short rows use 16 frames and two batches only for pre-screening.

## Results

| Scene / repeat | GPU p50 delta | PSNR delta | SSIM delta | FLIP delta | Silhouette delta |
|---|---:|---:|---:|---:|---:|
| display-wall short | -7.4120% | -0.004474 dB | -0.00002974 | +0.00004468 | +0.00001194 |
| display-wall long A | -4.8357% | -0.004474 dB | -0.00002974 | +0.00004468 | +0.00001194 |
| display-wall long B | -7.0016% | -0.004474 dB | -0.00002974 | +0.00004468 | +0.00001194 |
| layered-aisles short | -4.3433% | -0.002817 dB | -0.00001895 | +0.00004432 | +0.00000796 |
| layered-aisles long A | +0.2316% | -0.002817 dB | -0.00001895 | +0.00004432 | +0.00000796 |
| layered-aisles long B | -1.2272% | -0.002817 dB | -0.00001895 | +0.00004432 | +0.00000796 |

The image metrics are inside the current development margins, but neither
scene has two long repeats above the 5% GPU-cost gate. CPU selection, upload,
presentation, power, phone timing, and LPIPS remain unmeasured.

## Reproduction

```powershell
python tools/mmtrain/derive_geometry_proxy_policy.py `
  out/asset-lod-sensitivity-20261205.json `
  --mesh-root out/mixed-scene/stock --stock out/mixed-scene/stock `
  --calibration-assets AntiqueCamera GlassVaseFlowers IridescenceLamp Lantern `
  --heldout-assets SheenChair SheenCloth StainedGlassLamp ToyCar `
  --absolute-threshold 0.000100 --reference-scale 0.48 --scale-exponent 2.0 `
  --out out/asset-lod-geometry-proxy-policy-20261205.json
```

The two scene benchmark commands use the normal `bench_scale_quality_floor_mix.py`
invocation with `--sensitivity-policy` set to the generated policy, scene set
to `display-wall` or `layered-aisles`, and output suffixes matching the table.

| Artifact | SHA-256 |
|---|---|
| Geometry proxy policy | `0aed8875573f4ed3787f67914247afc8958d748bab92a08f6ae31ccac2239962` |
| Display-wall short | `e1ff7fb009e8284af2e9741fcaa29b96e0db5357451dbdc7ee036ae99c4751b1` |
| Display-wall long A | `c280a8e950277eb8a5b6aa04ff5d55e69267977650c78835f08d29d64e8912d6` |
| Display-wall long B | `068cad38d9a18faf925efe22b3d5bc4ef600ecf33841b3c8a3ce5557787cf66b` |
| Layered-aisles short | `5d4c83874e5a1e428433149ab899864c7df194004bd6c2607b1a4abef3625704` |
| Layered-aisles long A | `c283207b42f96d97bf7d9310772c696710f9b246e94d074e05f1386b0d0b1638` |
| Layered-aisles long B | `763685369ddbcea5eb8167494ca59842f150f5c937c7bbb6a905d16965828af0` |

Raw receipts remain under ignored `out/` paths. The source script and this
decision record are the reviewed artifacts.
