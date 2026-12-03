# BC-16. Compare with an exact-face stock cluster LOD cut

Compare the fixed BC-15 capacity-eight partition with the unmodified
meshoptimizer v1.3 demo's first coarser cut. Use the stock cut's actual
triangle count to set the comparator budget. This is a static comparison
against a maintained cluster hierarchy. [Upstream cut selection](https://github.com/zeux/meshoptimizer/blob/v1.3/demo/nanite.cpp)

## Pre-score correction

The initial geometry replay exposed a vertex-count error in the vendored
JavaScript wrapper. With stride three it passed the length in coordinate
scalars as the number of vertices to the embedded WASM. Changing the batch
changed some identical patch responses. Before any new images were scored,
the protocol was amended to replay the original BC-15 bytes from the hashed
requests and responses and use the same embedded WASM with a corrected
vertex count for every new grouped quota. The BC-15 partition remains a
fixed historical input. No new experiment edits the vendored module.

- Use the 12 BC-15 development assets, frozen source OBJ hashes, and the
  original geometry-only evaluation. Supply the stock demo with positions
  and triangles only. The renderer's synthetic UVs must not create asset
  attribute seams in the simplifier. Scale input positions by the power of
  two used by the existing upstream bench. Verify the stock level-zero
  triangle multiset including orientation, then recover the exact source
  endpoint slots for its level-one export. Pin the unmodified demo binary
  and v1.3 source commit. Disable the unrelated ray-tracing config env var.
- Require native level one to be within 10% of the original BC-15 face
  target. It must preserve the original directed physical boundary and
  manifold component signature. Report failures and measured face counts
  before image comparison. Keep any different topology as an exclusion.
- Keep the original BC-15 effective groups and source patches. Replay the
  original group-eight bytes from the archived responses before changing
  any quota. Run all new quotas in both forward and reverse request order
  with the corrected wrapper. Require the same output indices and error. For
  each group, compute its old quota times the new-to-old total ratio.
  Candidate quotas include its old quota and the nearest parity-compatible
  quota to that ideal, with offsets of 0, ±2, ±4, ±8, ±16, ±32, and ±64
  faces. Bound them by the source group size and exclude failures. Use the
  admitted quotas to match the total exactly, minimizing the sum of squared
  deviation from ideal divided by old quota. Break ties by sorted candidate
  and group order. Recheck group borders, selectable topology, and mixed
  assemblies. Do not adjust stock triangles or retile the comparison group.
- Render only admitted exact-face pairs against the archived full source
  on all 24 BC-15 cameras at 640×360, with neutral material and native 4×
  MSAA on Iris Xe. Record PSNR, SSIM, LDR-FLIP, silhouette XOR, sampled
  geometry and normal error, and offline preparation cost. Report the stock
  count, budget eligibility, and topological exclusions for every model.
- Aggregate per asset, then by source group. Use 20,000 paired bootstrap
  draws with seed 20261216 and independently reproduce PSNR and FLIP from
  raw pixels. Require eight admitted models for a cohort decision. Only
  a lower PSNR bound greater than +0.5 dB and upper FLIP bound below zero
  for retargeted groups minus stock advances the static quality gate.

The reserved confirmation assets remain unused. Neither arm is tuned to
the evaluation images. This comparison does not estimate equal-time cost,
switching granularity, or temporal artifacts.
