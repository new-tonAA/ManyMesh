# Filtered-boundary dynamic diagnostic

Date: 2026-11-29. Status: **exploratory synthetic signal; no real-mesh or
SIGGRAPH result.** This run resolves the earlier execution gap for the dynamic
strip prototype. It is an exploratory run of the existing fixed procedure, not
a preregistered quality study.

## Result

The benchmark used four procedural strips, six geometry poses/triangle targets
per strip, and three policies (72 recorded frames total). Geometry moved while
the orthographic view stayed fixed. At each frame, each policy independently
reached the same target of 60, 40, or 24 triangles. `actualError` is the
benchmark's CPU-rendered filtered image SSE against that frame's original
strip. The policies in [`boundary_bench.cpp`](src/boundary_bench.cpp#L395) are:

0. Cumulative squared boundary displacement from the original geometry.
1. Local spectral change only, ignoring error already accumulated.
2. Cumulative spectral residual change, including its interaction with the
   current residual.

| Policy | Mean actual SSE | Median update time | 95th percentile update time |
| --- | ---: | ---: | ---: |
| Cumulative displacement (0) | 0.4187164 | 15.618 ms | 27.973 ms |
| Local spectral (1) | 0.4147294 | 13.693 ms | 23.518 ms |
| Cumulative spectral (2) | 0.3862890 | 13.466 ms | 24.737 ms |

Policy 2's mean SSE was 7.74% below policy 0 and 6.86% below policy 1. It won
21 of 24 paired scene/frame cases against policy 0 (one tie) and 13 of 24
against policy 1 (six ties). Each scene's mean policy-2 delta versus policy 0
was negative. These are descriptive counts over four procedural scenes, not
independent asset-level inference; no confidence interval or practical-effect
threshold was frozen before this run.

The cumulative proxy tracked the benchmark renderer closely on these same
cases (policy 2 mean absolute SSE delta 0.00004485; maximum 0.00024475). An
independent residual rebuild differed by at most 1.49e-15, and local apply/undo
by at most 1.39e-17. This verifies the synthetic residual bookkeeping. The
measured policy-2 update median was 13.47 ms and p95 24.74 ms on this CPU run;
the implementation recomputes the toy candidate set and is not an incremental
real-time mesh updater.

## Scope and decision

The experiment uses 1D procedural strip boundaries, one synthetic filter,
fixed orthographic viewing, no authored mesh topology, no materials/textures,
no MSAA or production renderer, and no mesh simplifier. It does not compare
against QEM, CornerSimplifier, meshoptimizer, or exact local redraw on a real
mesh. The result is a signal that cumulative filtered residuals can rank these
toy edits better than the two included scoring rules; it does not reopen the
closed real-mesh interaction result or establish an algorithmic contribution.

The next decision-changing test is a frozen real-mesh feasibility screen with
complete legal candidate regeneration, exact local redraw, QEM/Corner and
meshoptimizer controls at matched final faces, full-image FLIP/PSNR/SSIM, and
total candidate-generation/validation cost. Existing `CornerCandidateCapture`
records only initial-state best placements and is not a sufficient candidate
pool. Do not score confirmation assets or integrate the proxy into production
before that capture contract and a new protocol are ready.

## Reproduction and provenance

The source and CMake files matched between the Windows workspace and the WSL
checkout before the build. WSL checkout: `21cef5a92739edd6d1d751417a2c20efe4ec2a2d`;
compiler: Clang 17; CPU: Intel Core i7-13700H under WSL2. This is CPU evidence.

```sh
cmake --build /root/ManyMesh-build --target mm_boundary_bench --parallel 2
mkdir -p /root/ManyMesh-build/filter-boundary-dynamic-20261129
/root/ManyMesh-build/tools/mmgeo/mm_boundary_bench --dynamic \
  /root/ManyMesh-build/filter-boundary-dynamic-20261129 \
  > /root/ManyMesh-build/filter-boundary-dynamic-20261129/dynamic.json
```

- Benchmark binary SHA-256: `353fcce840d0d3cd23b5d4eb07931cc3dfca187cf1aff1cd30cb6ba1ad1d6db7`
- Benchmark source SHA-256: `57eb436890d009b20261c7e0ed7df339cc56571e697b5fe52365f3f324464e24`
- CMake source SHA-256: `2cf06c074f705d66d3ce7dce0cd5a25e0ea999c5ba5d967a87f8b48f9d5279cc`
- [Raw 72-frame receipt](filtered_boundary_dynamic_diagnostic_20261129.json), SHA-256: `3a3c01964b888a3d3c5e72b00b550e694f4eb07b95ca47987f8e9d7bab79eeeb`
