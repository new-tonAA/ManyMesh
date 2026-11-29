# Local workstation verification: 2026-11-29

This recheck validates the current authorized WSL2 build tree on the laptop.
It is CPU/build verification, not algorithm-quality evidence, hardware-GPU
performance, or mobile validation.

## Environment and source identity

- Distro: `ManyMesh-Ubuntu-D`, stored on D: as authorized in `AGENTS.md`.
- WSL checkout `HEAD`: `21cef5a92739edd6d1d751417a2c20efe4ec2a2d`; it is not the
  same Git revision as the Windows workspace.
- The modified source/build files relevant to this check matched byte-for-byte
  between `E:\ManyMesh` and `/root/ManyMesh`:
  `filament/backend/CMakeLists.txt`, `filament/backend/src/ostream.cpp`,
  `libs/utils/src/JobSystem.cpp`, and `samples/mm_bench.cpp`.
- No Windows executable was launched, and no Smart App Control or Defender
  setting was changed.

## Build and tests

- Header organizer: `ostream.cpp` needed no changes; it skipped include
  rewriting for `JobSystem.cpp` and `mm_bench.cpp` because their include blocks
  contain preprocessor conditionals, and reported no changes for either.
- `./build.sh -ip desktop debug` completed successfully. The split host-tools
  and desktop Ninja builds both reported no pending compile steps; the debug
  install completed.
- WSL `test_manymesh`: 95 tests ran, 94 passed, and the HTTP integration test
  was skipped because `MANYMESH_HTTP_RANGE_TEST_URL` was unset.
- WSL `test_utils`: 336/336 passed.
- The same counts passed when running the desktop-debug test binaries under
  `out/cmake-debug`.
- `compute_test --api=vulkan --gtest_color=no --gtest_brief=1` passed 7/7
  against `llvmpipe Mesa 26.0.8-1ubuntu0.3 (LLVM 21.1.8)`. This is a CPU
  software Vulkan test, not hardware-GPU verification. Android and
  physical-phone tests were not run.
- WSL exposes `/dev/dxg`, but `vulkaninfo --summary` enumerates only one
  physical device: `llvmpipe (LLVM 21.1.8, 256 bits)`, with
  `PHYSICAL_DEVICE_TYPE_CPU`. Therefore this WSL Vulkan stack cannot provide
  Iris Xe hardware timing for the current Filament test path.
- `compute_test` binary SHA-256:
  `a9ec388f7d3ee2358fe13dbe2e7eb1221cbb2c4969b3dd2e2017df4a06e2a445`.

## Commands

Run from `/root/ManyMesh` in `ManyMesh-Ubuntu-D`:

```sh
./build.sh -ip desktop debug
out/cmake-debug/libs/utils/test_utils --gtest_color=no
out/cmake-debug/libs/manymesh/test_manymesh --gtest_color=no
out/cmake-debug/filament/backend/compute_test --api=vulkan --gtest_color=no --gtest_brief=1
```

The routine WSL service call returned `Wsl/Service/E_ACCESSDENIED`. The same
commands succeeded through the repository-authorized elevated WSL invocation.

## Follow-up: proxy diagnosis and local rerun

The Windows Codex process had `HTTP_PROXY`, `HTTPS_PROXY`, `ALL_PROXY`,
`GIT_HTTP_PROXY`, and `GIT_HTTPS_PROXY` set to `http://127.0.0.1:9`; the
process, user, and machine scopes differ, with the proxy values present only
in the process environment. No TCP listener accepted connections on port 9.
At that time, the Linux checkout's repository-local Git setting pointed to
`http://127.0.0.1:7890`, where a TCP listener was active. WinHTTP reports
direct access, which does not override proxy variables consumed by
applications such as Python requests or curl.

The authorized WSL distro did not inherit any proxy environment variables.
From WSL, `curl -I https://github.com` connected directly and returned HTTP/2
200. This isolates the earlier `127.0.0.1:9` failure to the Windows process
environment; it does not by itself verify retrieval or authentication of a
particular GitHub Actions artifact. A routine WSL invocation again returned
`Wsl/Service/E_ACCESSDENIED`, while the repository-authorized elevated WSL
invocation succeeded. No Windows executable was run.

