# Independent mesh exchanges and their image error, 2026-12-21

**Decision.** The representation can reach the exact whole-mesh witness
that the [previous frozen forest](REFINEMENT_SUPPORT_RESULT_20261221.md)
could not match. All 3,937 even face counts from 7,872 to 15,744 are
attainable. Three-view selection passes **zero of five** combined transfer
gates. Direct knowledge of the scoring views reduces optimal image SSE
substantially but leaves four sampled geometry regressions across five
budgets. Close this transfer control. Keep the representation as a
development fixture and the oracle as a diagnostic.

## How large must an independent edit be?

The [endpoint proof and preflight](ENDPOINT_REFINEMENT_PROTOCOL_20261221.md)
give the following bound. Partition the two face lists into binary
replacements. Every combination must be valid, with no intermediate
triangles or dependencies within a stage. On a shared directed edge, both
incident occurrences of that direction must be assigned to the same
choice, or some selection doubles the incidence. Across an edge unique
to one side, the opposite incidences must stay together, or a new boundary
appears. Closing these equalities gives the finest partition for directed
edge incidence. It realizes the bound for that contract since each
direction of a shared edge is always present exactly once and unique edges
enter or leave in pairs. Full manifold validity needs further checks.

For the exposed Monkey OBJ and meshoptimizer v1.3 at exactly 7,872 faces,
the largest forced side contains **7,600 faces**. Of 68 changed components,
seven exceed 128. The 71-region calibration has 203 changed components,
11 over budget, peak 1,970 and 18 simple-disk failures. This rules out
both direct independent exchanges at 128, regardless of grouping. It
does not rule out ordered updates or additional geometry.

All 17 snapshots at 15,744 minus 492 times the grid index passed exact
quota, triangle uniqueness, nondegeneracy, oriented edge, vertex-link and
168 directed exterior-edge checks. Every simplification starts from the
original. The last index list matches the external witness exactly.
Of 136 forward pairs, 52 pass the size bound and 32 pass the initial
simple-disk screen as well. No path reaches the endpoint under that screen.
The minimum peak ignoring disk feasibility is 30 over paths on this grid.
The only adjacent-pair disk failure is a 28-to-14 exchange at indices
4 to 5 whose rim revisits vertex 2249.

The [sector check](ENDPOINT_FAN_PROTOCOL_20261221.md) temporarily labels
each sector of a vertex by its directed link endpoints and verifies
matching disks before identifying the copies again. It accepts 43 of
the 52 bounded pairs. Among these the minimum stage count is six, with
29,288 changed face occurrences and path 0, 2, 4, 8, 11, 15, 16 after
the two frozen tie breaks. Optimality refers only to that grid and
predicate. The 1,935 forced operations include 25 neutral and two
face-increasing ones. No complete path of unmerged nonincreasing
operations exists in this screen.

## Dependencies and attainable budgets

For a fixed trace of these substitutions, order consecutive changes of
each face, edge and vertex presence bit. Two incomparable changes of
the same bit could be enabled together, violating at least one required
pre-state in one order. Conversely, those chains keep removed faces
present and introduced faces and interior simplices absent. The disk
and matching sector hypotheses preserve the remaining links inductively.
See the [assumptions and prior art](ENDPOINT_FAN_PROTOCOL_20261221.md).
This argument concerns combinatorial manifold validity. It excludes
self-intersection tests, attribute changes and reversed triangle reuse.

| Original operation order | Arcs before / after reduction | Ordered pairs | Largest closure including self |
|---|---:|---:|---:|
| Triangle producer to consumer | 3,250 / 2,518 | 10,210 | 78 |
| All simplex lifetimes | 3,464 / 2,518 | 10,210 | 78 |
| Every touched vertex | 5,039 / 4,123 | 26,479 | 134 |

The first two orders are identical on this asset. The
[standalone audit](audit_endpoint_stream.py) gives two small exceptions
to the general sufficiency of triangle dependencies. Opposite-side
diagonal flips with disjoint face IDs can reuse an edge, producing four
incidences if reordered. Moving a stellar center between disjoint faces
of an octahedron can create a disconnected vertex link without repeating
an edge. In each case the audit checks all four subset states. Only the
out-of-order singleton fails. These are abstract combinatorial witnesses.

[Batching](ENDPOINT_MONOTONE_PROTOCOL_20261221.md) each non-reducer with
a distinct same-stage reducer yields 1,908 strictly decreasing operations.
Some batches can be disconnected. The reduced graph has 2,497 arcs,
10,089 ordered pairs, depth six and maximum closure 78. The quotient
retains stage independence. Both traces passed replay of all snapshots,
32 seeded mixed ideals and the largest principal closure. The second
trace was decoded from the actual stream before replay.

| Stage faces | Operations | Largest input | Attainable counts including both ends |
|---|---:|---:|---:|
| 15,744 to 14,760 | 274 | 69 | 493 |
| 14,760 to 13,776 | 286 | 40 | 493 |
| 13,776 to 11,808 | 391 | 61 | 985 |
| 11,808 to 10,332 | 372 | 42 | 739 |
| 10,332 to 8,364 | 386 | 123 | 985 |
| 8,364 to 7,872 | 199 | 23 | 247 |

