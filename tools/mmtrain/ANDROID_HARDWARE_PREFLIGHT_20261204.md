# Android hardware validation preflight (2026-12-04)

## Result

The required phone-validation toolchain is not installed on this workstation.
No Android performance result is reported, and no software-rendered or emulator
timing is substituted for a hardware-phone measurement.

## Read-only checks

PowerShell checks for `adb`, `fastboot`, `emulator`, and `sdkmanager` returned
no commands. `ANDROID_HOME`, `ANDROID_SDK_ROOT`, and `ANDROID_NDK_ROOT` were
not defined. The `ManyMesh-Ubuntu-D` WSL distro likewise had no `adb` or
`fastboot`, and no Android SDK directory was visible under the mounted Windows
user profiles.

The remote repository was also checked with `git ls-remote --heads origin` and
contains only `refs/heads/main`.

## Decision and limits

Keep the mobile claim **not measured**. Installing Android Studio/SDK/NDK is
deferred until a physical test phone and a storage budget are available; this
preflight intentionally installs nothing and does not enlarge the D-drive WSL
image. Once available, the required gate is a Filament Android harness on the
physical device with a fixed camera path, complete frame-time breakdown, and
MSAA/SMAA/dynamic-resolution baselines.

## Device contract for the first real-phone run

An ordinary existing Android phone is sufficient; a flagship and CUDA are not
required. The minimum useful device is:

- Android 10 or newer, with an ARM64 (`arm64-v8a`) ABI;
- Vulkan 1.1 preferred, with GLES 3.1 accepted as a secondary backend;
- 4 GB RAM or more and USB debugging enabled;
- a stable USB connection through `adb`; GPU timestamp queries are preferred
  but not mandatory.

The harness will use the existing Filament Android sample path and will load
the same fixed Monkey/Dragon assets and camera trace on every run. It will
record device/build identity, backend, resolution, MSAA/SMAA mode, dynamic
resolution state, warm-up frames, CPU frame time, GPU time when available,
draws, triangles, peak memory, and thermal throttling observations. Screenshots
and per-frame CSV data will be pulled with `adb`.

The first phone result is a hardware baseline only. It must compare stock
meshoptimizer, current ManyMesh, MSAA, SMAA, and dynamic resolution under the
same complete-frame budget before it can support any mobile-performance claim.
Emulator, llvmpipe, and desktop Iris Xe timings cannot substitute for this
measurement.