The public GitHub Actions artifacts API is reachable from WSL. It reports zero
artifacts for the cited hosted Windows run `45622515351`, and also zero for
the latest public Actions run at this check (`46094378916`). Thus there was no
artifact payload to fetch from either run after fixing the proxy path.

The current WSL build tree reported no pending Ninja work. Fresh local reruns
completed with:

- `test_manymesh`: 95 tests, 94 passed, 1 HTTP integration test skipped because
  `MANYMESH_HTTP_RANGE_TEST_URL` was unset.
- `test_utils`: 336/336 passed.
- Vulkan `compute_test`: 7/7 passed on llvmpipe CPU software Vulkan. This is
  not Iris Xe hardware verification.

These are WSL-local build/test results. No artifact payload was available from
the two queried Actions runs. Hardware GPU timing and Android/device testing
remain unverified.

## Current-binary Iris Xe rerun

The just-rebuilt `mm_bench` binary was then run on the local Intel Iris Xe
through WSLg D3D12 with the process-local preload above. The Monkey OBJ was
rendered at 320x180 after 30 warmup and 120 measured frames. Filament reported
`D3D12 (Intel(R) Iris(R) Xe Graphics)` and feature level 1; the command exited
0, wrote the PNG, and returned exactly 120 CPU and 120 GPU samples.

| Scope | Median | p99 | Maximum |
|---|---:|---:|---:|
| CPU frame duration | 2.993 ms | 11.723 ms | 11.886 ms |
| GPU frame duration | 1.697 ms | 8.672 ms | 9.268 ms |

Source SHA-256 is
`c936ff14524d4ff2b03d000e31ea128f473dd7fe1c2f4d1e1f38bf691ccb2b6a`; binary
SHA-256 is `40a980f43c4853da7efa25d0278dbf0dabfd2ecc51711f4edbac7e1734ad0bd2`;
Monkey input SHA-256 is
`7b754119aa286ff618b9ac30038c8aa9a093e2820242913728c8b20d8000ca88`; output
PNG SHA-256 is
`9620ef0e76084046f62fe80e0ad918a60d148a8a32a09fc7804bc812c4895039`.

Reproduction command from the current Debug sample output directory:

```sh
GALLIUM_DRIVER=d3d12 LD_PRELOAD=/usr/lib/wsl/lib/libd3d12core.so \
  ./mm_bench --headless --api opengl --feature-level 1 \
  --assets-path /root/ManyMesh-current/assets --window-size 320x180 \
  --auto-frame --no-shadows --warmup 30 --measure 120 \
  --out /mnt/e/ManyMesh/out/manymesh-iris-monkey-current-rerun-120.png \
  models/monkey/monkey.obj
```

This confirms that the current binary can render and exit cleanly on this
workstation's Iris Xe via the WSL translation path. It is one low-resolution
Debug smoke run, not a stable performance estimate or an algorithmic quality
comparison. The per-process preload remains necessary in this environment.

## OpenGL compute-test follow-up

On 2026-11-29, the OpenGL path was rerun from the `AGENTS.md`-prescribed
`/root/ManyMesh-build/filament/backend/compute_test` binary. The all-tests
invocation aborted with exit code 1 at
`HandleAllocator.h:198` (`assert_invariant(handle)`). Running each of the seven
cases separately produced:

| Test | Result |
|---|---|
| `ComputeTest.basic` | Passed |
| `ComputeTest.copy` | Aborted at the handle assertion |
| `ComputeTest.graphicsConsumesComputeOutput` | Skipped; this barrier test requires Vulkan |
| `ComputeTest.drawIndexedIndirect` | Passed |
| `ComputeTest.manymeshGpuLodNodeTable` | Aborted at the handle assertion |
| `ComputeTest.manymeshGpuCutMatchesCpu` | Aborted at the handle assertion |
| `ComputeTest.manymeshGpuCutGlesShaderCompiles` | Passed |

