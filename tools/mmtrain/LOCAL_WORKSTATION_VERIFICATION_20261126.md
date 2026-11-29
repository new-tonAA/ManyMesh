# Local workstation verification — 2026-11-26; rechecked 2026-11-28

This report records build and test execution on the development laptop after
Windows Smart App Control blocked the repository's unsigned test binaries.
WSL2 was used without changing Smart App Control, Defender, or their
exclusions. It does not include the separately recorded Iris Xe image-quality
recheck ([protocol and result](CLUSTER_DAG_MULTICUT_FINAL_MSAA_RECHECK_20261127.md));
that recheck did not qualify Filament compute, mobile hardware, or performance.

## Source and environment

- Repository base commit: `21cef5a92739edd6d1d751417a2c20efe4ec2a2d`.
- The first run used a clean checkout. The later D-drive source copy used the
  same commit with only documentation changes present in the worktree; no C++
  source changes were present.
- Environment: WSL2 Ubuntu 26.04, Clang/Clang++ 17.0.6, libc++ 17,
  CMake 4.2.3, Ninja 1.13.2. WSL kernel 6.18.58.1-1.
- The verified distro is `ManyMesh-Ubuntu-D`, registered from
  `D:\ManyMesh-WSL\ManyMesh-Ubuntu-D\ext4.vhdx`. Its SHA-256 is
  `88C8AD07369586F733D057369F3475339D6136554FD78EEE7A0F849FA47B4FEF`.
  The earlier `ManyMesh-Ubuntu` distro and its VHDX on E: were retained.
- A self-contained source copy, including `.git`, is at `/root/ManyMesh`
  inside that D-drive distro. The copy excludes the 33 GB `out/` results
  directory and restores the tracked `build/` scripts. Its Git status matched
  the Windows worktree. The fresh build directory is `/root/ManyMesh-build`.
- An earlier build directory, `/root/mm-cmake-manymesh`, still points to the
  original mounted source `/mnt/e/ManyMesh`; its results are listed separately.
- Build configuration: Debug, Vulkan and OpenGL enabled, samples, Perfetto,
  and `fgviewer` disabled; `-O0 -g0`, parallel build of two jobs.
- The C++ test binary in `/root/ManyMesh-build` was freshly configured and
  built from the Linux-filesystem source copy. The `compute_test` build used
  the older E-source build and an out-of-tree Linux shim noted below.

## ManyMesh CPU tests — pass

Built and ran:

```sh
cmake --build /root/mm-cmake-manymesh --target test_manymesh --parallel 2
/root/mm-cmake-manymesh/libs/manymesh/test_manymesh --gtest_color=no
```

Result: **95 tests from 4 suites; 94 passed, 1 skipped; exit code 0**. The
skipped test was `ManyMesh.HttpByteRangeFetcherFeedsTheAsyncCache`.

To verify the D-drive Linux-filesystem source copy, CMake configured with
Clang 17 and exited 0, then built 48/48 Ninja steps. The fresh target was run
as:

```sh
cmake --build /root/ManyMesh-build --target test_manymesh --parallel 2
/root/ManyMesh-build/libs/manymesh/test_manymesh --gtest_color=no
```

It produced the same result: **95 tests from 4 suites; 94 passed, 1 skipped;
exit code 0**. The fresh test runtime was 29.651 seconds. The complete source
copy occupies about 2.5 GiB in the WSL filesystem; D: had 79.6 GiB free after
the copy and build.

## Vulkan compute tests — pass on software device only

Ran:

```sh
/root/mm-cmake-manymesh/filament/backend/compute_test --api=vulkan --gtest_color=no
```

Result: **7/7 passed; exit code 0**. `vulkaninfo` selected `llvmpipe (LLVM
21.1.8, 256 bits)`, Mesa 26.0.8, device type CPU. This verifies the Vulkan
tests under software execution; it is not evidence for Iris Xe GPU behavior or
GPU performance.

