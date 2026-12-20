# Does predicted reuse reduce actual vertex invocations?

Frozen before reading counters. [Two D3D12 runs](PROVOKING_BATCH_RESULT_20261220.md)
established little draw gain despite lower distinct index counts.
The adapter exposes pipeline-statistics-query on Vulkan only through
wgpu 0.33.0 on this Iris Xe. Use a separate Vulkan experiment. Do not
infer the previous D3D12 invocation counts or combine backend timings.
The earlier [cost proxy](PROVOKING_BATCH_RESULT_20261220.md) and
in-tree vertex duplication audit did not measure invocations directly.
[Kerbl et al.](https://www.tugraz.at/fileadmin/user_upload/Institute/ICG/Downloads/team_steinberger/Publications/ShadingRate.pdf)
already characterize batch boundaries on GPUs, and
[wgpu](https://docs.rs/wgpu/latest/wgpu/struct.PipelineStatisticsTypes.html)
defines invocation counters. This is a mechanism diagnostic, with no
novelty claim or new GPU trial of the offset algorithm.

1. Reuse all 14 inputs, licenses, exposures and exclusions, the same
   vertex and index streams, original source, shader, flat light,
   depth, 512 square 4x MSAA, three eyes, C=1 and C=8 grids, G, D,
   R, N, E and P arms, warmup and four sweep orders from the [prior
   protocol](NESTED_PROVOKING_GPU_20261220.md). No geometry changes,
   additional shader code or vertex atomics. Preserve per-view data.
   Require all six arms to reproduce E exactly within Vulkan. Score
   against the Vulkan full source with the same metrics and seeds,
   using the same Linux FLIP 1.7 helper. Retain the original sampled
   geometry scores since spatial triangles have not changed.
2. Time the uninstrumented pass. Separately bracket one indexed
   draw per arm with a statistics query in forward and reverse order
   for each camera. Record vertex shader, clipper input, clipper output
   and fragment shader counters. The E input uses a unique index per
   corner. Require exactly 3F vertex invocations and F clipper inputs
   per instance on E, equal clipper inputs for the other arms, positive
   fragment counts and identical per-draw VS counts for G and its
   duplicate D. Check repeat stability and per-instance scaling.
   Any failed calibration leaves the corresponding invocation claim
   unverified until diagnosed. No instrumented times enter draw results.
3. Compare N to G and R, report P and E as performance alternatives.
   Primary question at 64 instances: does at least half of the model's
   21.34% N/G mean reduction survive in mean vertex invocations (≥10.67%
   savings)? If so, but the prior 5% draw gate still fails, prioritize
   other bottlenecks. If not, investigate the mismatch between predicted
   and observed reuse. Test 1 instance separately. Retain noise and
   exactness gates as in the previous protocol. Bootstrap paired
   seven-asset means after averaging the two parent ratios per asset.
4. At each grid compare count predictions for G, R and N from aligned
   and all-offset distinct indices at widths 8,16,32,64,128,256 and
   FIFO and LRU cache sizes 8,16,32,64,128,256 over an isolated instance.
   No fitted scaling. Report absolute relative error against measured
   per-instance VS counts and sign of the N/G effect. Any best model
   chosen here is descriptive. It cannot validate new hardware or
   geometry without independent tests.
