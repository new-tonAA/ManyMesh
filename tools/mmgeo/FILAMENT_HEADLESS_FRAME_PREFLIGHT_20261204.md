# Native Filament headless frame preflight (2026-12-04)

## Decision

The repository's native `mm_bench --headless` path supplies a complete
Filament frame-timing loop for development: it reports CPU frame time and GPU
frame time after engine submission, rather than only a WebGPU offscreen draw
timestamp. The D-drive WSL environment exposes **Mesa llvmpipe**, however, so
these numbers are plumbing evidence and must not be used as Iris Xe, mobile, or
power evidence.

## Frozen run

- Binary: `/root/ManyMesh-build/samples/mm_bench`.
- Backend: Vulkan, Mesa llvmpipe `26.0.8-1ubuntu0.3` / LLVM 21.1.8.
- Render: headless, 256x256, 4x MSAA, no shadows, auto-framed camera.
- Warmup/measurement: 8 warmup frames, 16 measured frames, 16 fixed captures.
- Inputs: equal-face 1,471-face armchair meshoptimizer and ManyMesh cuts from
  the existing quality frontier.

## Result

| Candidate | CPU median (ms) | GPU median (ms) | GPU p99 (ms) |
|---|---:|---:|---:|
| meshoptimizer | 24.554 | 5.843 | 7.857 |
| ManyMesh | 25.346 | 6.056 | 9.271 |

At this software-renderer preflight, ManyMesh is **3.23% slower in CPU frame
time** and **3.65% slower in GPU frame time**. The existing Iris Xe quality
receipt for these same inputs already shows a 6.55 dB PSNR deficit and worse
SSIM, FLIP, and silhouette error, so this row cannot reopen the quality-cost
gate.

## Reproduction

```sh
/root/ManyMesh-build/samples/mm_bench --headless --api=vulkan \
  --window-size 256x256 --warmup 8 --measure 16 --frames 16 \
  --out /tmp/mmbench.png --no-shadows --msaa 4 --auto-frame <mesh.ply>
```

The run used the same command once for each input. `mm_bench` wrote 16 PNG
captures per input and reported the CPU/GPU frame summary on stdout.

| Artifact | SHA-256 |
|---|---|
| Linux `mm_bench` binary | `4894ce43bffad47ce9ed7ed6c90ba680c0b0d04054ccb7df42c2715c1f57bbaf` |
| meshoptimizer input | `f7473bdd1f8fa13df453d6d090f7b37cd754606c06bb9d37414c29d291eec819` |
| ManyMesh input | `d0262258da89ed3f7cb6897f125a12ed8c2a96ee9a09071611345b99f6039057` |

## Boundary

This verifies that a native Filament complete-frame harness is available in
the WSL build, but it does **not** verify hardware performance: llvmpipe is a
software renderer. The SIGGRAPH gate still requires a physical GPU for desktop
cost evidence and a phone for any mobile claim. No production API, `.mmb`
format, or Windows executable policy was changed.