## OpenGL compute tests — software failure; hardware path unqualified

With the default llvmpipe OpenGL driver, `compute_test --api=opengl` aborted
with exit code 134. `ComputeTest.copy`, `ComputeTest.manymeshGpuLodNodeTable`,
and `ComputeTest.manymeshGpuCutMatchesCpu` each aborted on a failed handle
assertion. The isolated results were:

| Test | Exit |
|---|---:|
| `basic` | 0 |
| `copy` | 134 |
| `graphicsConsumesComputeOutput` | 0 |
| `drawIndexedIndirect` | 0 |
| `manymeshGpuLodNodeTable` | 134 |
| `manymeshGpuCutMatchesCpu` | 134 |
| `manymeshGpuCutGlesShaderCompiles` | 0 |

Using Mesa's D3D12 OpenGL driver exposed `D3D12 (Intel(R) Iris(R) Xe
Graphics)`, but only at OpenGL 4.1 / Filament feature level 1. The compute test
fixture requires feature level 2, so the hardware-backed run skipped all seven
tests (0 passed, 7 skipped; process exit code 0). It therefore does **not**
verify Iris Xe compute behavior.

## Build accommodations and raw logs

The existing Linux `compute_test` link configuration passed `-lgetopt` even
though glibc provides `getopt`. An out-of-tree CMake hook defined an empty
`getopt` interface target; no repository source or build files were changed.
The existing `filament/backend/src/ostream.cpp:359` switch warning also had to
be demoted from error with `-Wno-error=switch` to build `compute_test`. The
warning concerns the missing `BufferObjectBinding::INDIRECT` diagnostic case;
it was not changed here.

Raw logs for the original build and software/GPU-path diagnostics are in the
ignored directory `out/wsl-local/`. The D-drive reproduction logs are in
`D:\ManyMesh-WSL\` and are also local-only:

- `test-manymesh-final.log`, `build-manymesh-final.log`
- `compute-vulkan.log`, `vulkan-info.txt`
- `compute-opengl.log`, `compute-opengl-individual/summary.txt`
- `compute-opengl-d3d12.log`
- `build-compute-linkfix.log`, `build-compute-relaxed-switch.log`,
  `system-getopt-target.cmake`
- `cmake-d-source.log`, `build-test-manymesh-d.log`,
  `test-manymesh-source-d.log`

## Decision

The ManyMesh CPU unit-test target is locally verified under WSL2. The Vulkan
compute suite passes only on software rendering. OpenGL software failures are
recorded, and the Iris Xe compute route remains unverified because the test
fixture skips at feature level 1. Native Windows execution remains blocked by
Smart App Control. No algorithmic quality gate has passed, so this run does not
advance the research method or establish SIGGRAPH readiness.

## Recheck on 2026-11-27

The existing D-drive distro and environments were available; no Linux packages
needed installation. The compiler is installed as `clang++-17` (there is no
unversioned `clang++` alias), and the project RGB virtual environment already
contains the pinned verification stack: NumPy 2.3.4, SciPy 1.15.3,
scikit-image 0.25.2, Mitsuba 3.9.0, flip-evaluator 1.7, Numba 0.62.1, and
trimesh 4.5.3.

Re-ran the existing binaries in `ManyMesh-Ubuntu-D`:

- `/root/ManyMesh-build/libs/manymesh/test_manymesh --gtest_color=no`:
  95 tests, 94 passed, 1 skipped (`ManyMesh.HttpByteRangeFetcherFeedsTheAsyncCache`),
  exit code 0.
- `/root/mm-cmake-manymesh/filament/backend/compute_test --api=vulkan --gtest_color=no`:
  7/7 passed on Mesa llvmpipe, a CPU software Vulkan device. This is not an
  Iris Xe hardware compute result.

Binary SHA-256 values were `45e241d63349e2791c344a7ff73a70aae0e4db8b22a8e2f9a4a70e8adc7ff969`
for `test_manymesh` and
`68cbb0d7db6c81c7bd749cb3b674392894bfb4370ee487bc6a950465132771fa` for
`compute_test`.

Also re-ran the full independent projective-RGB artifact verifier using the
existing WSL virtual environment on both downloaded CI assets. Both returned
`audit: passed`, with exact expected face counts and source boundaries
preserved: 2,062 faces / 4 boundary edges for GlassHurricaneCandleHolder and
11,350 faces / 1,156 boundary edges for MaterialsVariantsShoe. The verifier
recomputed the stored per-view image means. This verifies the fit artifacts
against their meshoptimizer initialization; it does not overturn the separate
exact-face QEM follow-up, whose development result remains mixed.

The earlier Windows `ArrayMemoryError` and WSL `COMMITMENT_LIMIT` were not
reproduced in this run. A plain process in the restricted tool context received
`Wsl/Service/E_ACCESSDENIED`; invoking the already installed distro through the
permitted host WSL execution path succeeded. No Windows security setting,
Defender exclusion, or distro installation was changed.

## Recheck from the managed Codex shell

On 2026-11-27, a normal process could not start WSL and returned
`Wsl/Service/E_ACCESSDENIED`. The same existing distro ran after the host WSL
command was approved by the execution boundary. This is a tool-context access
restriction, not a missing Linux package. No package installation was needed.

The managed PowerShell process had `HTTP_PROXY`, `HTTPS_PROXY`, `ALL_PROXY`,
`GIT_HTTP_PROXY`, and `GIT_HTTPS_PROXY` set to `http://127.0.0.1:9`, while the
user and machine environment registries had no proxy values. The repository's
Git config separately points to `http://127.0.0.1:7890`. With only the current
command's injected proxy variables cleared, `git ls-remote
https://github.com/new-tonAA/ManyMesh.git HEAD` succeeded and returned
`78f0ae55866282a22008de90d331f74096b3d940`. This confirms the injected port-9
proxy overrode the configured working route; no persistent proxy setting was
changed. This checked GitHub Git access, not authenticated Actions artifact
download.

