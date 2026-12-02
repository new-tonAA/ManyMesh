# BC-3. Endpoint placement under exact node quotas

Can removal of the midpoint and quadric-minimum placements account for a
large part of the 5.489 dB gap that remained under the matched BC-2 node
quotas? Reuse the same source, partitions, seams, exact per-node face count,
QEM score and collapse legality checks. Compare against BC-2 quota QEM.
The one intervention rejects any candidate target unequal to both current
endpoints. A penalty of at most 0.5 dB across the complete 16-model cohort
would weigh against a large placement effect under this solver.

Source vertex positions are a classical placement option in
[quadric simplification](https://www.cs.cmu.edu/~garland/quadrics/). The
[BC-2 coordinate audit](base_cut_bc2_placement_20261202.json) motivates
this ablation. ManyMesh itself allows non-endpoint targets, so this
intervention measures a counterfactual restriction in QEM.

## Frozen comparison

- Use the entire 16-model BC-2 eligible set and all 683 matched node quotas.
  Reuse its hash-bound ownership data, input meshes, exact seam locks and
  source RGB references. The baseline is the exact-quota QEM arm, with the
  archived ManyMesh and meshoptimizer scores available on the same models.
- Apply the BC-2 cut-open patch and assembled mesh audits. Also require that
  every surviving position is an exact original position. A run that stalls
  above the total or per-node targets is an eligibility failure. Use only
  valid pairs for image scoring and mark attribution to the entire cohort
  unresolved if any asset drops.
- Capture one new arm at 640×360 full-resolution 4× MSAA on the pinned Iris
  Xe renderer, with the same 24 view/distance pairs as BC-2. Report paired
  PSNR, SSIM, LDR-FLIP, silhouette XOR, sampled surface distance and normal
  agreement. Rehash and independently check PSNR from the source frames.
  Report offline solver time separately.
- The difference is free-placement minus endpoint-only PSNR. Bootstrap the
  eligible source groups 20,000 times with seed 20261203. On the complete
  cohort, an interval entirely inside [-0.5, +0.5] dB supports a small
  effect. A lower bound of at least 2.75 dB supports a substantial endpoint
  restriction effect. An upper bound below -0.5 dB supports an endpoint
  benefit. Any other result remains intermediate under these thresholds.

These are reused development assets. Split placement and topology as
explanatory factors only to the extent that the tested interventions allow.
Changing placement candidates can also change the accepted edge sequence and
final tessellation. The experiment does not compare intermediate DAG collapse
sequences or hold final triangle connectivity fixed.

## Reproduction

Run from the workspace root in ManyMesh's WSL distro using the existing
`/root/manymesh-metrics/bin/python` and BC-1 and BC-2 outputs.

```sh
python tools/mmtrain/prepare_endpoint_quota_control.py \
    --ownership out/base-cut-bc2-ownership-20261202/ownership_receipt.json \
    --seams out/base-cut-bc1-seam-preflight-final-20261202/seam_preflight.json \
    --out out/base-cut-bc3-endpoints-20261202
python tools/mmtrain/score_endpoint_quota_control.py \
    --geometry-receipt out/base-cut-bc3-endpoints-20261202/geometry_receipt.json \
    --out out/base-cut-bc3-iris-xe-20261202
python tools/mmtrain/audit_endpoint_quota_scores.py \
    out/base-cut-bc3-iris-xe-20261202/endpoint_score_receipt.json \
    --geometry-receipt out/base-cut-bc3-endpoints-20261202/geometry_receipt.json \
    --out out/base-cut-bc3-iris-xe-20261202/endpoint_score_audit.json
```
