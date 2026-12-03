# BC-14. Select individual seams by rendered error

Can directly measured MSAA image loss combine the tested alternatives
into a better static partition at the same per-node face count? This
is an offline intervention on the existing BC-13 candidate menu.
Image-driven simplification and fixed-budget mesh optimization already
use rendering to choose geometry edits. The experiment measures this
choice rule under the tested fixed-interface contract.
[Image-driven simplification](https://faculty.cc.gatech.edu/~turk/my_papers/image_simp_tog2000.pdf) ·
[Image-driven mesh optimization](https://repository.gatech.edu/server/api/core/bitstreams/86062420-b350-49d7-b2b1-1d56c387e2bc/content)

- Use the 11 BC-13 development models and their 40 accepted pairs. Replay
  each BC-12 and BC-13 simplified patch from its archived WASM response.
  Verify the three whole-model OBJ hashes, exact quotas, and all selectable
  source and simplified states. Keep all other pairs at BC-12.
- In the BC-12 context, test one pair at a time with the facing-only and
  visibility-aware alternatives. Compare the actual rendered RGB squared
  error against the full source, using even azimuth indices 0, 2, 4, 6, 8,
  and 10 at the nearer archived distance. Keep BC-12 if neither improves.
  Prefer facing-only if both distinct alternatives have the same lower
  summed error. A byte-identical candidate can reuse its capture.
- Apply all choices together to produce one static mesh per asset and
  verify its exact counts and topology. Re-render the combined mesh to
  measure interactions. Score it at the six odd azimuths at both archived
  distances. No view from those directions is used for selection. All
  captures use the same Iris Xe renderer, 640×360, native 4× MSAA and
  neutral material.
- Compare held-out PSNR, LDR-FLIP, SSIM and silhouette XOR to BC-12 and
  both uniform BC-13 arms on the identical test views. Include global
  stock as context at the same total face count with its distinct patch
  constraints. Report selection time, how many pairs change, sampled
  surface quality and source-group intervals with 20,000 draws and seed
  20261214. Require the lower PSNR bound above +0.5 dB and upper FLIP bound
  below zero against all three matched partition controls to advance.
  If any result is ineligible, retain its cause and restrict statistics
  to admitted pairs of assets.

This is an offline selector with one independent trial per local edit,
not a bound on the best possible combination. It leaves held-out assets,
hierarchy transitions, global intersection checks and phone timings open.