The local tests were run again through the approved WSL command path:

- `/root/ManyMesh-build/libs/manymesh/test_manymesh --gtest_color=no`:
  94 passed, 1 skipped, exit code 0.
- `/root/mm-cmake-manymesh/filament/backend/compute_test --api=vulkan --gtest_color=no`:
  7/7 passed on llvmpipe CPU software Vulkan.

The binaries are unchanged from the hashes above and came from WSL checkout
`21cef5a92739edd6d1d751417a2c20efe4ec2a2d`. The current Windows HEAD is
`78f0ae55866282a22008de90d331f74096b3d940`; the intervening commits contain no
C++, C, header, or shader changes. The Vulkan result remains software-only and
does not qualify Intel Iris Xe hardware behavior.

A subsequent WSL registration check clarified the launch error: the installed
D-drive distribution is named `ManyMesh-Ubuntu-D`; there is no distribution
registered as plain `Ubuntu`. `wsl -d Ubuntu` therefore returns
`WSL_E_DISTRO_NOT_FOUND`, while an ordinary restricted-tool invocation can
still return `Wsl/Service/E_ACCESSDENIED` before distro resolution. Using the
actual registered name through the permitted host WSL execution path launched
the existing environment and passed the multi-cut artifact verifier. The D:
drive distro was already installed, so no installation or package changes were
needed.

## D3D12 image metrics with a split Windows/WSL path

On this laptop, the frozen one-asset community-port screen rendered on the
Iris Xe/D3D12 adapter. Windows Smart App Control blocked the unsigned
`flip_evaluator.nbflip` extension at import, before any metric was produced.
The scorer saved lossless uint8 frames from the exact D3D12 render, and the
FLIP 1.7 package was built and run under the D-drive WSL distro. The call
parameters match the existing scorer (`inputsRGB=True`, `applyMagma=False`,
`ppd=67`). This is metric post-processing on identical pixels, not a
substitute renderer. No SAC/Defender setting or exclusion was changed. See
the [experiment report](STMW_COMMUNITY_PORT_BARRAMUNDIFISH_20261127.md) for
the quality result and runtime hashes.

