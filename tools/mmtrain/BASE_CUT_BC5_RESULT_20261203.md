# Replaying actual intermediate DAG quotas produced mixed results

At matched final face counts and node quotas, moving from direct
simplification to the actual Linux hierarchy schedule changed mean PSNR by
**+0.543 dB on Iceplant** and **−0.562 dB on Ottoman**. LDR-FLIP followed
the PSNR direction on both. The result is mixed under the frozen rule.
Both QEM schedules trail a stock meshoptimizer cut at equal total faces.

## Matched quality

The reference is the original high-detail source on each model. All
arms used Iris Xe via WSLg D3D12, 640×360, 4× MSAA, and 24 fixed
view-distance pairs per model. These are two reused development
assets. The native arm comes from the verified Linux DAG, and
meshoptimizer uses its global border lock. The latter matches
total faces but does not have the same interior partitions.

| Model | Arm | Faces | PSNR (dB) ↑ | SSIM ↑ | LDR-FLIP ↓ | Silhouette XOR (% pixels) ↓ |
|---|---|---:|---:|---:|---:|---:|
| Iceplant | Direct QEM | 6,546 | 59.957 | 0.999776 | 0.000178 | 0.0150 |
| Iceplant | Actual stage QEM | 6,546 | 60.500 | 0.999805 | 0.000169 | 0.0137 |
| Iceplant | Native Linux DAG | 6,546 | 60.611 | 0.999808 | 0.000170 | 0.0139 |
| Iceplant | Stock meshoptimizer | 6,546 | 64.106 | 0.999909 | 0.000121 | 0.0083 |
| Ottoman | Direct QEM | 2,118 | 47.979 | 0.994658 | 0.002359 | 0.2295 |
| Ottoman | Actual stage QEM | 2,118 | 47.417 | 0.994653 | 0.002385 | 0.2028 |
| Ottoman | Native Linux DAG | 2,118 | 48.370 | 0.994904 | 0.002365 | 0.2060 |
| Ottoman | Stock meshoptimizer | 2,118 | 55.116 | 0.998438 | 0.001513 | 0.0635 |

The staged arm had lower p95 surface distance than direct QEM on both
models (0.001705 versus 0.001735 on Iceplant and 0.010332 versus 0.010395
on Ottoman in normalized units). Normal agreement also improved on both
(mean absolute dot 0.953961 versus 0.951983 and 0.985409 versus 0.985068).
Ottoman's silhouette and sampled geometry metrics therefore disagree with
its PSNR and FLIP. See the per-view receipt for all arms and raw values.

## Eligibility and verification

Iceplant retained one identical native node in the two experimental arms.
The endpoint control stopped at 38 faces for a 36-face quota. The other
120 of 121 selected nodes accounted for **99.05%** of the original face
slots. The staged arm met 254 of 255 intermediate quotas. Ottoman
matched all 22 selected nodes and all 66 intermediate stages, including
six real merges, with **100%** input-face coverage. The mixed Iceplant
arms use the same fallback patch and source-coordinate rounding rule.

Both assets met the final face, source border, welded topology and
node boundary checks. The new Ottoman stock arm also met 2,118 faces and
the assembled topology and border gates. The independent audit verified
all 16 camera sweeps, all **192** capture hashes and the PSNR deltas from
the raw PNGs. Maximum PSNR disagreement was below 1e-14 dB. Source loading,
both QEM solves, topology audits and export together took 15.65 s and
5.99 s respectively. Those Python preparation totals carry no runtime
frame performance claim.

## Decision

These schedules do not provide a repeatable large loss across the two
fixtures. Iceplant is a chain-only example. Ottoman has six merges, and
comparative quality after a schedule change is still open on a broader
asset set. The next useful baseline is stock meshoptimizer operating
inside the same verified final partition and at each node's quota. That
comparison separates some of the interface constraint from the difference
between the simplifiers. This study supplies no new-method or mobile result.

- [Frozen protocol](BASE_CUT_BC5_PROTOCOL_20261203.md)
- [Per-node geometry eligibility](base_cut_bc5_geometry_20261203.json)
- [Per-view metrics and capture receipt](base_cut_bc5_scores_20261203.json)
- [Independent PSNR audit](base_cut_bc5_scores_AUDIT_20261203.json)
