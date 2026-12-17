# Wild Mesh local GPU recheck protocol

Date: 2026-12-17. Status: frozen before the full multi-asset capture.

## Question

On the eight already eligible development assets, does the pinned community Wild Mesh implementation provide at least a 5% offscreen GPU-pass reduction versus meshoptimizer at the exact same face count, while remaining within the existing image-quality margins relative to the full source? ManyMesh is included as a diagnostic arm. This is a baseline check, not a new algorithm or a production-frame/mobile claim.

## Frozen cohort and inputs

Use only `carved_wooden_elephant`, `ceramic_vase_01`, `ceramic_vase_02`, `ceramic_vase_03`, `cross_pein_hammer`, `crowbar_01`, `sweet_potato`, and `wooden_cutting_board`, as listed eligible by `WILD_MESH_BASELINE_RESULT_20261217.md`. Each simplified arm uses the previously emitted exact-budget geometry: Wild Mesh JSON in `out/wild-mesh-baseline-20261217/outputs/`, and ManyMesh plus meshoptimizer NPZ in `out/current-source-actual-face-20261217/<asset>/`. The full-source reference comes from the frozen normalized `matched/<asset>/controls/reference.obj`. Apply the exact least-squares uniform source-to-reference transform recorded by the existing quality scorer to Wild Mesh positions. Fail closed unless the transform residual and uniform-scale spread meet that scorer's tolerances, all three simplified arms have identical exact face counts, and the source hashes match the cached reports. No geometry is altered beyond this coordinate transform, PLY serialization, triangulating source polygons as fans, and recomputing vertex normals for the common measurement shader.

## Capture and metrics

Use `tools/mmgeo/bench_multiview_quality_floor_gpu.py` on the Intel Iris Xe D3D12 timestamp-query adapter; 256x256; default three fixed eyes; 4x MSAA; 16 frames per timing batch and three batches. Per asset, source is the image reference and first timing arm, followed by meshoptimizer, Wild Mesh, and current ManyMesh. Record PSNR, SSIM, grayscale LDR-FLIP, silhouette XOR, p50/p95 GPU-pass time, submit-and-wait, adapter/driver, mesh hashes, and script hash. For quality, compare Wild Mesh minus meshoptimizer per asset. For GPU cost, compare each asset's Wild Mesh p50 against meshoptimizer p50, then report geometric mean ratio and all per-asset ratios.

## Frozen decision thresholds

Wild Mesh passes this local baseline screen only if it is at least 5% faster by geometric-mean GPU p50 than meshoptimizer, at least six of eight assets are individually faster, and the asset-paired mean image differences satisfy all margins: PSNR >= -0.10 dB, SSIM >= -0.001, LDR-FLIP <= +0.0001, and silhouette XOR <= +0.0001. All eight assets must retain the previous exact-face, manifold, orientation, and source-boundary eligibility. A failed gate closes this tested Wild Mesh configuration for local GPU advantage; it does not close all of ManyMesh research.

## Limits

The renderer is a controlled offscreen single-mesh pass, not complete application frame time, mobile GPU evidence, energy use, textured/PBR appearance, temporal quality, user preference, or an untouched confirmation set. The pinned TypeScript code is an agent-engineered community port, not the paper authors' reference implementation. A pass would qualify it as a stronger external comparator only; it would not establish novelty or make it a ManyMesh contribution.

## Invalid initial pilot

The first single-asset pilot produced an invalid quality capture because the Wild Mesh PLY exporter omitted the affine normalization from source coordinates to the common reference. Its geometry occupied only 99 pixels versus approximately 15,800 for normalized controls. That capture and its apparent 11 dB PSNR are excluded from analysis. The exporter was corrected to apply the scorer's transform before the full-source-referenced capture; the corrected single-asset pilot is recorded separately and is also excluded from the frozen eight-asset aggregate.