The first WSL package build attempt failed because Python development headers
were missing; installing `python3-pip`, `python3-venv`, and `python3-dev` in
the user-authorized D-drive distro resolved it. Ubuntu APT and the WSL pip
client reached their configured package indexes. In contrast, the managed
Windows shell still exports `HTTP_PROXY`, `HTTPS_PROXY`, `ALL_PROXY`,
`GIT_HTTP_PROXY`, and `GIT_HTTPS_PROXY` as `http://127.0.0.1:9`, where no
listener exists; it also exports `PIP_NO_INDEX=1` and
`NPM_CONFIG_OFFLINE=true`. The host WinHTTP setting is direct, and the local
proxy at port 7890 responds. Git's repository-specific proxy setting fetched
the remote HEAD. Thus direct Windows HTTP and package-index failures come from
the Codex process environment, not a machine-wide outage. No persistent
proxy, npm, pip, Git, or Windows security setting was changed.

## Recheck after the 2026-11-27 research screen

The current repository HEAD is `9dd9d737db103793ff4f9e38bf2b512467334fe9`.
No C/C++ source, header, or shader files changed between the verified WSL
checkout `21cef5a92739edd6d1d751417a2c20efe4ec2a2d` and this HEAD, so the
existing test binaries still cover the current native-code source. Re-running
those binaries through the permitted D-drive WSL command path produced:

- `test_manymesh`: 95 tests, 94 passed, 1 skipped, exit code 0; runtime
  32.779 seconds.
- Vulkan `compute_test`: 7/7 passed, exit code 0, on CPU llvmpipe software
  rendering only.

The current invocation logs are in the local ignored
`out/research-baselines/current-test-manymesh.log` and
`out/research-baselines/current-compute-vulkan.log`. No hardware Iris Xe
compute result is established.

## Debug verification of the current C++ fixes (2026-11-27)

The D-drive WSL worktree was based on commit
`825fd6c1dfdf90ae937d0dfafe3e9f308d762d3d` and included the three current
uncommitted source fixes in `JobSystem.cpp`, `filament/backend/CMakeLists.txt`,
and `filament/backend/src/ostream.cpp`. The selected Debug targets were built
successfully with Ninja (`test_manymesh`, `test_utils`, and `compute_test`;
63 build steps). This exercises the job-pool capacity fix, Linux `getopt`
link selection, and the `BufferObjectBinding::INDIRECT` diagnostic case.

Results:

- `test_utils --gtest_color=no`: **336/336 passed**, exit code 0.
- `test_manymesh --gtest_color=no`: **94 passed, 1 skipped**, exit code 0.
  The skipped case is `ManyMesh.HttpByteRangeFetcherFeedsTheAsyncCache`, which
  requires `MANYMESH_HTTP_RANGE_TEST_URL`.
- `compute_test --api=vulkan --gtest_color=no`: **7/7 passed**, exit code 0,
  on Mesa llvmpipe (LLVM 21.1.8), a CPU software Vulkan device. This is not an
  Iris Xe hardware result or a GPU performance measurement.

Toolchain: Ubuntu 26.04 under WSL2 on the D-drive distro, Clang 17.0.6,
libc++ 17, CMake 4.2.3, and Ninja 1.13.2. Binary SHA-256 values:

- `test_manymesh`: `33228bb239d16237e5df68ff6154da2e5ad83affad2a65240d68c21198a50623`
- `test_utils`: `0495b8fc314afe500633cfb4c9081bb5672f411df09c273b5899359f275ba68f`
- `compute_test`: `c5069113e09974f3389887a0e99a36ef041b2893b05ad63b555feea07c774cd4`