The independent decoder starts each interval with bit zero set and
updates S to S OR (S shifted left by the face saving) once per operation.
The union covers every even budget. Since 3F equals twice the number of
internal edges plus 168, odd counts are impossible. This proof is about
reachability at each budget separately. It gives no nested sequence with
two-face steps or bound on visual popping.

## Storage

| Payload | Index and update bytes | With shared positions |
|---|---:|---:|
| Two raw uint16 snapshots | 141,696 | 237,192 |
| Two meshoptimizer TRIANGLES streams | 94,020 | 189,516 |
| Seven raw uint16 snapshots | 495,936 | 591,432 |
| Seven meshoptimizer TRIANGLES streams | 354,309 | 449,805 |
| Preliminary forward trace | 254,722 | 350,218 |
| Reverse trace with dependencies | 104,622 | 200,118 |

The [fixture layout](pack_endpoint_refinement.py) uses a coarse base,
implicit face handles, local palettes and reduced predecessor IDs in
coarsening order. Decode the entire trace before using those dependencies.
The 95,496-byte table assumes 7,958 shared float32 positions. It is
charged to every arm and external to the stream. Scoring uses original
OBJ coordinates as in the prior control. Round trips preserve oriented
face sets over the IDs, modulo cyclic rotation and face order. Static
baselines use the original index order. Access capabilities differ.
This excludes containers, random access, attributes and runtime scratch
storage. The reverse trace costs 10,602 more bytes than compressed endpoints.
There is no codec or speed claim.

## Transfer and oracle

Use one exposed repository Monkey fixture, the archived source and camera
bounds, faceted grayscale headlight, 48 by 48, four samples, and consistent
cyclic canonicalization. Each row is eligible on both sides. The first
selector fits independent changes on XY, YZ and ZX only. The remaining
selectors deliberately use the eight diagonal scoring views. SSE is the
sum of squared differences of four-sample sums.

| Faces | Fit SSE selected / stock | Diagonal stock | XYZ-selected | Strict wins / 8 | Diagonal additive | Diagonal minimum | Minimum vs stock |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 15,252 | 206 / 7,150 | 18,915 | 14,635 | 6 | 1,709 | 1,608 | −91.50% |
| 14,268 | 12,216 / 21,510 | 62,666 | 48,349 | 5 | 35,444 | 35,312 | −43.65% |
| 12,792 | 22,452 / 43,456 | 133,621 | 170,631 | 3 | 84,097 | 82,640 | −38.15% |
| 11,316 | 58,350 / 87,031 | 293,771 | 276,494 | 3 | 203,366 | 201,297 | −31.48% |
| 9,348 | 133,693 / 226,392 | 633,610 | 667,368 | 3 | 409,951 | 403,779 | −36.27% |

Diagonal metrics below give XYZ-selected / stock. Distance is the sampled
symmetric mean, N is mean absolute normal dot, using 20,000 samples per
direction and seed 20261221. Small differences have no uncertainty claim.

| Faces | PSNR dB | SSIM | Gray LDR-FLIP | Sample XOR | Sampled distance | N |
|---:|---:|---:|---:|---:|---:|---:|
| 15,252 | 61.174 / 60.060 | .999979 / .999974 | .000618 / .000750 | 0 / 0 | .011542 / .011573 | .990083 / .990352 |
| 14,268 | 55.984 / 54.857 | .999932 / .999924 | .001558 / .001770 | 0 / 0 | .011572 / .011561 | .990690 / .990360 |
| 12,792 | 50.507 / 51.569 | .999770 / .999825 | .002814 / .002766 | 2 / 2 | .011618 / .011571 | .990604 / .990766 |
| 11,316 | 48.411 / 48.148 | .999597 / .999572 | .004343 / .004146 | 4 / 4 | .011620 / .011626 | .990079 / .990680 |
| 9,348 | 44.584 / 44.810 | .999070 / .999078 | .007116 / .006852 | 18 / 22 | .011587 / .011646 | .990062 / .990042 |

Only the first budget reaches six wins and the 5% threshold together.
Its normal score regresses. With direct scoring-view access, all five
minimum-SSE witnesses clear the image thresholds. The distance regresses
at 14,268 and 12,792, normals at 12,792, 11,316 and 9,348. Other solutions
might satisfy those constraints. A scalar optimum cannot exclude them.
The [original gate](ENDPOINT_MONOTONE_PROTOCOL_20261221.md) requires four
complete passes without access to scoring views.

