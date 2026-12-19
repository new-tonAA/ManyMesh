# IMC 2026 perception-aware simplification prior-art note (2026-12-19)

## Finding

A public Huawei IMC 2026 mesh-simplification challenge specification and two
public solution repositories describe solvers that combine QEM collapses,
manifold checks, planar-region
simplification, six-view screen-space analysis, normal/depth checks,
silhouette/projected-coverage reasoning, endpoint welds, and local refinement.
Its challenge objective minimizes vertex count under a closed-manifold
constraint, a Hausdorff bound, and a six-view normal/depth foreground-SSIM
threshold. This is a close engineering comparator for ManyMesh's image-guided
simplification direction. Recombining those ingredients, adding another
image-quality loss, or wrapping that pipeline in a cluster hierarchy is not a
defensible novelty claim by itself.

## Scope and evidence limits

These are public challenge submissions and project reports, not evidence of a
peer-reviewed SIGGRAPH method. Their READMEs describe the submitted components
and local evaluators, but the implementation sources were not audited in this
pass: one file is a 98 KB single-line source, the browser did not expose its
contents, and direct raw-file fetches from WSL ended with a connection reset.
The full reports and code should be reviewed before making a component-level
prior-art claim.
The six fixed axial views and challenge-specific thresholds also do not
establish arbitrary-view or asset-held-out generalization.

## Remaining distinction to test

ManyMesh's possible task distinction is to construct one legal shared cluster
DAG whose cuts preserve boundaries and meet frozen image-quality constraints
across views, rather than emitting one challenge-specific simplified mesh.
That task distinction is not an algorithmic contribution by itself. A viable
candidate still needs a new mesh transition, representation, or correctness / cost
guarantee, plus a matched quality-and-cost win over the strongest eligible
controls. No candidate is opened by this note.

## Reproduction status

- README and repository structure inspected through the public repository page.
- The Hoooomie/MeshSim README describes a local half-edge min-heap QEM pipeline:
  stale queue entries are rejected by version, then link/manifold and geometry
  guards run before collapse; touched edges alone are re-queued. Its listed
  default additions are segment-constrained QEM placement, face-quadric
  perceptual weighting, a silhouette penalty, and scale-tiered target ratios.
  Its optional local Hausdorff proxy is disabled by default.
- The MeshSim README identifies itself as Huawei IMC Track B and reports score
  63. This is self-reported competition evidence, not a reproducible ManyMesh
  result or peer-reviewed evaluation.
- Challenge formulation recorded: minimize vertex count; closed watertight
  triangular 2-manifold; symmetric Hausdorff distance at most 0.05 of AABB
  diagonal; final foreground-only SSIM at least 0.9 across six fixed views.
- The public README describes QEM, topology checks, planar simplification,
  six-view screen-space reasoning, normal/depth safeguards, silhouette and
  projected-coverage checks, endpoint welding, and local refinement.
- No source build, mesh output, or independent quality result was produced.

This check strengthens the duplicate preflight for another broad local-QEM
architecture. It does not establish that the competition implementations are
algorithmically novel or that their reported score transfers to ManyMesh's
free-view rendered-quality protocol. The implementation-level audit remains
incomplete, and no new algorithm has cleared the repository's novelty or
quality gate.

## Sources

