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
