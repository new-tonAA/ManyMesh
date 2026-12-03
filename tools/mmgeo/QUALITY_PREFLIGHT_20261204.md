# Software quality preflight for the selector pilot

This receipt supplies a first rendered-quality sample for the selector work.
It is **not** a performance result: the renderer used Vulkan llvmpipe in WSL,
reported no GPU timestamps, and no hardware/mobile conclusion follows.

## Frozen comparison

- Reference: `oracle_reference.ply` from the saved pirate-g8 development graph.
- Candidate: the stored 2,756-triangle `selected.ply` cut.
- Camera: eye `(0, 0, 3)`, target `(0, 0, 0)`.
- Resolution: 256x256, one view, no shadows, fixed timestep.
- Coverage threshold for silhouette XOR: RGB value greater than 0.01.

## Result

The candidate scored **35.0776 dB PSNR**, **0.988986 SSIM**, and **0.2945%
silhouette XOR** against the reference. The mean absolute RGB error was
0.001769. These numbers are a single software-rendered development view; they
are not a selector win, a held-out result, or a mobile measurement.

The run used Mesa llvmpipe 26.0.8-1ubuntu0.3 (Vulkan, LLVM 21.1.8). `mm_bench`
reported no GPU samples, so frame time is intentionally absent from this
receipt.

## Reproduction

```sh
/root/ManyMesh-build/samples/mm_bench --headless --window-size 256x256 \
  --fixed-timestep 0.0166667 --out reference.png \
  --eye 0,0,3 --target 0,0,0 --warmup 0 --measure 1 --views 1 \
  --no-shadows --assets-path /root/ManyMesh/assets oracle_reference.ply

/root/ManyMesh-build/samples/mm_bench --headless --window-size 256x256 \
  --fixed-timestep 0.0166667 --out selected.png \
  --eye 0,0,3 --target 0,0,0 --warmup 0 --measure 1 --views 1 \
  --no-shadows --assets-path /root/ManyMesh/assets selected.ply
```

| Artifact | SHA-256 |
|---|---|
| Reference mesh | `70ee64a6723ed1ee838cd80b6d6a7a69d7cb2de9cc40bbe903706842165091e2` |
| Candidate mesh | `b33a50f67d0413b7cbd72ab3491545d28111a609b8a3742d709c663f37344c8c` |
| Reference PNG | `9d21d9ad4e4e18558cefac0b1c8654999e59db93d09a2df7e1ffbf956b080fd2` |
| Candidate PNG | `d7454d3ce0887a7f1543f8fb3d20e085a9fa2c81d3952eb8d6a0cdc70d2265e4` |

