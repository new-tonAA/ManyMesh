# Local workstation verification — 2026-12-04

This receipt records the latest successful WSL rerun. The distro
`ManyMesh-Ubuntu-D` is registered on the D drive and launches when the command
is allowed outside the Codex Windows command sandbox. The ordinary sandbox
still returns `Wsl/Service/E_ACCESSDENIED`; restarting `WslService` itself is
also denied by the host policy. No distro re-registration, security-policy
change, or disk expansion was used.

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
/root/ManyMesh-current-build/filament/backend/compute_test --api=opengl --gtest_color=no
/root/ManyMesh-current-build/filament/backend/compute_test --api=vulkan --gtest_color=no
```

OpenGL result: **6 passed, 1 skipped, 0 failed** out of 7 tests. The skipped
test is the Vulkan-only compute-to-graphics barrier check. Vulkan result:
**7/7 passed**. Both runs used Mesa llvmpipe (`LLVM 21.1.8`), therefore they
are Linux software-renderer evidence, not hardware-GPU evidence. The exact
compute binary SHA-256 is
`3065d4e1a20ba8a7a19b89135b4b3de7df7a0baf068af6685962d82d5e6d55bf`.

## Space guard

The current Linux filesystem usage is approximately 17 GiB for the source,
20 GiB for `/root/ManyMesh-build`, and 255 MiB for `/root/.cache`. No CUDA,
Android SDK, or new dependency was installed for this verification.

This receipt verifies the local CPU/software test path only. It does not turn
the Iris Xe quality-cost negative control into a mobile result, and it does not
establish a SIGGRAPH-ready algorithm.
