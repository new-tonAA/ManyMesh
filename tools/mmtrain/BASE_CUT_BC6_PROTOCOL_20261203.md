# BC-6. Stock simplification inside the same final partition

How much of the gap to stock meshoptimizer survives when it must simplify
the same source node patches at the same node quotas? Run the vendored
position-only WASM simplifier with its standard `LockBorder` option inside
each BC-3 source patch. Compare against the audited BC-3 endpoint QEM.
Unlike the global stock comparison, both arms face the same final source
partition, protected seams and face quotas.

## Frozen conditions

- Use the 16 BC-3 eligible model inputs and all 683 verified source node
  quotas. Use the same source slots, original borders, normalized units and
  neutral material. Keep the global equal-total-face meshoptimizer context.
- Supply only the original source triangles in each patch. Skip the
  simplifier call for any patch already at its quota. No target tuning,
  attribute weighting, permissive mode or fill-in geometry. The repository's
  vendored JS exposes `LockBorder`, while exact node seam equality and
  protected shared vertex incidence are enforced by independent postchecks.
- Require exact face count in every node, original cut-open patch topology
  and directed border, unchanged locked source vertex ownership, no newly
  connected locked vertex pair, and valid assembled topology. If any node
  fails, exclude the entire model from the quality comparison, recording
  the individual result. Keep source eligibility failures separate from
  image outcomes.
- If at least one model qualifies, score the admitted same-quota pairs on
  the pinned Iris Xe 640×360 4× MSAA pipeline with 24 matched views per
  model, against their original source meshes. Report PSNR, SSIM, LDR-FLIP,
  silhouette XOR and geometry metrics. Independently rehash the image
  captures and reproduce PSNR. Global stock results remain context since
  they match only total faces. Report build cost separately.
- The primary delta is constrained stock meshoptimizer minus endpoint-QEM
  PSNR. Bootstrap source groups with 20,000 draws and seed 20261206.
  Require all 16 models for a cohort-level decision. A 95% lower bound
  above 2.0 dB with lower mean FLIP supports a substantial solver effect.
  An interval inside ±0.5 dB supports a small effect. Any exclusion leaves
  the cohort gate unresolved. Eligible subset measurements describe their
  own population.

The comparator is a static constrained use of the vendored simplifier.
It does not reproduce the separate upstream meshoptimizer hierarchy
construction and supplies no new method or deployment result.
