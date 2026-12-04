# HLOD boundary prior-art recheck

Date: 2026-12-04

## Decision

The remaining quality gap cannot be framed as a new contribution by merely
relaxing locked cluster boundaries or by replacing the current hierarchy with
another cluster grouping. Ladeuil et al.'s 2026 HLOD ASAP work directly
constructs crack-free clustered progressive meshes with an internal progressive
mesh and neighbor-indexed progressive boundary portions. It explicitly targets
the under-simplification caused by locked boundaries and reports reduced
boundary-driven popping. A ManyMesh DAG or a different grouping policy is not a
distinction by itself.

The official NVIDIA RTXMG ClusterLOD documentation independently confirms the
same systems baseline: groups can cross previous cluster borders, group-level
quadric error drives screen-space selection, and normal/texcoord weights trade
quality against resident data. These are implementation references, not proof
that RTXMG or HLOD ASAP wins on the ManyMesh renderer.

## Sources checked

- Ladeuil, Trabucato, Vaisse, and Faraj, [Construction of clustered HLOD with
  As-Simplified-As-Possible boundaries](https://doi.org/10.1111/cgf.70380),
  Computer Graphics Forum 2026. The publisher preview is also available via
  [ResearchGate](https://www.researchgate.net/publication/403799777_Construction_of_clustered_HLOD_with_As-Simplified-As-Possible_boundaries).
- NVIDIA RTXMG, [ClusterLOD documentation](https://github.com/NVIDIA-RTX/RTXMG/blob/main/docs/ClusterLOD.md),
  especially the hierarchy, group, and simplification sections.

## Consequence for ManyMesh

Do not implement a renamed locked-boundary relaxation, progressive-boundary
mesh, or grouping-only variant as a SIGGRAPH method. A future candidate would
need a separately defensible mechanism and a matched comparison against HLOD
ASAP, DAG2, meshoptimizer ClusterLOD, and the existing ManyMesh controls. It
must preserve crack-free legal cuts and demonstrate a repeatable quality—cost
improvement on untouched assets. No such result exists in this checkout.
