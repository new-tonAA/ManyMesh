# Local workstation verification: 2026-11-28

This records repository/build verification on the authorized D-drive WSL2
Ubuntu distribution. It is engineering validation, not evidence of hardware
GPU performance or algorithm quality.

## Environment access

An ordinary WSL invocation returned `Wsl/Service/E_ACCESSDENIED`. The WSL
service was running, and the configured distro and virtual disk existed. The
repository-authorized WSL invocation succeeded when run with the required
elevated command context; source files in `/mnt/e/ManyMesh` and
`/root/ManyMesh` had matching SHA-256 values. No Windows executable was run,
and no SAC/Defender setting was changed.

## Build and tests

- `python3 tools/reorganize-headers/run.py samples/mm_bench.cpp` completed and
  correctly skipped include rewriting because the file's include block has
  preprocessor conditionals; it reported no changes needed.
- `cmake --build /root/ManyMesh-build --target mm_bench test_manymesh test_utils --parallel 2`
  completed successfully.
- `/root/ManyMesh-build/libs/manymesh/test_manymesh --gtest_color=no` exited 0:
  95 tests ran, 94 passed, and the HTTP transport integration test was skipped
  because `MANYMESH_HTTP_RANGE_TEST_URL` was unset.
- `/root/ManyMesh-build/libs/utils/test_utils --gtest_color=no` exited 0:
  336 tests passed.
- `./build.sh -ip desktop debug` completed successfully, compiling and
  installing the desktop debug build.
- The debug build's `out/cmake-debug/libs/utils/test_utils` also exited 0 with
  336/336 passing.
- The rebuilt `mm_bench --help` exposes `--fsr-upscale` and describes the
  fixed half-resolution, MSAA, EASU+RCAS path.

The 640x360 FSR1 image-quality capture remains the one recorded in
[`filament_fsr1_quality_640x360_20261128.json`](filament_fsr1_quality_640x360_20261128.json).
It was produced by Vulkan llvmpipe software rendering, not a hardware GPU. Its
receipt records benchmark hash
`f626613141371b6059b27abe2730d4013bee0d2114d50a28151d2a464acfc9fb`; that exact
binary is no longer present. The source-recorded replay below used benchmark
hash `618fc2d11180b3faef5673c2e941f2a26a94d23bbb20a94e7215f8eb51812c44`. A
subsequent rebuild for the postprocess-only input-capture switch has current
benchmark hash
`955adc3f4aebe0c2c9765725dc06d44f9ee50bf0304d5554270103809a41ce31`; its
`samples/mm_bench.cpp` source hashes to
`6089a1857b26e58fa331c73fc90166675e6da3fcb70a4964d60b8e572f980362` in both
Windows and WSL. The relevant FSR shader, material, and `PostProcessManager.cpp`
sources also match byte-for-byte between the workspace and WSL build tree. The
original capture receipt does not store its source hash, so that capture's
binary-to-source identity remains unverified. Its saved
images and metrics remain inspectable. A separate source-recorded replay was
completed later on the same day. The new 640x360 receipt
[`filament_fsr1_quality_640x360_replay_20261128.json`](filament_fsr1_quality_640x360_replay_20261128.json)
records benchmark SHA-256
`618fc2d11180b3faef5673c2e941f2a26a94d23bbb20a94e7215f8eb51812c44`, source
revision `825fd6c1dfdf90ae937d0dfafe3e9f308d762d3d`, and hashes for the benchmark
source plus Filament's FSR implementation and material files. It completed all
21 assets and reproduced the preregistered PSNR interaction against QEM and
meshoptimizer. All camera manifests and full-resolution images were bytewise
identical to the earlier capture; 905 of 1,512 FSR images were identical. The
remaining FSR captures differed bytewise, though aggregate interaction metrics
were stable. See the [replay report](FILAMENT_FSR1_GEOMETRY_RANKING_640X360_REPLAY_20261128.md).

## FSR operator and derivative research checks

- The CPU PyTorch mobile EASU+RCAS transcription passed its frozen 12-view
  primal replay against Vulkan llvmpipe (mean RMSE 0.002195, max RMSE 0.002590,
  mean correlation 0.995009). Inputs were 320x180 standalone
  `--postprocess-only` PNG captures, so they are 8-bit and not the exact
  internal dynamic-resolution texture. See the [forward report](FILAMENT_FSR1_MOBILE_CPU_FORWARD_POSTPROCESSED_20261128.md).
- The following 32-direction derivative screen failed its gate (rho 0.059,
  95% bootstrap lower bound -0.356, sign agreement 46.9%) despite base primal
  parity. The audit verified all 1,536 perturbed images and identical camera
  poses. It is one asset on Vulkan llvmpipe, not a geometry-quality result.
  See the [derivative report](FILAMENT_FSR1_GEOMETRY_DIRECTION_GRADIENT_20261128.md)
  and [image hash audit](filament_fsr1_geometry_direction_gradient_20261128_v2_corrected_IMAGES.json).
- Same-operator finite-difference diagnostics found only moderate agreement
  with CPU autograd (rho 0.389–0.440 across five input step scales). No CUDA was
  required. This closes the current derivative path pending a new, independently
  frozen method; no candidate-quality scoring was performed.
- The WSL build checkout revision differs from workspace HEAD, and full commit
  comparison was blocked by the local Git proxy route; relevant renderer-source
  hashes match. A current-binary base rerender passed camera identity and
  forward parity. Details and the observed proxy mismatch are in the
  [build provenance audit](FILAMENT_FSR1_BUILD_PROVENANCE_20261128.md).

The proxy failure was traced to process-level `HTTP_PROXY` / `HTTPS_PROXY` /
`ALL_PROXY` variables pointing at `127.0.0.1:9`, which override the repository
Git proxy setting at `127.0.0.1:7890`. Clearing those variables for a
read-only command and explicitly using the configured Git proxy made
`git ls-remote` succeed; the returned public `HEAD` matched local `main` at
`825fd6c1dfdf90ae937d0dfafe3e9f308d762d3d`. The GitHub CLI is not authenticated
on this workstation, so Actions-run artifact downloads remain unavailable
through `gh`; this is separate from Git transport connectivity. No proxy or
system setting was changed.

## Scope

Windows-native execution remains intentionally untested under Smart App
Control. Hardware GPU timing, Android/device execution, and phone performance
remain unverified. This check does not show that any geometry method passes its
quality gate.

## Random feasible-direction development screen

The saved-frame screen completed geometry and training selection, then scored
four held-out views using the cached NVIDIA FLIP 1.7 wheel in an isolated venv
at `/root/ManyMesh-build/mm-metrics-venv` on the D-drive WSL virtual disk. It
required no CUDA and did not render. WSL was invoked with the repository-
authorized elevated command after the restricted call returned `E_ACCESSDENIED`.
The active Windows Python lacked FLIP, while WSL's Python 3.14 matched the
cached wheel. ManyMesh MMLG passed at 5,290 and 7,934 faces but failed the
all-budget gate at 2,286 faces due to SSIM non-regression. See the
[screen result](FILAMENT_FSR1_RANDOM_FEASIBLE_SEARCH_20261128_RESULT.md) and
[held-out continuation protocol](FILAMENT_FSR1_RANDOM_FEASIBLE_SEARCH_20261128_HELDOUT_CONTINUATION_PROTOCOL.md).
PSNR, SSIM, and silhouette metrics were finalized in the existing `Clearer`
environment (NumPy 1.23.5, SciPy 1.10.1, scikit-image 0.25.2) after the base
environment reported an unsupported NumPy/SciPy version combination; the
recalculated gate outcome was unchanged.
