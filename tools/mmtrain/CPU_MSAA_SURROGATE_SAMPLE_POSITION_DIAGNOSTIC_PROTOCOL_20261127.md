# Iris Xe D3D12 4x-MSAA sample-position coverage probe

Status: post-hoc local renderer diagnostic. Infer the four D3D12 sample
coordinates from raster coverage transitions on the local Iris Xe adapter.
The earlier WGSL `@builtin(position)` probe only returned pixel-center
coordinates and did not measure sample positions.

For one pixel, render a rectangle whose vertical or horizontal boundary moves
across the pixel. Use a 4x-MSAA color target with only one sample enabled by
the pipeline sample mask, then resolve to `rgba8unorm`. At a probe edge outside
the pixel all selected samples should be uncovered; beyond the pixel they
should be covered. Binary-search each transition independently for all four
sample-mask bits and both axes. Save the adapter, hashes, intervals, and raw
resolved red bytes for each search.

This measures coverage transition coordinates, subject to raster edge
quantization and top-left fill rules. It is not a hardware quality result, CPU
parity check, gradient validation, or mobile measurement. Even if the positions
are recovered, a fresh protocol is required before rerunning CPU parity or any
gradient study. The previous gradient directions remain development data and
must not be reused as confirmation.