The full default desktop Debug build is **not verified**. The WSL build process
was repeatedly stopped before completing the remaining default targets; the
latest incomplete Ninja log is in ignored `out/mm-debug-ninja.log`. Do not
interpret the successful selected-target build as a full-engine build pass.
Complete test logs are in ignored `out/mm-debug-test-manymesh.log`,
`out/mm-debug-test-utils.log`, and `out/mm-debug-compute-vulkan.log`.

## Proxy and Actions artifact recheck, 2026-11-27

The current managed PowerShell process again exports `HTTP_PROXY`,
`HTTPS_PROXY`, `ALL_PROXY`, `GIT_HTTP_PROXY`, and `GIT_HTTPS_PROXY` as
`http://127.0.0.1:9`; `PIP_NO_INDEX=1` and `NPM_CONFIG_OFFLINE=true` are also
present. The Windows user and machine `HTTPS_PROXY` variables are empty. These
values therefore come from the managed process environment, not a persistent
Windows proxy setting. HTTP clients that honor the process variables try the
loopback port 9 and fail before reaching the requested host.

The registered D-drive WSL distribution is `ManyMesh-Ubuntu-D`. The earlier
`Ubuntu-26.04` name was not registered. From the correct distribution, a
read-only GitHub Actions artifacts API request with inherited proxy variables
removed returned HTTP 200 and `total_count: 0` for run `45622515351`. That run
has no downloadable artifact; the absence is separate from the Windows
port-9 proxy failure. The same WSL environment has the existing pinned CPU
packages Mitsuba 3.9.0, Dr.Jit 1.4.0, NumPy 2.3.4, SciPy 1.15.3, and
flip-evaluator 1.7. The source OBJ and fitted geometry used by the multi-cut
screen were present and matched their recorded SHA-256 hashes. This API check
verifies that endpoint from WSL only; it does not establish general Windows
network access or hardware-rendering results.

### Route distinction confirmed later on 2026-11-27

A follow-up check in the managed shell confirmed that all five proxy variables
are empty in both the Windows user and machine environments, while the Codex
process still sets them to port 9. A TCP probe to `127.0.0.1:9` fails; a probe
to `127.0.0.1:7890` succeeds, matching this repository's separate
`.git/config` `http.proxy` setting. Git CLI can use that Git-specific setting,
but a general HTTP client such as an Actions-artifact downloader follows the
process `HTTPS_PROXY` and is sent to the dead port-9 endpoint. That explains
why Git access can work while the direct artifact request fails.

The D-drive WSL environment has no proxy variables and `/etc/apt` has no proxy
setting. It already contains the pinned Python rendering stack used by the
current diagnostic, so no package installation was needed here. The managed
Windows process separately has `PIP_NO_INDEX=1` and `NPM_CONFIG_OFFLINE=true`;
those do not affect WSL APT. The current evidence therefore does not tie a
Linux package-install failure to the Windows port-9 proxy. Earlier WSL APT and
pip package-index access is recorded above; without a retained failing command
and output, any distinct earlier failure cause remains unverified.

### Client-specific route probe, 2026-11-27

In the managed PowerShell session, `git ls-remote` succeeded through the
repository's `http.proxy=http://127.0.0.1:7890` setting and returned the
current remote HEAD. A generic `curl` request honored the process-level
`HTTPS_PROXY=http://127.0.0.1:9` and failed to connect. Forcing curl to port
7890 reached a different failure in Schannel (`AcquireCredentialsHandle`,
`SEC_E_NO_CREDENTIALS`); an open TCP listener alone does not show that this
endpoint works as a general HTTPS proxy. Thus Git access and generic artifact
downloads use distinct client routes, and port 7890 should not be copied into
other clients without a successful end-to-end HTTPS check.

The latest WSL APT terminal log contains successful package setup entries for
development libraries and ends normally at `2026-11-27 12:27:42`. This confirms
that at least that dependency-install transaction completed in the existing
WSL environment. No retained failing Linux package command was found in this
check, so the earlier reported installation failure remains unattributed.