- [Public IMC 2026 challenge submission repository and README](https://github.com/gasparyanartur/imc-2026-perception-loss).
- [Second public challenge solution and README](https://github.com/Hoooomie/MeshSim).
- [Challenge specification with metric and constraints](https://github.com/Hoooomie/MeshSim/blob/main/ProblemDescription.md).
- [Challenge report PDF linked by the repository](https://github.com/gasparyanartur/imc-2026-perception-loss/blob/main/perception-aware-mesh-simplification-report.pdf).
- [Final C++ submission file](https://github.com/gasparyanartur/imc-2026-perception-loss/blob/main/FINAL_SUBMISSION.cpp).

## Follow-up: public cluster-normal-memory artifact

A second, more complete IMC 2026 research artifact materially narrows the
remaining design space. Its manuscript describes an additive cluster-normal
state: each live vertex carries area vectors from original face incidences of
the vertices it represents; contractions merge these vectors, and affected
flat-shaded faces are scored against the normalized support directions. The
paper reports a controlled Bunny-proxy intervention at a common 5,471-vertex
target over 16 deterministic rotations: mean six-view normal/depth SSIM rose
from 0.90625420 to 0.90899736, and all 16 paired deltas were positive. It also
describes renderer-ranked edge flips, fan deletion/retriangulation, coordinate
fitting, and fail-closed replay. See the [manuscript](https://github.com/lequoctran181/IMC_Challenge_2026/blob/main/paper/manuscript.md)
and [artifact README](https://github.com/lequoctran181/IMC_Challenge_2026).

This is a direct prior-art match for the mechanism “retain original normal
evidence across a collapse history, then use it to guide geometry simplification.”
It closes that mechanism as a new ManyMesh contribution. A ManyMesh implementation
of the same additive statistic, a new loss wrapped around it, or putting it on a
cluster-DAG node would be a reproduction/application unless a distinct solver
operation, invariant, or guarantee is derived. The paper's result is a useful
baseline and does not transfer as a ManyMesh quality result: it uses a contest
specific six-view flat-normal/depth SSIM objective, one public proxy for the
controlled toggle, and no shared legal cluster DAG.

## Follow-up: complete manuscript review (2026-12-19)

The indexed full manuscript was reviewed beyond its abstract and README. It
confirms that the artifact's search is broader than the cluster-normal
statistic: the described pipeline combines guarded QEM, projected-area normal
distortion, original-incidence normal memory, renderer-ranked edge flips,
fan deletion/retriangulation, coordinate fitting, multi-rotation checks, and
fail-closed transaction replay. The normal memory is specified as an additive
sum over original vertex-face incidences; it is merged on contraction and used
to score surviving affected faces. The reported 16-rotation Bunny ablation is
at one public proxy and a fixed 5,471-vertex target. These details strengthen
the duplicate preflight for proposals that merely combine persistent source
normal evidence with local renderer-guided topology or placement edits.

This still does not establish a ManyMesh contribution or a general quality
advantage. The challenge's six fixed views, flat-normal/depth SSIM, and strict
source/runtime limits differ from ManyMesh's asset-held-out, material-aware
rendering and shared legal cluster-DAG objective. The article itself describes
its system as specialized to a fixed six-case evaluator. Its results therefore
do not transfer as ManyMesh evidence.

The implementation-source audit remains incomplete: the public source page
could not be retrieved through the available browser interface. The manuscript
is enough to reject the broad mechanism family as a new ManyMesh pitch, but not
to certify code-level equivalence, reproduce the result, or identify an
unoccupied DAG extension. No candidate is opened by this follow-up.

Primary artifact: [full indexed manuscript](https://github.com/lequoctran181/IMC_Challenge_2026/blob/main/paper/manuscript.md)
and [public repository](https://github.com/lequoctran181/IMC_Challenge_2026).

The reported contest acceptance and score are repository-reported external
evidence, not peer review or independent reproduction. The controlled result
is an adjacent method result, not evidence that ManyMesh currently beats its
matched baselines. Any later candidate must be separately measured with the
repository's held-out assets, exact face budgets, topology/boundary checks,
PSNR, SSIM, LDR-FLIP, silhouette and surface metrics, and full build/render
costs.

## Follow-up: additive normal tensors are already in QEM

A natural attempt to improve first-order cluster-normal memory is to retain a
second-order normal tensor per contraction cluster. That alone is not a new
candidate. In classic area-weighted QEM, a face plane contributes
`pi_f pi_f^T`; its upper-left 3-by-3 block is `n_f n_f^T`, and per-vertex
quadrics are sums of those matrices. Garland's thesis derives this accumulated
matrix, and the 1999 quadric analysis gives its surface-integral form. A tensor
that merely adds original `n n^T` terms across merged vertices is therefore a
relabeling or repackaging of an established QEM statistic. See [Garland's
thesis](https://www.csd.cs.cmu.edu/sites/default/files/phd-thesis/CMU-CS-99-105.pdf)
and [Heckbert and Garland's quadric analysis](https://mgarland.org/archive/uiuc/papers/qtheory.pdf).

Normal-map-driven screen-space decimation also already derives quadrics from
input normal maps and alternates collapses, edge flips, and vertex alignment
([Heep et al., CVPR 2025](https://openaccess.thecvf.com/content/CVPR2025/papers/Heep_Feature-Preserving_Mesh_Decimation_for_Normal_Integration_CVPR_2025_paper.pdf)).
This closes the simple covariance-memory variant and broad claims that normal
map quadrics plus local topology/vertex edits are new. A richer multi-modal
normal distribution would need a specific state and edit rule that cannot be
reduced to QEM, normal attributes, or normal-map-driven decimation before it
can be considered for implementation.
