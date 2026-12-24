# RSSC high-resolution torus protocol (2026-12-24)

Status: **frozen before the first high-resolution RSSC quality screen.** The
previous torus capture had only 12 vertices per seam loop, equal to the
coarsest seam level, so it could not test the intended comparison between a
locked high-resolution seam and a coarser spline seam. This protocol fixes that
comparison on a higher-resolution synthetic torus of the same shape.

## Frozen source and construction

- Source: analytic torus of the exposed capture's radii `R=1.0`, `r=0.25`, with
  a regular `48 x 48` grid (`2,304` quads / `4,608` triangles). This is a
  development fixture, not held-out evidence.
- Split major cells into two patches: A covers `u=0..23`, B covers `u=24..47`;
  shared seam loops are at `u=0` and `u=24`, each with `48` source vertices.
- Patch A interior band uses rings `u=1..23`; patch B uses `u=25..47`; each has
  `2,112` source faces. Inner rings (`u=1,23` for A and `u=25,47` for B) are
  locked by local QEM. Each seam loop is represented by a periodic cubic
  interpolating spline through all 48 source seam vertices.
- Test seam levels `n=12,24,48`: level `48` is the source-resolution/locked-seam
  control; levels `12` and `24` evaluate the same spline at coarser nested
  samples. A general cyclic zipper connects the 48-vertex inner ring to an
  `n`-vertex seam loop.
- Target total face count is `3,072` (two-thirds of source). For seam level
  `n`, boundary strips use `4*(48+n)` faces total and each interior band is
  simplified by local `ProgressiveQEM` to `(3072 - 4*(48+n))/2` faces:
  `1,416` (`n=12`), `1,392` (`n=24`), and `1,344` (`n=48`) faces per band.

## Measurements and gate

- 24 fixed Fibonacci directions, 32x32 flat-headlight images from the original
  high-resolution source; silhouette XOR; 20,000-sample bidirectional surface
  distance and normal agreement; exact closed-torus topology and orientation.
- Control arms: the `n=48` source-resolution seam arm, global
  `ProgressiveQEM` at `3,072` faces, and the `4,608`-face source reference.
- Pass only if all three RSSC arms hit exactly `3,072` faces, are closed
  oriented manifolds with Euler `0`, the `n=48` spline matches the source seam
  within `1e-12`, and at least one of `n=12` or `n=24` improves PSNR by at
  least `0.5 dB` or MSE by at least `10%` over `n=48` without XOR or surface
  regression. Otherwise close the high-resolution RSSC quality direction.

Only a pass opens a hierarchy/HLOD-ASAP comparison. No held-out, hardware,
production C++, or SIGGRAPH claim follows from this protocol.