To check whether nearest-sample noise controls that conclusion, the
[continuous-surface diagnostic](ENDPOINT_SURFACE_PROTOCOL_20261221.md)
uses three fixed barycentric samples in each changed triangle and exact
point-to-triangle candidates in the opposite mesh. It skips shared
triangles. XYZ-selected mean distances for faces 15,252 through 9,348
are 2.664e-6, 1.029e-5, 2.505e-5, 5.158e-5 and 1.188e-4. Stock gives
3.659e-6, 1.129e-5, 2.632e-5, 4.887e-5 and 1.161e-4. This agrees on
the distance direction at four budgets and reverses it at 11,316.
XYZ-selected normals measure .999982, .999929, .999855, .999757 and
.999400. Stock gives .999981, .999933, .999871, .999753 and .999388.
The normal direction reverses at 14,268, 12,792 and 11,316. These
three-point estimates still are not surface integrals or error bounds.
No uncertainty interval was computed.

## Verification of minima

The [oracle](ENDPOINT_ORACLE_PROTOCOL_20261221.md) clamps sample keys to
a guaranteed lower bound on their maximum and expands the exact pixel
loss on the remaining binary variables. The largest pixel scopes were
3, 4, 4, 4, 4. After summing integer coefficients, only 0, 0, 1, 0, 2
cubic terms remained and none of higher degree. Recursive conditioning
exceeded 500,000 calls at 12,792 and 9,348. Preserve those two unresolved
entries in the original receipt.

[Bucket elimination](ENDPOINT_BUCKET_PROTOCOL_20261221.md) solved all
five at widths 2, 2, 4, 4, 6 with 1,672, 1,413, 47,481, 25,984 and
146,153 message entries. Exact costs, witnesses and polynomials agreed
where both algorithms finished. Both solvers passed exhaustive synthetic
checks through 12 variables. Endpoint, prior XYZ, additive and optimal
costs agreed with direct pixel replay. Minimum SSE improves on the
diagonal additive control by 5.91%, 0.37%, 1.73%, 1.02% and 1.51%.
Close the joint-interaction control at one of five. The intervals have
image headroom, but expensive joint selection adds little on most rows.
The proof is restricted to within-stage choices under this raster rule.

## Reproduction and limits

Run in a separate clean output area with archived prerequisites from the
[previous result](REFINEMENT_SUPPORT_RESULT_20261221.md). Preserve the
exact OBJ, frontier, meshoptimizer, support and diagonal input receipts.
Use the [pinned v1.3 checkout](REFINEMENT_MESHOPT_PROTOCOL_20261221.md)
in `out/research-baselines/meshoptimizer-v1.3`. Inputs and helper hashes
are recorded in the receipts. Outputs are create-only. The scoring and
oracle receipts include timings in downstream identities. For the exact
archived run retain each upstream receipt when replaying a downstream
stage. A fully fresh timing run requires re-pinning the quality receipt
in the oracle protocol after comparing the raw measurements. The last
command is read-only and needs only Python, the archived OBJ, both grid
and monotone JSON receipts, and the monotone binary.

```powershell
python -I tools/mmtrain/probe_endpoint_refinement.py
python -I tools/mmtrain/probe_endpoint_fans.py
python -I tools/mmtrain/pack_endpoint_refinement.py
python -I tools/mmtrain/score_endpoint_refinement.py
python -I tools/mmtrain/solve_endpoint_oracle.py
python -I tools/mmtrain/complete_endpoint_oracle.py
python -I tools/mmtrain/audit_endpoint_stream.py
python -I tools/mmtrain/audit_endpoint_surface.py
```

| Local receipt | Seconds | Peak Python working set, bytes |
|---|---:|---:|
| [Grid](../../out/endpoint-refinement-20261221.json) | 11.14 | 133,394,432 |
| [Normalized trace](../../out/endpoint-fan-20261221.json) | 5.13 | 126,914,560 |
| [Packed trace](../../out/endpoint-monotone-20261221.json) | 3.62 | 213,688,320 |
| [Transfer](../../out/endpoint-quality-20261221.json) | 10.42 | 277,811,200 |
| [Recursive](../../out/endpoint-oracle-20261221.json) | 23.02 | 199,098,368 |
| [Elimination](../../out/endpoint-bucket-20261221.json) | 15.35 | 287,559,680 |
| [Surface diagnostic](../../out/endpoint-surface-20261221.json) | 18.07 | 533,147,648 |

Windows 11 build 26300, Intel family 6 model 186 stepping 2, Python
3.12.3, NumPy 2.5.4, psutil 7.2.2, Node v22.16.0, scikit-image 0.25.2.
SciPy 1.15.3 warns that it expects NumPy below 2.5. Treat sampled and
perceptual numbers as provisional. Integer optimization and topology
checks do not use SciPy. An initial scoring attempt stopped on zero
SSE. The rerun stores null for infinite PSNR, preserving zero loss.
Timings exclude receipt serialization and child-process memory. These
are whole research passes including replay, with no isolated hardware
decoder benchmark.

**Open.** The next decision is whether a view-independent estimate of
shading error can transfer under explicit surface and normal constraints.
The novelty distinction from patch exchange, Multi-Triangulation and
progressive meshes is unresolved. Stock cluster LOD, CornerSimplifier,
independently licensed confirmation assets, full rendering and device
costs remain unverified. No renderer, production format or submission
gate changes.