The adapter reported Mesa llvmpipe OpenGL 4.5, feature level 3, so this is a
software-renderer failure and not evidence of Iris Xe behavior. The binary
SHA-256 was `e2ce2f53eb0a6580e004579a034328761709faa720fd4b5bae2e6ea9350e2ec2`.
This confirms the earlier per-test OpenGL result recorded in the
[2026-11-26 diagnostic](LOCAL_WORKSTATION_VERIFICATION_20261126.md); it does
not identify whether the failed handle creation is a backend implementation
issue or a test/driver interaction. Vulkan 7/7, CPU tests, and the OpenGL
shader-compilation smoke remain separate results; the OpenGL failures are not
counted as passing tests.

## Recovery and final local rerun, 2026-11-29

The previous full `./build.sh -ip desktop debug` invocation was killed while
linking `samples/shadowtest` under memory pressure. A later low-parallelism
build found the generated Abseil `ascii.cc.o` object was zero bytes, left by an
interrupted compile. The source file and Ninja rule were present. I removed
only that generated object, rebuilt `absl_strings`, and completed the full
desktop Debug build with:

```sh
cmake -S /root/ManyMesh -B /root/ManyMesh-build
cmake --build /root/ManyMesh-build --parallel 2
```

The final build exited 0. The OpenGL driver source and header in the WSL source
copy match the Windows worktree byte-for-byte (SHA-256 values below); the WSL
checkout itself is at `21cef5a92739edd6d1d751417a2c20efe4ec2a2d`, while the
Windows worktree is at `825fd6c1dfdf90ae937d0dfafe3e9f308d762d3d`.

After the build, the final binaries produced:

- `test_manymesh --gtest_color=no --gtest_brief=1`: 95 tests, 94 passed, and
  one HTTP integration test skipped because `MANYMESH_HTTP_RANGE_TEST_URL` was
  unset (exit 0).
- `test_utils --gtest_color=no --gtest_brief=1`: 336/336 passed (exit 0).
- `compute_test --api=opengl --gtest_color=no --gtest_brief=1`: 6 passed,
  1 skipped, exit 0. The skipped test is
  `ComputeTest.graphicsConsumesComputeOutput`, which requires Vulkan.
- `compute_test --api=vulkan --gtest_color=no --gtest_brief=1`: 7/7 passed
  (exit 0).

Both compute suites reported Mesa llvmpipe; these results verify software
backend behavior, not Iris Xe or mobile GPU performance. The OpenGL compute
dispatch now avoids debug validation against a graphics pipeline layout, which
does not exist for compute dispatch; graphics descriptor validation remains
enabled. The Iris Xe route, Android, and physical-phone tests were not rerun.

Final source hashes:

- `OpenGLDriver.cpp`: `4719cec764a23fd136c3d4c80a084e7c2c9f2f1fb6de76b3846e53cc65eb7c8c`
- `OpenGLDriver.h`: `964829958f3f03af589d70cc0dcd8f539c600e717bed85c6f9f656343d13735c`

Final binary hashes:

- `compute_test`: `f8ee03d0aa367375889e79899b31ce583d8aaf20c208b7dd96e8e0e65dbb02b7`
- `test_manymesh`: `c388d777af06f29185ff98434a75fdfae1ffbe51bb16802d88c54ac66f543d77`
- `test_utils`: `24fa62c7e7a906ff8f8e5c279c4db2fb67a78a55b97168cb41ecf0a5e70c6a74`

The normal sandbox WSL invocation still returns `E_ACCESSDENIED`; the
repository-authorized elevated WSL invocation starts the stopped distro and
works. A later direct Git test found that `/root/ManyMesh` still had a local
`http.proxy=http://127.0.0.1:7890` entry, which caused `git ls-remote` to fail
even though direct `curl` worked. That one WSL-checkout-local entry was removed;
the same `git ls-remote` then succeeded. The Windows process-level proxy at
`127.0.0.1:9` was not changed. No WSL service, Defender, or Smart App Control
setting was changed.

## Exact-current-source clean build and rerun

