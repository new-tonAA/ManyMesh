# Independent refinement between exact mesh endpoints, 2026-12-21

Measure the smallest possible largest independent update between the original
Monkey and the 7,872-face whole-mesh witness at fixed geometry, comparing
direct replacement to a chain through stock snapshots, and reject a schedule
if any change needs more than 128 triangles on either side or fails the
specified topology checks. This is a representation experiment.

## Duplicate and source preflight

[Common patch exchange](COMMON_PATCH_20261217.md) cuts two meshes along
shared edges and pairs regions by boundary for budget-neutral donor swaps.
Its first catalog failed capacity and the rendered control closed. [BC-7](BASE_CUT_BC7_PROTOCOL_20261203.md)
checks edge ownership and fan ports for predetermined domains. The
[swap link study](SWAP_LINK_FACTORIZATION_20261219.md) reasons about
simultaneous choices at singular edges. The [forest diagnosis](REFINEMENT_SUPPORT_RESULT_20261221.md)
shows the cost of restricting geometry to the stored payloads.

[MeshGit, section on conflicts](https://cse.taylor.edu/~jdenning/projects/meshgit/meshgit-s13.pdf)
already forms connected edit regions from changed adjacencies.
[Puppo's Multi-Triangulation](https://doi.org/10.1016/S0925-7721(98)00029-7)
uses compatible triangulation fragments with dependencies.
[Hoppe's view-dependent refinement](https://hhoppe.com/vdrpm.pdf)
uses selective vertex splits with explicit preconditions. The specific
question here is whether an endpoint-only necessary equivalence on **both**
face lists gives a tight granularity bound for arbitrary independent
substitution without a collapse log. Neither connected components nor
staged refinement alone motivates a novelty claim. Priority remains open.

## State and proof

Inputs are two oriented simplicial 2-manifolds with identical directed
external boundary, fixed positions per vertex ID and no repeated faces or
directed edges. Each endpoint face belongs to one binary choice, including
unchanged faces as constant choices. All combinations must preserve these
edge and boundary conditions. No extra triangles, welding, stitching or
dependencies inside a stage.

1. For an edge present in only one mesh, the two incident faces must be in
   the same choice. Otherwise switching just one creates a new boundary.
2. For a common directed edge, the incident faces carrying it in each
   snapshot must be in the same choice. Otherwise taking both creates
   duplicate directed incidence. This holds also for external edges.
3. Take the transitive closure on the disjoint union of face occurrences.
   Every valid partition coarsens it. Conversely this partition preserves
   the two directed incidences of every common internal edge, the single
   boundary incidence, and either zero or two opposite incidences for
   unique edges. For the edge contract the maximum side size of a component
   is therefore a tight optimum. Shared oriented triangles are isolated
   unchanged pairs. Exclude opposite-winding duplicate triangles across
   inputs from sufficiency unless separately ruled out.
4. A shared vertex having no common incident edge has its entire fan
   connected on each side by rule 1. Join those fans as well. Independent
   selection of both would disconnect the link at that vertex. At vertices
   incident to several choices, require identical directed link path ends
   per choice, with no closed subcycle. This is a sufficient port check,
   not claimed necessary. Also require each nonconstant pair to consist
   of two disks with the same simple directed boundary. Replacing any
   subset of these disks then preserves the surface by a boundary-fixing
   homeomorphism on each disk. No statement about embedding, self-intersection,
   shader attributes or a shared-parent runtime follows. If the disk check
   fails, retain the necessary bound and record the failure separately.

## Frozen screen

Use the same repository development Monkey as the [matched control](REFINEMENT_MESHOPT_PROTOCOL_20261221.md)
with its first-use OBJ order, pinned v1.3 WASM and Node helper. OBJ SHA-256
557e40c4c16e0f716e3df70f80f9b83ba50668d0344b10a0bc8d6a2246ade84a.
The whole-mesh receipt SHA-256 is
76ba6bfec441aeccec593344626fce55b95ceb35901644f30612b90f7e8786af.
Use exact source indices. No camera, target image or transfer split enters
the construction. Reproduce the external witness index for index. Generate
16 independent simplifications from the source with targets
15,744 - 492 i (i = 1..16), LockBorder and the same error setting.
Retain exact-count snapshots with valid oriented manifold links, nonzero
areas and exact original directed boundary. Report exclusions.

Measure all forward snapshot pairs. Use original-to-witness direct as
the main comparison. As a boundary-preserving calibration use the
[71-region replacement](REFINEMENT_FRONTIER_PROTOCOL_20261221.md) with
SHA-256 ea04d343d6889e50c5881099fa35be1affd6b889f1dc53da1d623ce45ebae07d.
Record mandatory maxima, changed counts, disk and budget failures,
timings, working set and hashes. For the grid, minimize stage count with
ties broken by sum of changed faces on both sides then lexicographic path.
Also record the minimax necessary size ignoring disk conditions. No
monotonicity assumption. If a path survives, reconstruct it, measure the
storage and dependency cost and audit actual mixed states before considering
any scoring. No quality or hardware claim from representability alone.
