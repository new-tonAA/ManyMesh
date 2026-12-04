# Local workstation verification — 2026-12-05

This receipt supersedes the test-count paragraph in the 2026-12-04 receipt.
It records the current `main` checkout at commit
`98eece49c08e1f317a0def8f8cfee7bff065d63f` and the prescribed D-drive WSL2
test path. Windows executables were not launched and no Smart App Control,
Defender, WSL, or proxy setting was changed.

## ManyMesh CPU suite

The target was already built, so CMake reported no work. The prescribed test
binary then ran:

```sh
cmake --build /root/ManyMesh-build --target test_manymesh --parallel 2
/root/ManyMesh-build/libs/manymesh/test_manymesh --gtest_color=no
```

Result: **100 passed, 1 skipped, 0 failed out of 101 tests**. The only skip is
`ManyMesh.HttpByteRangeFetcherFeedsTheAsyncCache`, which requires
`MANYMESH_HTTP_RANGE_TEST_URL`. The test binary SHA-256 is
`f53e52023c2f9dcac65d66eb9561b7719e1df35daeae0bc7770f1ff49276e4f0`.

## Filament utility and compute suites

`/root/ManyMesh-build/libs/utils/test_utils --gtest_color=no` passed
**336/336**. The binary SHA-256 is
`24fa62c7e7a906ff8f8e5c279c4db2fb67a78a55b97168cb41ecf0a5e70c6a74`.

The compute tests selected Mesa llvmpipe (`LLVM 21.1.8`), so they are software
backend correctness checks, not hardware-GPU evidence:

- Vulkan: **7/7 passed**.
- OpenGL: **6 passed, 1 skipped**; the skipped graphics-consumes-compute-output
  case is Vulkan-only.

The compute binary SHA-256 is
`30d2ce0d5d2429e859d99ba915807d4268d985690b9445c565bc23ce9995907a`.

## Boundary of the evidence

This receipt verifies local CPU tests and software compute paths only. It does
not establish a quality–cost Pareto win, a SIGGRAPH-ready algorithm, complete
frame timing, or mobile performance. Iris Xe and Android measurements remain
separate hardware gates.
