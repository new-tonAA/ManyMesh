# BC-4. Quadric memory at a simplification restart

Does restarting the surface error model from a partially simplified mesh
damage the final exact-quota cut? The matched comparator is BC-3 endpoint
QEM with accumulated source quadrics. Restart one arm at a fixed
intermediate face count using only current triangles to rebuild its
quadrics. A loss below 0.5 dB would weigh against a large effect of this
mechanism under the tested conditions.

[Garland and Heckbert](https://www.cs.cmu.edu/~garland/quadrics/) accumulate
the two endpoint quadrics at each contraction to retain the input-plane
approximation. ManyMesh's `CornerSimplifier.cpp` initializes quadrics from
the current input unit of each simplification call, and `LodGraph.cpp`
simplifies emitted child meshes during construction. This experiment
simulates one restart of the error model under fixed final constraints.
It tests error memory and supplies no new simplification method.

## Frozen development comparison

- Reuse all 16 BC-3 models, immutable source ownership, 683 exact node quotas,
  the same seam locks, endpoint options, legal-collapse requirements and
  full original source references. Preserve the source-slot owner of every
  surviving triangle.
- Start both arms with a single shared sequence of floor-constrained endpoint
  QEM contractions. Stop after half the required collapses, rounded down.
  One branch retains the accumulated quadrics; the other sums current
  incident triangle plane quadrics using the same area weights and precision.
  Both rebuild the queue over the same active edges. Keep positions, quotas,
  topology, seam locks, placement options and other gates fixed at the fork.
- Require the retained arm to reproduce the BC-3 exported OBJ bytes before
  reusing its images. Require exact final per-node faces, protected seam
  incidence and original endpoint coordinates, valid welded topology and
  matching cut-open patch topology for both arms. Record all eligibility
  failures and keep them out of comparative scoring.
- Capture the restarted arm on the pinned Iris Xe renderer at 640×360 with
  full-resolution 4× MSAA and the same 24 poses per model. Report paired
  PSNR, SSIM, LDR-FLIP, silhouette XOR, sampled surface distance and normal
  agreement, plus CPU solver time. Compare the archived ManyMesh and
  meshoptimizer arms at the same overall count as context. Verify the scored
  images and the primary result in a separate audit.
- Primary effect is retained minus restarted PSNR. Use 20,000 source-group
  bootstrap samples with seed 20261204. On the full cohort an interval
  inside [-0.5, +0.5] dB supports a small effect. A lower bound of 2.32 dB is
  substantial relative to half the 4.636 dB BC-3 remainder. An upper bound
  below -0.5 dB supports a restart benefit. Other complete-cohort results
  are intermediate. Any exclusion leaves the whole-cohort gate unresolved.

The restart can change the collapse ordering and final triangulation. This
development test holds the final seam contract fixed and uses one restart;
the archived hierarchy's actual stage quotas, regrouping, attributes,
moving cuts and mobile timing are outside its scope.

## Reproduction

Run from the workspace root in the existing WSL distro. Here `python` is
`/root/manymesh-metrics/bin/python`. Reuse the BC-1 through BC-3 output trees
and their pinned renderer inputs.

```sh
python tools/mmtrain/prepare_quadric_restart_control.py \
    --ownership out/base-cut-bc2-ownership-20261202/ownership_receipt.json \
    --seams out/base-cut-bc1-seam-preflight-final-20261202/seam_preflight.json \
    --out out/base-cut-bc4-quadrics-20261202
python tools/mmtrain/score_quadric_restart_control.py \
    --geometry out/base-cut-bc4-quadrics-20261202/geometry_receipt.json \
    --out out/base-cut-bc4-iris-xe-20261202
python tools/mmtrain/audit_quadric_restart_scores.py \
    out/base-cut-bc4-iris-xe-20261202/score_receipt.json \
    --geometry out/base-cut-bc4-quadrics-20261202/geometry_receipt.json \
    --out out/base-cut-bc4-iris-xe-20261202/score_audit.json
```
