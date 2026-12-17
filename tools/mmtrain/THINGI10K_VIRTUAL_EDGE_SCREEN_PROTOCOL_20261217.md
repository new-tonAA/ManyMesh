# Thingi10K virtual-edge eligibility screen (2026-12-17)

## Question and decision

Can the pinned community port of Liu et al.'s wild-mesh simplifier exercise its
virtual-edge mechanism on licensed, multi-component Thingi10K assets and still
produce outputs eligible under ManyMesh's exact-face, topology, and source
boundary contract? This is a feasibility screen only; it does not score image
quality or evaluate a new ManyMesh algorithm.

## Frozen cohort

`select_thingi_virtual_edge_screen.py` selects three unique Thing IDs in each
of four strata: 2-4 or 5-16 metadata components, crossed with 1,000-5,000 or
5,001-20,000 faces. It accepts only CC BY, CC BY-SA, or Public Domain entries
marked by Thingi10K as having no duplicate or degenerate faces and manifold
edges and vertices. Selection uses SHA-256 ranking with seed
`ManyMesh-WildMesh-VirtualEdges-2027-v1`; metadata CSV hashes and the resulting
asset manifest are recorded with the run. Downloads use the pinned Hugging Face revision `1e52df627995ba43b7b91143af4bed86f570037a` while retaining the original Thingiverse URL for attribution. No image metric is inspected during
selection or feasibility screening.

## Frozen operation and gate

- Implementation: the MIT community port
  `illusioneering/textured-mesh-simplification` at
  `3b9195cb75cf32014bf7a0ff0b1e42f94ecc5fe9`. Use the unmodified default
  virtual-edge and welding policies; this is not the paper authors' reference
  implementation.
- Convert each STL triangle soup to OBJ without changing its coordinates, then
  request exactly `floor(source_faces / 2)` faces. No parameter sweep or
  retry at a nearby budget is allowed.
- Record source and measured connected components, generated virtual edges,
  realized face count, CPU wall time including Node startup, and output topology.
- A result is eligible only if the port generates at least one virtual edge,
  reaches the exact requested face count, has no degenerate, repeated, or
  duplicate triangles, is consistently oriented and edge-manifold, and has
  the exact frozen source boundary signature used by the existing Wild Mesh
  baseline checker.
- If zero outputs pass, stop this compatibility line. Do not score images or
  reinterpret near-budget or boundary-changing outputs as quality evidence.
  If any pass, freeze a separate matched-quality protocol before rendering.

## Reproduction

The selector writes a manifest outside version control under
`out/thingi10k-metadata/virtual-edge-screen-20261217/`. The runner downloads
only those manifest entries, with the existing 24 MiB per-file and 160 MiB
total limits, and writes raw per-asset receipts beside the assets. Invoke from
WSL Ubuntu with the pinned port checkout and the source tree mounted at
`/mnt/e/ManyMesh`:

```sh
python3 /mnt/e/ManyMesh/tools/mmtrain/select_thingi_virtual_edge_screen.py \
  /mnt/e/ManyMesh/out/thingi10k-metadata \
  /mnt/e/ManyMesh/out/thingi10k-metadata/virtual-edge-screen-20261217/selection.json
python3 /mnt/e/ManyMesh/tools/mmtrain/run_thingi_virtual_edge_screen.py \
  /mnt/e/ManyMesh/out/thingi10k-metadata/virtual-edge-screen-20261217/selection.json \
  /mnt/e/ManyMesh/out/thingi10k-metadata/virtual-edge-screen-20261217/assets \
  /mnt/e/ManyMesh/out/thingi10k-metadata/virtual-edge-screen-20261217/result.json \
  --repo /mnt/e/ManyMesh/out/external-textured-mesh-simplification \
  --port /mnt/e/ManyMesh/out/external-textured-mesh-simplification/src/simplification/simplify.ts \
  --revision 3b9195cb75cf32014bf7a0ff0b1e42f94ecc5fe9
```

## Limits

This cohort is selected from development metadata, not an untouched
confirmation set. The port is agent-engineered and not author-validated. A
passing feasibility gate would only permit a later, separately frozen quality
comparison; it would not establish fidelity to the paper, an algorithmic
improvement, mobile performance, or novelty.

## Attempt record

The 12-entry manifest was generated before running the simplifier. On
2026-12-17, downloading from the original Thingiverse URLs returned HTTP 403;
the pinned Hugging Face mirror then failed from WSL with `Network is
unreachable`. No selected asset was downloaded, simplified, or scored, so this
attempt has no algorithm result and does not change the frozen cohort. The
existing 14-asset receipt provides a separate local audit: four assets did
generate virtual edges, and none passed the exact-face/topology/boundary gate
(see the [baseline result](WILD_MESH_BASELINE_RESULT_20261217.md)).