The Windows workspace is at `825fd6c1dfdf90ae937d0dfafe3e9f308d762d3d`, while
the original WSL research checkout remained at `21cef5a92739edd6d1d751417a2c20efe4ec2a2d`.
To avoid treating the older checkout as exact-source evidence, I fetched the
current `main` commit and created a separate detached Linux worktree at
`/root/ManyMesh-current`. The six modified C++/CMake files from the Windows
workspace were overlaid there and verified as modified against that commit:

- `filament/backend/CMakeLists.txt`
- `filament/backend/src/opengl/OpenGLDriver.cpp`
- `filament/backend/src/opengl/OpenGLDriver.h`
- `filament/backend/src/ostream.cpp`
- `libs/utils/src/JobSystem.cpp`
- `samples/mm_bench.cpp`

The original WSL checkout and the single `main` branch were left untouched. A
new Debug build was configured in `/root/ManyMesh-current-build` and all 573
build steps completed successfully:

```sh
cmake -S /root/ManyMesh-current -B /root/ManyMesh-current-build \
  -G Ninja -DCMAKE_BUILD_TYPE=Debug
cmake --build /root/ManyMesh-current-build \
  --target test_manymesh test_utils compute_test --parallel 2
```

Freshly built test results:

- `test_manymesh`: 95 total, 94 passed, 1 HTTP integration test skipped because
  `MANYMESH_HTTP_RANGE_TEST_URL` was unset; exit 0.
- `test_utils`: 336/336 passed; exit 0. Leak-detector messages are emitted by
  tests that intentionally exercise leak reporting; the suite passed.
- OpenGL `compute_test`: 6 passed, 1 Vulkan-only barrier test skipped; exit 0.
- Vulkan `compute_test`: 7/7 passed; exit 0.

Both compute backends selected Mesa llvmpipe, a CPU software device. These tests
verify the exact-current-source build and software backend behavior; they do
not establish Iris Xe or mobile GPU performance. Plain sandboxed WSL calls still
return `Wsl/EnumerateDistros/Service/E_ACCESSDENIED`; the repository-authorized
elevated WSL invocation succeeds. The Windows WSL service was already running,
so no service configuration or security setting was changed.

## WSL access and current-workspace rerun

On the follow-up check, Windows reported `WslService` as running and the D-drive
`ext4.vhdx` was present (68,740,448,256 bytes). The ordinary sandboxed WSL call
still failed at the WSL service boundary with
`Wsl/EnumerateDistros/Service/E_ACCESSDENIED`; the registered distro started
successfully through the repository-authorized elevated invocation. This is a
Codex sandbox access restriction, not a stopped WSL service or evidence of a
damaged distro disk. No service, Defender, Smart App Control, or proxy setting
was changed.

The Windows workspace is now at `98e36a21725984c746f22962d4b372942ca0559b`,
whose parent is `825fd6c1dfdf90ae937d0dfafe3e9f308d762d3d`. The six C++/CMake
files changed by this commit match byte-for-byte in `/root/ManyMesh-current`
and `E:\ManyMesh`; the Linux checkout also retains the current commit's parent
as its base. The isolated checkout and build tree were left intact. The
repository-prescribed targets rebuilt with no pending Ninja work, then were
rerun through the elevated WSL invocation:

- `test_manymesh`: 95 total, 94 passed, one HTTP integration test skipped
  because `MANYMESH_HTTP_RANGE_TEST_URL` was unset.
- `test_utils`: 336/336 passed.
- OpenGL `compute_test`: 6 passed, one Vulkan-only test skipped.
- Vulkan `compute_test`: 7/7 passed.

Both compute paths selected Mesa llvmpipe CPU software rendering. These results
verify the current local C++ inputs and software paths; they do not verify Iris
Xe GPU performance, Android, a physical phone, or the research quality gate.

## Iris Xe render smoke and benchmark window fix

The current `samples/mm_bench.cpp` was rebuilt in the full desktop Debug tree
after correcting its asynchronous screenshot handoff and frame accounting. The
source SHA-256 was
`c936ff14524d4ff2b03d000e31ea128f473dd7fe1c2f4d1e1f38bf691ccb2b6a`.
`./tools/reorganize-headers/run.py samples/mm_bench.cpp` reported that it skips
this file because its include block contains preprocessor conditionals.

