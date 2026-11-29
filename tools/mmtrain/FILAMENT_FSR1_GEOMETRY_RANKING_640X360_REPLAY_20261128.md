# Filament FSR1 geometry-ranking replay: 640x360

Status: **the preregistered operator-interaction screen reproduced on a newly
hash-pinned local binary; the proposed optimization method remains untested.**

## Reproduction

The frozen 21-model development cohort, 16 source-family groups, exact-face
geometry exports, camera paths, reference, and 640x360 quality protocol from
the [original follow-up](FILAMENT_FSR1_GEOMETRY_RANKING_640X360_RESULT_20261128.md)
were replayed on 2026-11-28. The run completed 21 assets, 294 renderer runs,
and 3,528 images. All 294 camera manifests matched the original capture.
The four full-resolution MSAA arms were byte-identical to the earlier capture
(2,016/2,016 images); 905/1,512 half-resolution FSR1 images were byte-identical.
The remaining FSR image differences were small in aggregate metrics, but this
is not a bitwise-identical FSR replay.

The new receipt pins benchmark SHA-256
`618fc2d11180b3faef5673c2e941f2a26a94d23bbb20a94e7215f8eb51812c44`, source
revision `825fd6c1dfdf90ae937d0dfafe3e9f308d762d3d`, the runner hash, and SHA-256
for `samples/mm_bench.cpp`, `filament/src/fsr.cpp`, and all files in the FSR
material directory. The earlier receipt did not record relevant source hashes
and used a different benchmark binary. Therefore the new result is a fresh
source-recorded replay, not an assertion that the old executable was reproduced.

## Results

| ManyMesh minus control | FSR PSNR (dB) | PSNR operator interaction (dB) | FSR LDR-FLIP | LDR-FLIP interaction |
| --- | ---: | ---: | ---: | ---: |
| QEM | +0.0020 [-0.0126, +0.0155] | +4.0140 [+2.9980, +4.9983] | -0.000101 [-0.000136, -0.000070] | -0.000401 [-0.000549, -0.000247] |
| meshoptimizer | -0.0048 [-0.0206, +0.0088] | +6.8676 [+5.6012, +8.1633] | -0.000090 [-0.000113, -0.000066] | -0.000649 [-0.000794, -0.000501] |

Intervals are 95% percentile bootstrap intervals over the 16 source groups.
Positive PSNR and negative FLIP favor ManyMesh. The new interaction estimates
and intervals reproduce the original frozen gate; full-resolution MSAA and
half-resolution MSAA plus EASU/RCAS still change the relative PSNR ranking.
Under FSR, ManyMesh remains near-tied with both controls on PSNR, has lower
FLIP, and has lower SSIM against both. This is an operator-dependent ranking
interaction, not an overall image-quality win or an optimized geometry result.

## Limits and next decision

The run used Vulkan llvmpipe in WSL and reused development assets. It measures
image quality only, not GPU timing, equal-frame-time quality, hardware behavior,
mobile performance, human preference, or generalization. It does not validate a
differentiable EASU/RCAS implementation or any learned/fitted method. The next
gate remains an independently checked CPU differentiable FSR forward/gradient
path against Filament outputs and finite differences. Do not start candidate
geometry fitting until that gate and the deployment-matched single-cut controls
are frozen and pass.

## Artifacts

- Machine-readable receipt: [`filament_fsr1_quality_640x360_replay_20261128.json`](filament_fsr1_quality_640x360_replay_20261128.json)
- Runner: [`run_filament_fsr1_quality_screen_640x360.py`](run_filament_fsr1_quality_screen_640x360.py)
- Raw images and logs: `out/filament-fsr1-quality-640x360-replay-20261128/`
- Reproduction command:

  ```sh
  /root/ManyMesh-build/projective-rgb-venv/bin/python \
    /mnt/e/ManyMesh/tools/mmtrain/run_filament_fsr1_quality_screen_640x360.py \
    --data-root /mnt/e/ManyMesh \
    --manifest /mnt/e/ManyMesh/tools/mmtrain/polyhaven_quality_cohort_20261124.json \
    --bench /root/ManyMesh-build/samples/mm_bench \
    --raw-dir /mnt/e/ManyMesh/out/filament-fsr1-quality-640x360-replay-20261128 \
    --receipt /mnt/e/ManyMesh/tools/mmtrain/filament_fsr1_quality_640x360_replay_20261128.json
  ```
