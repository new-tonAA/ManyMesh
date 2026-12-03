# WSL access and ManyMesh CPU verification

The Windows `WslService` was running. A routine sandboxed WSL call returned
`Wsl/Service/E_ACCESSDENIED`. The approved WSL invocation on the same host
launched the existing `ManyMesh-Ubuntu-D` instance with kernel
`6.18.58.1-microsoft-standard-WSL2` and reused `/root/ManyMesh-build`.

Ninja reported no work for `test_manymesh`. With the default invocation,
94 tests passed and the HTTP Range integration case skipped because
`MANYMESH_HTTP_RANGE_TEST_URL` was unset. With a temporary WSL loopback HTTP
service supplying `206 Partial Content` responses, **95/95 passed** in
31.738 s. This includes the network-to-cache integration case. The fixture
used an ephemeral port and removed its temporary graph after the run.

The Linux checkout `HEAD` was `21cef5a92739edd6d1d751417a2c20efe4ec2a2d`.
Its checked-in `libs/manymesh` files were unchanged relative to Windows
`48af96d65ec27e9d86c99de6bb925ef968bae4d2`. The binary SHA-256 was
`c388d777af06f29185ff98434a75fdfae1ffbe51bb16802d88c54ac66f543d77`.
The suite log SHA-256 was
`6d7850e12d67b5bbde83750ba23ab634889e2e08cd0a68071d10b95db7dae4d5`.

The existing D-drive virtual disk measured 89,161,465,856 bytes initially,
89,195,020,288 during the runs, and 89,163,563,008 at the final check.
D: had 32,936,128,512 bytes free at the final check. The run reused the
existing distro and build and stored logs and captures under `E:\ManyMesh\out`.

The BC-14 follow-up reproduced the access difference while `WslService`
and `vmcompute` were running. The scoped invocation reused the existing
build and binary. All 95 tests passed again in 33.615 s with the loopback
fixture. The follow-up log SHA-256 is
`0852fd0259cd01d42fb26b1644cb4d89e07468552a357fd7c6f8f87b77d93db1c`.

## Reproduction

Inside the approved `ManyMesh-Ubuntu-D` session, run:

```sh
cmake --build /root/ManyMesh-build --target test_manymesh --parallel 2
python3 /mnt/e/ManyMesh/tools/mmtrain/run_manymesh_cpu_tests.py \
  /root/ManyMesh-build/libs/manymesh/test_manymesh
```

This run verifies the Linux CPU suite, including local HTTP transfer. See
the [compute record](LOCAL_WORKSTATION_VERIFICATION_20261126.md) for the
separate compute results and their hardware limitations.

## Recheck after WSL service recovery

On 2026-12-03, the restricted WSL entry point again returned
`Wsl/Service/E_ACCESSDENIED` even though `WslService` reported `Running`.
The WSL-native `wsl --shutdown` command stopped the existing distributions;
the approved launch then started `ManyMesh-Ubuntu-D` without reinstalling it.
The distro's VHDX was 89,178,243,072 bytes after the run, with 32.49 GiB free
on D: and 8.12 GiB free on E:. No package or CUDA installation was performed.

The bare CPU invocation passed 94 tests and skipped the opt-in HTTP test when
`MANYMESH_HTTP_RANGE_TEST_URL` was unset. The repository fixture wrapper had a
180-second timeout, while the full suite now takes about 183 seconds on this
WSL CPU path. Its timeout is now 600 seconds. With that change and the
temporary loopback `206 Partial Content` server, the complete run passed
**95/95** with exit code 0. The wrapper SHA-256 is
`D347ABCFC01137B9AEDFEA31BC0BF2F5C79A3E52F7301635D7BDEDDD7E0189C0`, and
the rerun log SHA-256 is
`30BC506FDBB5C8A53CD2C655FCB9CEAC7BE44A336FEAE9BD2C039B80BEC6F142`.

The same existing Linux `compute_test` binary passed **7/7** with
`--api=vulkan` on Mesa llvmpipe and **6/7** with the default OpenGL backend.
The OpenGL-only skip is `ComputeTest.graphicsConsumesComputeOutput`, which is
Vulkan-only. The Vulkan binary SHA-256 is
`F8EE03D0AA367375889E79899B31CE583D8AAF20C208B7DD96E8E0E65DBB02B7`.
Both compute runs are CPU llvmpipe evidence, not Iris Xe hardware or mobile
performance evidence.

The build remains the pre-existing `/root/ManyMesh-build` checkout at
`21cef5a92739edd6d1d751417a2c20EFE4EC2A2D`. That checkout has pre-existing
local C++ and documentation edits and is not a clean build of the Windows
worktree's current `main` commit. The results therefore verify the restored
WSL test environment and its existing build, not a clean current-HEAD C++
rebuild. No WSL checkout edits were touched here.

To control D: usage, only the regenerable `/root/.cache/uv` (about 1.6 GiB),
`/root/.cache/ccache` (about 1.9 GiB), and APT archive cache (about 0.5 GiB)
were removed. The VHDX host-level `Optimize-VHD` operation was attempted only
after shutdown but rejected by the host authorization policy, so no security
setting or disk policy was changed.

## Current `main` source recheck

The previous section used an older WSL checkout. To remove that ambiguity, the
existing checkout was first stashed and then detached at current repository
`main` commit `c6d935cf78ad0eda132cfb72eacf337c31f47bbc`. Its tracked C++ files
matched the E-drive worktree. A sparse checkout supplied only the build paths;
the pre-existing WSL edits remain recoverable as `stash@{0}` and were not
discarded. No second build directory was created.

The existing CMake build reconfigured successfully and the forced
`test_manymesh` rebuild completed **48/48** Ninja steps. The resulting binary
SHA-256 is
`DC711127544D749CE8A2D15BDF4A271C96AD66E1B3D58E6F4F3FA60EB4AFEFC4`.
The loopback Range fixture then ran the current binary and passed **95/95**
tests with exit code 0. The current-suite log SHA-256 is
`AB0D4B490B7028140490CDCDC34487F4107563774EE2D8C1D2856829AF9DC559`.

The current `compute_test` was also forced from a clean target. Its rebuild
completed **532/532** steps and produced binary SHA-256
`30D2CE0D5D2429E859D99BA915807D4268D985690B9445C565BC23CE9995907A`.
Vulkan passed **7/7** on Mesa llvmpipe. Default OpenGL passed **6/7**, with
only `ComputeTest.graphicsConsumesComputeOutput` skipped because that case is
Vulkan-only. These are CPU software-renderer checks, not hardware Iris Xe or
mobile performance evidence. The current compute logs are retained outside
Git under `out/wsl-current-main-compute-*.log`.

After the current-main evidence was recorded, `ninja -t clean compute_test`
removed 536 compute target artifacts. The build directory returned from about
22 GiB to about 20 GiB and WSL reported 79 GiB used on its 1-TiB filesystem.
The verified binaries are represented by the hashes and logs above; no second
build directory or package cache was retained.