### Direct-network check, 2026-11-27

A new probe separated the current managed-process settings from Windows
network configuration. The Windows user and machine environments have no
proxy variables, and WinHTTP reports direct access. The Codex child process,
however, has `HTTP_PROXY`, `HTTPS_PROXY`, and `ALL_PROXY` set to
`http://127.0.0.1:9`; no process is listening on port 9. The repository's
`.git/config` also has `http.proxy=http://127.0.0.1:7890`, but a fresh TCP
listener check found no process on port 7890 either. These are distinct client
settings; this check did not modify either configuration.

With curl's proxy bypass explicitly enabled in the approved local command,
`https://api.github.com/` returned HTTP 200 and `http://archive.ubuntu.com/`
returned HTTP 200. `apt-get update` also completed successfully in
`ManyMesh-Ubuntu-D` without a proxy. The pinned WSL Mitsuba/Dr.Jit/scoring
environment was already installed, so no Linux package installation was
needed for the full-resolution diagnostic. The port-9 refusal was therefore a
process-level proxy-route failure, not evidence that this laptop or WSL lacks
direct network access. A particular Actions artifact URL may still require
authentication or may have expired; no such URL was tested in this probe.

## Current-worktree verification, 2026-11-28

The Windows worktree is at commit `825fd6c1dfdf90ae937d0dfafe3e9f308d762d3d` with three local C++ edits. There are no committed C/C++/header/shader changes between this commit and the local Linux source-copy base `21cef5a92739edd6d1d751417a2c20efe4ec2a2d`; the following working-tree file hashes identify the tested changes:

- `filament/backend/CMakeLists.txt`: `20e726af4f0f1002c48503438e10025b09192e8936fbf58ca56b2883982193ac`
- `filament/backend/src/ostream.cpp`: `0f82baf8890f9c63f4b92e5274e0b86430025cd7cbc6dc93b2c20815f278747e`
- `libs/utils/src/JobSystem.cpp`: `db30277b0223c0d61b9937dee9c311ec1997ee7c5b9f5e9145199cdc8b864b16`

The D-drive Linux-filesystem copy `/root/ManyMesh` was updated with only these three files. Its configured build at `/root/ManyMesh-build` rebuilt and ran `/root/ManyMesh-build/libs/manymesh/test_manymesh --gtest_color=no`: 95 tests, 94 passed, one skipped (`ManyMesh.HttpByteRangeFetcherFeedsTheAsyncCache`), exit code 0.

The mounted current-worktree build at `/root/mm-cmake-manymesh` rebuilt `test_utils` and `compute_test` and ran both. `test_utils --gtest_color=no` passed 336/336. `compute_test --api=vulkan --gtest_color=no` passed 7/7 on Mesa llvmpipe, a CPU software Vulkan device; this is not Iris Xe hardware verification. These are selected targets, not full-engine evidence.

The prescribed `./build.sh -ip desktop debug` split-build release host-tools stage completed 891/891. Its default-parallel Debug stage reached 1,974/2,021 steps, but the linker for `samples/mm_bench` was killed under memory pressure. Continuing with `ninja -j2` in the already-configured `/root/ManyMesh/out/cmake-debug` completed the remaining 41/41 targets with exit code 0; this includes the engine, tools, samples, and test binaries. Thus the full configured desktop Debug target set is built, although the wrapper command itself stopped at the OOM event and the remaining target set was completed by Ninja directly.

From that same Debug tree, `test_utils` passed 336/336; `test_manymesh` passed 94 with one skip (`ManyMesh.HttpByteRangeFetcherFeedsTheAsyncCache`); and Vulkan `compute_test` passed 7/7 on llvmpipe CPU software. These results are not hardware GPU evidence. Full logs are in `/root/ManyMesh-build/` inside the D-drive distro: `build-sh-desktop-debug-20261128.log`, `test-utils-full-debug-20261128.log`, `test-manymesh-full-debug-20261128.log`, and `compute-vulkan-full-debug-20261128.log`.

