# Global-root fallback chain preflight (2026-12-05)

## Decision

**Closed.** Chaining whole-mesh fallback parents above the cluster DAG did not
produce a new quality/performance point on the frozen armchair screen. The
first parent reproduced the already-known single-global-root result; stricter
later parents were rejected by the existing topology/boundary validation.
This is a negative research preflight, not a SIGGRAPH method or mobile result.

## Frozen protocol

- Asset: the existing Poly Haven `chinese_armchair` development asset, imported
  through the Linux `mmgeo` build.
- Construction: `--mode dag --levels 10 --ratio 0.5 --cluster-verts 128
  --cluster-tris 128 --dag-group 8 --tier balanced --target-ratio-cut 0.5
  --split-charts 1 --attribute-qem 1 --corner-seam 1 --quality-gate 1
  --global-root-levels 3` (research-only working-tree option).
- Raster: 256x256, 4x MSAA, 16 frames, three timing batches, three fixed eyes
  on Intel Iris Xe / D3D12. The harness is an offscreen draw calibration, not a
  complete-frame or phone measurement.
- Control: the existing meshoptimizer cut from the same source and face count.

The requested three-level chain generated one global parent (1,337 triangles;
one root). The next requested reductions were not installed because the strict
topology/boundary gate did not accept them. Thus the candidate is geometrically
the same as the already-validated single-global-root screen, not a deeper
fallback hierarchy.

## Results

| candidate | faces | PSNR (dB) | SSIM | LDR-FLIP | silhouette XOR | GPU p50 (ms) |
|---|---:|---:|---:|---:|---:|---:|
| meshoptimizer control | 1,337 | 39.145732 | 0.9969118 | 0.0078751 | 0.0005391 | 0.124635 |
| requested 3-level chain (one parent installed) | 1,337 | 39.145732 | 0.9969118 | 0.0078751 | 0.0005391 | 0.124766 |

The chain is therefore +0.000130 ms, or about **+0.10%** at the measured GPU
p50, with no image-quality change. This is far below the preregistered 5%
cost gate and has no held-out or mobile evidence.

## Reproduction artifacts

The generated files are ignored build outputs. Their SHA-256 values are:

| artifact | SHA-256 |
|---|---|
| graph JSON | `45f2336c0715752ffbc524b13b42d74a69c0cea49a26c0bd56bf006586723ae4` |
| graph MMB | `fc99d65be6bba941541ccadce8bbd7b7108e143ee434d4bf3d192a2e39d5990f` |
| fair selected PLY | `9252c6ce2b4e4cfdc9720fa012d1bb815eb1297718733cd902d5c4c05f13bd38` |
| multiview receipt | `cccb4d1c6bf7ef1f26f8bc54990686db6c6db8a08c06c619cb6e408a15a546a` |

The active research line remains the quality-floor controller over the
official hierarchy. No public format or production API should be changed for
this closed chain experiment.
