# Local workstation verification — 2026-12-04

This receipt records the latest successful WSL rerun. The distro
`ManyMesh-Ubuntu-D` is registered on the D drive and launches when the command
is allowed outside the Codex Windows command sandbox. The ordinary sandbox
still returns `Wsl/Service/E_ACCESSDENIED`; restarting `WslService` itself is
also denied by the host policy. No distro re-registration, security-policy
change, or disk expansion was used.

## ManyMesh CPU tests

The current checkout was rerun on 2026-12-05 after additional tests had been
added to the suite. With no URL configured, the prescribed command reported
**99 passed, 1 skipped, 0 failed** out of 100 tests; the only skip remains the
optional HTTP Range transport case. This is the authoritative current-count
receipt for the working tree.

The fixture result below is retained as a historical transport check for the
then-current 98-test suite.

Command, run inside the D-drive-backed distro:

```sh
cmake --build /root/ManyMesh-build --target test_manymesh --parallel 2
/root/ManyMesh-build/libs/manymesh/test_manymesh --gtest_color=no
```

Default result without a URL: **97 passed, 1 skipped, 0 failed** out of 98
tests; the skip is the optional HTTP range transport test. The test binary
SHA-256 is
`3796d51590538168b5954864d9298cd7fc45cd0b14776576e63dbb7cadab8439`.

The opt-in transport test was then run with the repository's small standard-
library Range fixture (the Python `http.server` default returns 200 and is not
sufficient):

```sh
python3 /mnt/e/ManyMesh/tools/mmtrain/range_server.py --directory /tmp --port 8765 \
  >/tmp/manymesh-range-server.log 2>&1 & server=$!
export MANYMESH_HTTP_RANGE_TEST_URL=http://127.0.0.1:8765/manymesh_http_test_graph.mmb
/root/ManyMesh-build/libs/manymesh/test_manymesh --gtest_color=no
kill "$server"
```

Result with the fixture: **98 passed, 0 skipped, 0 failed**. The fixture
script SHA-256 is
`35a0164aa9780dab4f3349aa3c910a847c1077ca35d98d8526c18508574729cc`.

## Filament compute test

The current checkout was rerun on 2026-12-05. OpenGL reported **6 passed,
1 skipped, 0 failed**; Vulkan reported **7 passed, 0 skipped, 0 failed**.
Both selected Mesa llvmpipe (`LLVM 21.1.8`) and therefore remain software
renderer correctness checks rather than hardware-GPU evidence.

Command:

```sh
/root/ManyMesh-build/filament/backend/compute_test --api=opengl --gtest_color=no
/root/ManyMesh-build/filament/backend/compute_test --api=vulkan --gtest_color=no
```

OpenGL result: **6 passed, 1 skipped, 0 failed** out of 7 tests. The skipped
test is the Vulkan-only compute-to-graphics barrier check. Vulkan result:
**7/7 passed**. Both runs used Mesa llvmpipe (`LLVM 21.1.8`), therefore they
are Linux software-renderer evidence, not hardware-GPU evidence. The exact
compute binary SHA-256 is
`30d2ce0d5d2429e859d99ba915807d4268d985690b9445c565bc23ce9995907a`.

## Space guard

The latest WSL check reports approximately 22 GiB for
`/root/ManyMesh-build` and 3.1 MiB for `/root/.cache`. `/root/ManyMesh` is the
Windows `E:\ManyMesh` source mounted into WSL, so its `du` value is not counted
as Linux virtual-disk usage. The distro VHDX remains exactly 90,502,594,560
bytes (84.29 GiB). No CUDA, Android SDK, or new dependency was installed for
this verification.

This receipt verifies the local CPU/software test path only. It does not turn
the Iris Xe quality-cost negative control into a mobile result, and it does not
establish a SIGGRAPH-ready algorithm.
