# Local workstation verification — 2026-12-04

This receipt records the first successful WSL rerun after the Windows host
returned `E_ACCESSDENIED` for `wsl -l -v` and `wsl --shutdown`. The distro
`ManyMesh-Ubuntu-D` was still registered and stopped; after the controlled
service-access retry it could be invoked again. Restarting `WSLService`
itself remains denied by the host policy, so this is a command-level recovery,
not a claim that the Windows service ACL was repaired.

## ManyMesh CPU tests

Command, run inside the D-drive-backed distro:

```sh
cmake --build /root/ManyMesh-build --target test_manymesh --parallel 2
/root/ManyMesh-build/libs/manymesh/test_manymesh --gtest_color=no
```

Result: **94 passed, 1 skipped, 0 failed** out of 95 tests. The skip is the
optional HTTP range transport test because `MANYMESH_HTTP_RANGE_TEST_URL` was
not set. The test binary SHA-256 is
`dc711127544d749ce8a2d15bdf4a271c96ad66e1b3d58e6f4f3fa60eb4afefc4`.

## Filament compute test

Command:

```sh
/root/ManyMesh/out/cmake-debug/filament/backend/compute_test --gtest_color=no
```

Default OpenGL result: **6 passed, 1 skipped, 0 failed** out of 7 tests. The
skipped test is the Vulkan-only compute-to-graphics barrier check. With
`--api=vulkan`, the same binary passed **7/7**. Both runs used Mesa llvmpipe
(`LLVM 21.1.8`), therefore they are Linux software-renderer evidence, not
hardware-GPU evidence. The binary SHA-256 is
`5c441789038ecb93c1fd8010c5201745764ce362a93d421bd5087fdbcc404e35`.

## Space guard

The current Linux filesystem usage is approximately 17 GiB for the source,
20 GiB for `/root/ManyMesh-build`, and 255 MiB for `/root/.cache`. No CUDA,
Android SDK, or new dependency was installed for this verification.

This receipt verifies the local CPU/software test path only. It does not turn
the Iris Xe quality-cost negative control into a mobile result, and it does not
establish a SIGGRAPH-ready algorithm.
