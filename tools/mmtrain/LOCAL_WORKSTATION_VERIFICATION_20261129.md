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