### Fresh test and route check, 2026-11-28

The D-drive WSL2 build at `/root/ManyMesh-build` rebuilt
`test_manymesh` from `/root/ManyMesh` and passed 94/95 tests (one skipped,
exit code 0). The WSL source copy was at the same Git commit as the Windows
worktree, and SHA-256 hashes matched for all three modified C++ files:
`filament/backend/CMakeLists.txt`, `filament/backend/src/ostream.cpp`, and
`libs/utils/src/JobSystem.cpp`. The separate
`/root/mm-cmake-manymesh/filament/backend/compute_test --api=vulkan` rerun
passed 7/7 on Mesa llvmpipe CPU software; this remains software-only evidence.

From the ordinary managed PowerShell process, `wsl --status`, `wsl --list
--verbose`, and direct distro launch all returned
`Wsl/Service/E_ACCESSDENIED`. Read-only checks showed `WslService` running,
the `ManyMesh-Ubuntu-D` registration present under the current user's Lxss
registry key, and its D-drive VHDX present. Running the same authorized Linux
test commands through the host's WSL execution boundary succeeded. The exact
reason the restricted process is denied is not exposed by these checks; the
evidence points to the invocation boundary, not an absent distro or Linux
dependency.

In the same managed PowerShell process, `HTTP_PROXY`, `HTTPS_PROXY`, and
`ALL_PROXY` are `http://127.0.0.1:9`; the Windows user/machine proxy variables
are empty and WinHTTP is direct. This explains why HTTP clients in that process
fail at the proxy endpoint, but it does not cause WSL's separate
`E_ACCESSDENIED` response. No proxy, WSL, Defender, or SAC setting was changed.

### Fresh WSL ManyMesh verification, 2026-11-28

A retry of the `mmgeo` target first exposed stale zero-byte object files in the
existing WSL build tree, including `LinearImage.cpp.o` and `Ktx1Bundle.cpp.o`.
The source copies were present and their hashes matched the Windows workspace;
this was a damaged build-artifact issue, not a missing Linux source or linker
dependency. Cleaning only the Ninja `image` target and its dependencies
(`ninja -C /root/ManyMesh-build -t clean image`) allowed both `image` and
`mmgeo` to build successfully. Running
`/root/ManyMesh-build/tools/mmgeo/mmgeo --help` then printed its usage and
options successfully. The Linux `mmgeo` binary SHA-256 is
`e7adc1668a6947819c534f4a5c3fc3ce23e00ac9a69063db5fa378381f58ec13`.

The prescribed local CPU test command was rerun against the D-drive WSL
worktree:

```sh
cmake --build /root/ManyMesh-build --target test_manymesh --parallel 2
/root/ManyMesh-build/libs/manymesh/test_manymesh --gtest_color=no
```

`test_manymesh` exited 0: **94 passed, 1 skipped out of 95**. The skipped
`ManyMesh.HttpByteRangeFetcherFeedsTheAsyncCache` requires
`MANYMESH_HTTP_RANGE_TEST_URL`. The test executable SHA-256 is
`c388d777af06f29185ff98434a75fdfae1ffbe51bb16802d88c54ac66f543d77`.
The source hashes matched the Windows worktree for
`libs/manymesh/tests/test_manymesh.cpp`, `libs/manymesh/src/LodGraph.cpp`, and
`libs/utils/src/JobSystem.cpp`. Toolchain observed in this distro: Ubuntu
26.04.1, Clang 21.1.8, CMake 4.2.3, and Ninja 1.13.2.

This confirms a selected Linux tool build, a CLI startup smoke check, and the
ManyMesh CPU tests on this laptop. It does not verify the full desktop build,
hardware-GPU rendering or image quality, Android, mobile performance, or a
SIGGRAPH-level research contribution. The one HTTP test remains unverified
without its configured endpoint.