The hardware smoke command used the Monkey OBJ, 320x180 output, 3 warmup frames,
and 12 measured frames through Mesa OpenGL on WSL D3D12. Filament identified
`D3D12 (Intel(R) Iris(R) Xe Graphics)` (feature level 1). One run produced
exactly 12 CPU and 12 GPU samples. GPU median was 2.541 ms (p99/max 12.697 ms);
CPU median was 5.746 ms (p99/max 58.118 ms). The PNG was written and visually
checked at `out/manymesh-iris-monkey-timing-fixed.png`.

Reproduction command from the Debug sample output directory:

```sh
GALLIUM_DRIVER=d3d12 ./mm_bench --headless --api opengl --feature-level 1 \
  --assets-path /root/ManyMesh-current/assets --window-size 320x180 \
  --auto-frame --no-shadows --warmup 3 --measure 12 \
  --out /mnt/e/ManyMesh/out/manymesh-iris-monkey-timing-fixed.png \
  models/monkey/monkey.obj
```

This is a rendering and counter-integrity smoke check, not a performance result:
it is a 12-frame Debug run at low resolution through the WSL D3D12 translation
path, with a large tail latency. The process then terminated with exit 139 in
the `FEngine::loop` thread after printing the report. GDB reproduced SIGSEGV at
an unsymbolized address (`0x00007fffdc841b10`); the available backtrace did not
attribute it to a source line. Therefore the capture and sample counts are
verified, while clean hardware-process shutdown and Iris Xe performance remain
unverified. Do not use these timings in a comparison or publication.

Observation history: the first run before the CPU-window fix counted 13 CPU
samples; after the fix, a D3D12 run reported 12/12 CPU/GPU samples and the
timings above. A later repeat with the same final source wrote the PNG but
segfaulted before printing timing statistics. A one-frame shutdown deferral was
tried and did not remove the crash, so it was reverted. The same capture path on
llvmpipe exited cleanly, but returned only 10/12 GPU samples and an implausible
261,588 ms maximum; this software result is discarded. Together these runs
localize the observed instability to the WSL D3D12 route more strongly than to
the software path, but do not prove the driver is the cause.

The Debug `compute_test --api opengl` run did select the Iris Xe D3D12 adapter,
but all 7 tests were skipped by the backend's feature-level gate (feature level
1); this is not a passing compute test. The software OpenGL/Vulkan counts above
remain separate software-only evidence.

The benchmark now filters CPU durations to the configured warmup/measurement
interval and selects GPU FrameInfo records by `beginFrame` within the same
interval. This fixes the earlier extra CPU sample and excludes frames outside
the requested GPU window.

## WSLg D3D12 thread-exit workaround and repeat

