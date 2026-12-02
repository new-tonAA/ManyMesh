# Stock meshoptimizer failed the strict partition contract

The vendored position-only meshoptimizer reached every one of the
**683 exact node quotas** on 16 development models. The complete
eligibility gate admitted **zero models**, so a same-partition
PSNR or FLIP comparison is unavailable.

| First recorded rejection | Models | Explanation |
|---|---:|---|
| Invalid node edge incidence | 3 | Four of 683 output nodes had a nonmanifold edge or an inconsistent orientation. |
| Newly connected protected vertices | 12 | All node audits passed, then assembly hit the strict rejection of any new edge between locked positions. |
| Invalid assembled edge incidence | 1 | Node audits passed, then welding the node outputs produced invalid edge incidence. |

The first rejection is not an exhaustive characterization of each output.
The 12 new-edge cases need a separate compatibility check to distinguish
actual cross-patch conflicts from interior edges rejected by the blanket
contract. BC-6's rejection stays in force. Stock meshoptimizer measured in
BC-5 matches total faces with global physical borders fixed, while BC-6
also holds the original internal partition and its node quotas.

This result bounds the eligibility of the pinned position-only WASM
`LockBorder` comparator. It does not show that the stock simplifier loses
on images or that every upstream meshoptimizer configuration would fail
these constraints. No additional dependencies or builds were installed.

## Reproduction

```sh
python tools/mmtrain/prepare_partition_meshoptimizer.py \
  --ownership out/base-cut-bc2-ownership-20261202/ownership_receipt.json \
  --seams out/base-cut-bc1-seam-preflight-final-20261202/seam_preflight.json \
  --out out/base-cut-bc6-partition-meshopt-20261203
```

- [Frozen protocol](BASE_CUT_BC6_PROTOCOL_20261203.md)
- [All 683 node counts, flags, timings and first failures](base_cut_bc6_geometry_20261203.json)