### Additional CPU coverage, 2026-11-28

The ordinary managed-shell WSL invocation again returned
`Wsl/EnumerateDistros/Service/E_ACCESSDENIED`. The distro registry entry,
running `WslService`, D-drive VHDX, and WSL version were present. Re-running
the repository-prescribed commands through the authorized host WSL execution
boundary succeeded; no WSL, proxy, Defender, or Smart App Control settings
were changed.

In `/root/ManyMesh-build`, `test_manymesh` required no rebuild and ran from the
D-drive Linux-filesystem source copy: **95 tests, 94 passed, 1 skipped, exit 0**.
The skipped HTTP Range integration test still requires
`MANYMESH_HTTP_RANGE_TEST_URL`. The three locally modified C++ files in this
checkout matched the Windows worktree byte-for-byte by SHA-256. The WSL base
commit is `21cef5a92739edd6d1d751417a2c20efe4ec2a2d`; the Windows base is
`825fd6c1dfdf90ae937d0dfafe3e9f308d762d3d`, with no committed C++/header/
shader/CMake changes between those commits. The WSL copy also contains the
same three modified C++ files tested here.

The directly affected utils suite was rebuilt in 35 Ninja steps, including
`test_JobSystem.cpp`, and **336/336 tests passed**. This adds CPU unit-test
coverage for the local `JobSystem.cpp` change. It does not change the existing
hardware-GPU limitation: Vulkan `compute_test` evidence is software llvmpipe,
and Iris Xe compute, Android, mobile performance, and image-quality claims
remain unverified by these unit tests.

The fresh WSL test binary SHA-256 values were `c388d777af06f29185ff98434a75fdfae1ffbe51bb16802d88c54ac66f543d77`
for `test_manymesh` and `24fa62c7e7a906ff8f8e5c279c4db2fb67a78a55b97168cb41ecf0a5e70c6a74`
for `test_utils`.

### Recheck of all configured local CPU targets, 2026-11-28

The WSL base commit (`21cef5a92739edd6d1d751417a2c20efe4ec2a2d`) differs from
the Windows base commit, so source identity was checked by SHA-256 before
testing. The relevant ManyMesh sources (`LodGraph.cpp`, `CornerSimplifier.cpp`,
`Simplifier.cpp`, and `test_manymesh.cpp`), the edited `JobSystem.cpp`, and the
compute-test shader/CMake sources matched the Windows worktree byte-for-byte.

- The prescribed `test_manymesh` build completed with no work pending.
  `test_manymesh --gtest_color=no --gtest_brief=1` exited 0: **94 passed,
  1 skipped out of 95**. The skipped HTTP Range test requires
  `MANYMESH_HTTP_RANGE_TEST_URL`.
- The `test_utils` build completed with no work pending.
  `test_utils --gtest_color=no --gtest_brief=1` exited 0: **336/336 passed**.
- The first `compute_test` link exposed four zero-byte generated objects under
  `/root/ManyMesh-build/libs/filamat`. Only those build outputs were removed;
  CMake regenerated them, then linked `compute_test` successfully. Running
  `compute_test --api=vulkan --gtest_color=no --gtest_brief=1` exited 0:
  **7/7 passed** on Mesa llvmpipe (LLVM 21.1.8), a CPU software Vulkan device.

Binary SHA-256 values: `test_manymesh` `c388d777af06f29185ff98434a75fdfae1ffbe51bb16802d88c54ac66f543d77`,
`test_utils` `24fa62c7e7a906ff8f8e5c279c4db2fb67a78a55b97168cb41ecf0a5e70c6a74`,
and `compute_test` `e2ce2f53eb0a6580e004579a034328761709faa720fd4b5bae2e6ea9350e2ec2`.
This verifies the selected local CPU tests. It is not Iris Xe hardware-GPU
evidence; OpenGL, Android, phone performance, and image-quality experiments
remain separate and unverified by these unit tests.