The local stack is WSL 3.0.5.0 / WSLg 1.0.79, Ubuntu 26.04.1, and Mesa
26.0.8-1ubuntu0.3. A WSLg report describes a matching D3D12 failure: Mesa
unloads `libd3d12core.so`, after which a thread-local destructor jumps into the
unmapped library at thread exit. Its control matrix reports D3D12 exit 139 and
llvmpipe exit 0, and a second report gives this process-local workaround:
`LD_PRELOAD=/usr/lib/wsl/lib/libd3d12core.so` ([WSLg issue #1497](https://github.com/microsoft/wslg/issues/1497),
[WSLg issue #1533](https://github.com/microsoft/wslg/issues/1533)). This is a
reported workaround, not a system fix. It requires no Windows or distro
configuration changes.

Local controls matched that pattern. Filament's built-in `hellotriangle
--screenshot` exited 139 on D3D12 without the preload, exited 0 on llvmpipe,
and exited 0 on D3D12 with the preload. The ManyMesh smoke run also changed
from an intermittent SIGSEGV to two clean 120-frame D3D12 runs when the process
was launched with the preload. Filament reported `D3D12 (Intel(R) Iris(R) Xe
Graphics)`, feature level 1. Each run used 30 warmup frames, 120 measured
frames, a 320x180 Monkey OBJ render, and exited 0 with exactly 120 CPU and 120
GPU samples:

| Run | CPU median / p99 / max (ms) | GPU median / p99 / max (ms) | Exit |
|---|---:|---:|---:|
| 1 | 2.821 / 13.946 / 14.352 | 1.708 / 9.422 / 9.722 | 0 |
| 2 | 2.223 / 10.642 / 11.111 | 1.367 / 7.168 / 7.241 | 0 |

Both runs used source SHA-256
`c936ff14524d4ff2b03d000e31ea128f473dd7fe1c2f4d1e1f38bf691ccb2b6a`, Debug
binary SHA-256
`25dcce956e5b06c1030c61fbd89b723b0d66041ab193505f2ab595982b1594cc`, and
Monkey input SHA-256
`7b754119aa286ff618b9ac30038c8aa9a093e2820242913728c8b20d8000ca88`. Both
static PNGs have SHA-256
`9620ef0e76084046f62fe80e0ad918a60d148a8a32a09fc7804bc812c4895039`.
Reproduction command from the Debug sample output directory:

```sh
GALLIUM_DRIVER=d3d12 LD_PRELOAD=/usr/lib/wsl/lib/libd3d12core.so \
  ./mm_bench --headless --api opengl --feature-level 1 \
  --assets-path /root/ManyMesh-current/assets --window-size 320x180 \
  --auto-frame --no-shadows --warmup 30 --measure 120 \
  --out /mnt/e/ManyMesh/out/manymesh-iris-monkey-preload-120.png \
  models/monkey/monkey.obj
```

This verifies local Iris Xe rendering, frame accounting, screenshot write, and
clean process exit through the WSL D3D12 path when the per-process workaround
is applied. The two timing summaries vary materially; they are short Debug
smoke runs through WSL, not a matched-quality, Release, full-frame, or paper
performance result. The hardware `compute_test` remains skipped at feature
level 1, while the separate CPU test suites and software compute tests above
pass. Future D3D12 screenshot runs on this workstation must use the same
per-process preload until the WSLg issue is fixed upstream; do not set it
globally.

## Current-source WSL access and CPU rerun

On this rerun, Windows reported `WslService` as `Running` with startup type
`Automatic`. A normal sandboxed `wsl` invocation returned
`Wsl/EnumerateDistros/Service/E_ACCESSDENIED`; the repository-authorized
elevated invocation entered `ManyMesh-Ubuntu-D` successfully. This is an
invocation permission boundary, not a stopped WSL service. No WSL, Defender,
Smart App Control, or proxy configuration was changed.

The prescribed `/root/ManyMesh-build` targets an older `/root/ManyMesh`
checkout, so it was not used as evidence for this Windows workspace. Instead,
the isolated `/root/ManyMesh-current` checkout at base commit
`825fd6c1dfdf90ae937d0dfafe3e9f308d762d3d` was verified against the Windows
workspace commit `98e36a21725984c746f22962d4b372942ca0559b`. The changed
`samples/mm_bench.cpp` matches byte-for-byte (SHA-256
`c936ff14524d4ff2b03d000e31ea128f473dd7fe1c2f4d1e1f38bf691ccb2b6a`). The
following build completed successfully in Debug mode:

```sh
cmake --build /root/ManyMesh-current-build \
  --target test_manymesh test_utils mm_bench --parallel 2
```

Fresh local results:

- `test_manymesh`: 95 total, 94 passed, 1 HTTP transport test skipped because
  `MANYMESH_HTTP_RANGE_TEST_URL` was unset; exit 0.
- `test_utils`: 336/336 passed; exit 0.
- `mm_bench`: rebuilt successfully; binary SHA-256
  `40a980f43c4853da7efa25d0278dbf0dabfd2ecc51711f4edbac7e1734ad0bd2`.

These are CPU test results and a local build. They do not change the separate
limitations above: hardware `compute_test` remains unavailable at the
reported feature level, and mobile performance and the research quality gate
remain unverified.

## Exact workspace snapshot: fresh CPU test build

To avoid using either older WSL checkout as evidence, a source archive of the
current Windows workspace commit `98e36a21725984c746f22962d4b372942ca0559b`
was extracted to `/root/ManyMesh-verify-98e36a2` on the D-drive WSL virtual
disk. The working-tree `samples/mm_bench.cpp` was overlaid; its SHA-256 and
the `tools/mmgeo/src/main.cpp` SHA-256 match `E:\ManyMesh`. A fresh Ninja Debug
build was configured at `/root/ManyMesh-verify-build-98e36a2`.

Build and test commands:

```sh
cmake -S /root/ManyMesh-verify-98e36a2 \
  -B /root/ManyMesh-verify-build-98e36a2 -G Ninja -DCMAKE_BUILD_TYPE=Debug
cmake --build /root/ManyMesh-verify-build-98e36a2 \
  --target test_manymesh test_utils --parallel 2
/root/ManyMesh-verify-build-98e36a2/libs/manymesh/test_manymesh \
  --gtest_color=no
/root/ManyMesh-verify-build-98e36a2/libs/utils/test_utils \
  --gtest_color=no --gtest_brief=1
```

Both targets built successfully. `test_manymesh` ran 95 tests: 94 passed and
the HTTP transport integration test was skipped because
`MANYMESH_HTTP_RANGE_TEST_URL` was unset (exit 0). `test_utils` passed 336/336
(exit 0). The test binary SHA-256 values are:

- `test_manymesh`: `dc39cfdb65e1975bef3a3792f85f2f346f04981858aff3de95b519d76dccf976`
- `test_utils`: `fc3c2be311da29def859c00a27a3efcd6603578d7998504167635a41a88ef5ea`

The regular sandbox invocation still fails to enumerate WSL with
`Wsl/EnumerateDistros/Service/E_ACCESSDENIED`; the repository-authorized
elevated invocation succeeds. Windows reports `WslService` running. This is an
invocation permission boundary, not a stopped WSL service. No Windows security,
WSL service, or proxy setting was changed. No hardware-GPU or Android test was
run by this exact-snapshot build.

## Exact-source geometry and FSR1 quality screen

The same source snapshot then built the current `mmgeo` and `mm_bench` targets
successfully (924 Ninja steps, parallelism 2). Clang emitted third-party
Assimp warnings for an unsupported `-Wno-nontrivial-memcall` option; both
requested targets linked successfully. Binary hashes:

- `mmgeo`: `b6a822675784f1dca3f71fdf62ec1424365626b6a6bb4f97344b95031394184e`
- `mm_bench`: `b90a3109880fbb4d09ce390bacda7fc666edab26bb22c8effc3a2fa29f595176`

Using these binaries, two Monkey DAG partitions were generated from the
15,744-face source. The default `128/128` and the tested `64/64` setting both
produced 7,872-face cuts. Each mmgeo audit reported 168 boundary edges and
zero non-manifold edges, duplicate faces, degenerates, or flipped triangles.
Eight fixed orbit views were then captured at 640x360: the full source used
4x-MSAA without FSR; both candidates used half-resolution 4x-MSAA plus Filament
FSR1 EASU+RCAS. The same-cut control confirmed that FSR changed the output.
The renderer identified `llvmpipe Mesa 26.0.8-1ubuntu0.3 (LLVM 21.1.8)`.

The `64/64 minus 128/128` mean image-quality deltas were PSNR `-0.073098 dB`,
SSIM `-0.000170`, LDR-FLIP `+0.00011261` (worse), and silhouette XOR
`+0.00003201` (worse). The frozen +0.25 dB PSNR and -0.0001 FLIP improvement
requirements failed, so close this cluster-size-only configuration. This is
one reused development asset with correlated views, no QEM/meshoptimizer
comparison, and no hardware, mobile, or generalization result. See the
[protocol](FILAMENT_FSR1_CLUSTER_PARTITION_SCREEN_20261129_PROTOCOL.md),
[result](FILAMENT_FSR1_CLUSTER_PARTITION_SCREEN_20261129_RESULT.md),
[capture manifest](filament_fsr1_cluster_partition_screen_capture_20261129.json),
and [per-view score receipt](filament_fsr1_cluster_partition_screen_20261129.json).
