# BC-7. Check actual conflicts between independently selectable patches

BC-6 rejected 12 exact-quota stock outputs at the blanket check against
new edges joining locked vertices. This separate experiment asks whether
the new edges conflict across source and simplified patches at a fixed
partition. Reuse the unmodified BC-6 indices and quotas so that the only
intervention is how compatibility is checked.

[Multi-Triangulation](https://person.dibris.unige.it/puppo-enrico/abstracts/ieee-vis97.html)
already represents compatible variable-resolution mesh fragments. The
first target here is a concrete fixed-partition test of BC-6's first
failures. It is not a novelty claim or a full DAG implementation.

## Frozen qualification rule

Each of the 16 BC-6 models has two states per final patch: original source
triangles and the exact vendored meshoptimizer output. A whole model
qualifies only if all the following hold.

1. Each simplified patch meets its node quota and has the same oriented
   boundary and component topology as its source patch. Its vertex slots
   are a subset of that patch's original source slots.
2. For each vertex incident to multiple patches, preserve every patch's
   fan endpoints in the vertex link. The link is the graph of the opposite
   corner pairs incident to that vertex. Joining the same fan endpoints
   across fixed interfaces preserves the assembled link connectivity.
3. Every edge except an original shared interface edge may occur in
   at most one patch across both states. Original shared interface edges
   keep their exact orientation and owner incidence. Every unoriented
   triangle may occur in at most one patch across both states.
4. Independently audit the assembled all-source and all-simplified
   geometry. Any new edge admitted at this stage must be an interior
   edge with two incident faces in one patch. Preserve each locked slot's
   patch membership and original source boundaries.

These local tests cover combinatorial edge and vertex-link gluing for
any independent choice of the two states at this fixed partition.
They do not test global surface intersection or the other cuts and
intermediate boundaries of the original hierarchy. Record any duplicate
edge, face or vertex-fan witness. An empty eligible set closes this
specific replacement gate. For any models that pass, compare to BC-3
endpoint QEM with exact total and node counts on the same 24 Iris Xe
views and report only the eligible subset. Other conditions and metrics
follow BC-6.

## Reproduction

Use the original BC-6 response files and the existing workstation Python.

```sh
python tools/mmtrain/check_partition_patch_compatibility.py \
  --ownership out/base-cut-bc2-ownership-20261202/ownership_receipt.json \
  --seams out/base-cut-bc1-seam-preflight-final-20261202/seam_preflight.json \
  --bc6 out/base-cut-bc6-partition-meshopt-20261203/geometry_receipt.json \
  --out out/base-cut-bc7-patch-compatibility-20261203
OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 python tools/mmtrain/score_compatible_partition_meshopt.py \
  --geometry out/base-cut-bc7-patch-compatibility-20261203/geometry_receipt.json \
  --out out/base-cut-bc7-iris-xe-20261203
python tools/mmtrain/audit_compatible_meshopt_scores.py \
  out/base-cut-bc7-iris-xe-20261203/score_receipt.json \
  --geometry out/base-cut-bc7-patch-compatibility-20261203/geometry_receipt.json \
  --out out/base-cut-bc7-iris-xe-20261203/score_audit.json
```
