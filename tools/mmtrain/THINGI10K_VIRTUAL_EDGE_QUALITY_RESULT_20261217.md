# Thingi10K virtual-edge quality result (2026-12-17)

## Decision

The frozen three-asset screen **failed its advancement gate**. Wild Mesh had
lower mean LDR-FLIP than same-face meshoptimizer on two assets, but Thing
492896 exceeded all three predeclared regression margins. The unweighted
three-asset means also favor meshoptimizer on PSNR, SSIM, FLIP, and silhouette
XOR. Do not expand this community-port comparison on the strength of this
screen, and do not treat it as evidence for a ManyMesh algorithm.

This completes the previously blocked virtual-edge feasibility question:
3 of 12 selected meshes both generated virtual edges and passed exact-face,
manifold/orientation, and source-boundary checks. It does not reproduce the
authors' SIGGRAPH Asia 2025 implementation or establish novelty.

## Protocol and audit

The screen follows the frozen [quality protocol](THINGI10K_VIRTUAL_EDGE_QUALITY_PROTOCOL_20261217.md).
It compares the pinned MIT community port of Liu, Zhang, and Yuksel's
[*Simplifying Triangle Meshes in the Wild*](https://doi.org/10.1145/3763277)
against vendored stock meshoptimizer with `LockBorder`, at the same realized
face count. The full welded source mesh is the image reference. All three
meshes for each asset passed the same topology and boundary audit.

The 12 selections were license- and component-stratified before processing.
The runner initially counted zero-virtual-edge outputs as eligible; this
violated the protocol's stated gate. The runner was corrected to require
`generatedVirtualEdges > 0` and rerun over the same sources. The audited result
is 3/12 eligible. The corrected [eligibility receipt](thingi10k_virtual_edge_eligibility_20261217.json),
[selection and license manifest](thingi10k_virtual_edge_selection_20261217.json),
[prepared mesh/hash manifest](thingi10k_virtual_edge_quality_inputs_20261217.json),
and independent [audit receipt](thingi10k_virtual_edge_quality_audit_20261217.json)
preserve the inputs and decision. No image metrics were examined until the
separate quality protocol and thresholds had been written.

The three eligible items are Thingiverse Thing IDs 272234, 28976, and 35668,
with CC BY-SA, CC BY-SA, and CC BY licenses recorded in the selection
manifest. The original Thingiverse download URLs and pinned Thingi10K mirror
revision are in that manifest. The other 9/12 were excluded by the frozen
virtual-edge, exact-budget, or topology/boundary requirements; they are not
quality losses.

## Results

Rendering used the workstation's Intel Iris Xe over D3D12, 12 deterministic
Fibonacci-sphere views, 256x256 output, flat grayscale vertex normals, and 4x
MSAA. Each view used 16 timed frames in each of three batches. Positive quality
deltas below mean Wild Mesh minus meshoptimizer; positive FLIP/XOR is worse.
GPU-time ratios above 1 are slower for Wild Mesh.

| Thing ID | Components | Faces | Generated virtual edges | PSNR dB | SSIM | LDR-FLIP | Silhouette XOR | p50 GPU ratio |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 272234 | 5 | 564 | 148 | -3.219 | -0.012386 | +0.005577 | +0.001609 | 1.0015 |
| 28976 | 8 | 2,672 | 3,773 | +0.642 | +0.000773 | -0.000435 | -0.000005 | 1.0162 |
| 35668 | 8 | 9,040 | 1,936 | +1.660 | +0.001235 | -0.001401 | -0.000037 | 1.0014 |
| **Unweighted mean** |  |  |  | **-0.306** | **-0.003459** | **+0.001247** | **+0.000522** | **1.0063 geometric mean** |

Wild Mesh improved mean FLIP on 2/3 assets, as required by the first part of
the gate, but Thing 272234 regressed by 3.219 dB PSNR, 0.012386 SSIM, and
0.001609 silhouette-XOR fraction. Each exceeds its predeclared margin. The
gate therefore fails. Its 0.63% geometric-mean p50 GPU-time overhead is a
single-draw offscreen measurement; it is not full-frame or mobile performance.
The Wild Mesh port's recorded CPU time, including Node startup, was 2.44--4.29
seconds on these three assets. The frozen meshoptimizer input builder did not
record end-to-end CPU simplification time, so this run makes no CPU-speed
comparison.

We report per-asset outcomes without a confidence interval: three assets are
too few for population inference, and the views within each asset are
correlated. Raw per-view image metrics and timing samples are preserved in
the three [hardware receipts](thingi10k_virtual_edge_gpu_492896_20261217.json),
[ID 88566](thingi10k_virtual_edge_gpu_88566_20261217.json), and
[ID 102249](thingi10k_virtual_edge_gpu_102249_20261217.json); the compact
[aggregate receipt](thingi10k_virtual_edge_gpu_summary_20261217.json) is
machine-readable.

## Limits and next action

The port is a community implementation, not the paper authors' reference code.
The screen uses geometry-only STL assets with recomputed normals; it does not
test textures, PBR, temporal accumulation, a super-resolution pass, a full
ManyMesh hierarchy, or mobile hardware. The 12-asset selection is a
development cohort, and only three assets entered the quality comparison.

This result does not provide the requested new algorithm. It closes this
particular external-baseline follow-up and returns the research effort to the
open requirement: specify and test a genuinely different mesh-search
operation or guarantee that improves the held-out image-quality/cost frontier.

## Reproduction

The WSL runner can download missing meshes if its network is available; for
the recorded run, the Windows host populated the cache and WSL performed only
local simplification. From `E:\ManyMesh`:

```powershell
wsl -d ManyMesh-Ubuntu-D -u root --exec /bin/bash -lc 'python3 /mnt/e/ManyMesh/tools/mmtrain/run_thingi_virtual_edge_screen.py /mnt/e/ManyMesh/tools/mmtrain/thingi10k_virtual_edge_selection_20261217.json /mnt/e/ManyMesh/out/thingi10k-metadata/virtual-edge-screen-20261217/assets /mnt/e/ManyMesh/out/thingi10k-metadata/virtual-edge-screen-20261217/result.json --repo /mnt/e/ManyMesh/out/external-textured-mesh-simplification --port /mnt/e/ManyMesh/out/external-textured-mesh-simplification/src/simplification/simplify.ts --revision 3b9195cb75cf32014bf7a0ff0b1e42f94ecc5fe9'

wsl -d ManyMesh-Ubuntu-D -u root --exec /bin/bash -lc 'python3 /mnt/e/ManyMesh/tools/mmtrain/prepare_thingi_virtual_edge_quality.py --selection /mnt/e/ManyMesh/tools/mmtrain/thingi10k_virtual_edge_selection_20261217.json --eligibility /mnt/e/ManyMesh/out/thingi10k-metadata/virtual-edge-screen-20261217/result.json --assets /mnt/e/ManyMesh/out/thingi10k-metadata/virtual-edge-screen-20261217/assets --repo-root /mnt/e/ManyMesh --output /mnt/e/ManyMesh/out/thingi10k-metadata/virtual-edge-screen-20261217/quality-inputs'

python tools/mmtrain/run_thingi_virtual_edge_quality.py --manifest out/thingi10k-metadata/virtual-edge-screen-20261217/quality-inputs/manifest.json --output-dir out/thingi10k-metadata/virtual-edge-screen-20261217/gpu --repo-root E:\ManyMesh

python tools/mmtrain/audit_thingi_virtual_edge_quality.py --selection tools/mmtrain/thingi10k_virtual_edge_selection_20261217.json --eligibility out/thingi10k-metadata/virtual-edge-screen-20261217/result.json --manifest out/thingi10k-metadata/virtual-edge-screen-20261217/quality-inputs/manifest.json --gpu-dir out/thingi10k-metadata/virtual-edge-screen-20261217/gpu --benchmark tools/mmgeo/bench_multiview_quality_floor_gpu.py --repo-root E:\ManyMesh --output out/thingi10k-metadata/virtual-edge-screen-20261217/audit.json
```
