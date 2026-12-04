# Memory-bounded DAG construction: prior-art screen

Date: 2026-11-18

## Decision

Memory-bounded construction and capped view-dependent streaming are not a
defensible novelty claim for ManyMesh by themselves. Adjustable-memory
continuous LOD hierarchies and file-backed, view-dependent progressive meshes
already cover this systems space. A strict-gate partial-cut implementation
could still be a useful engineering comparison, but no such implementation or
runtime-streaming measurement has been completed in this repository.

## Prior work checked

- Birkholz (2006) describes adjustable-memory external continuous-LOD
  hierarchies and time- or memory-limited view-dependent reconstruction.
- Derzapf, Menzel, and Guthe, *Parallel Out-of-Core Construction of Massive
  Continuous Levels of Detail*, VMV 2010, describes file-backed operation
  nodes, bounded node loading per frame, and GPU-memory management. See the
  [publisher record](https://doi.org/10.2312/PE/VMV/VMV10/025-032).

## Evidence boundary

This page records a bounded prior-art decision, not a benchmark. No claim is
made about peak memory, bytes fetched, decode time, frame time, or mobile
power. A future engineering screen would need a faithful external-memory
builder, a versioned meshoptimizer or Draco streaming baseline, identical
camera paths, complete byte/time accounting, and a hardware device. It must
also keep the quality floor and legal cluster boundaries explicit.

The active ManyMesh research line remains the quality-constrained,
cost-aware cut. This memory screen is not a second branch and does not reopen
the closed hierarchy or selector experiments.
