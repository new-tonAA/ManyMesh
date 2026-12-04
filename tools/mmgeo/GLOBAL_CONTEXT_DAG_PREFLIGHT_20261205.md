# Global-context DAG preflight (2026-12-05)

## Decision

**Closed as a quality-preserving performance candidate.** Building each DAG
level with a very large parent-group budget did not recover the stock
meshoptimizer frontier. The strict run and a topology-only diagnostic both
produced legal 1,337-face cuts, but they remained about 6 dB below the
same-face control and were slower in the Iris Xe draw pass. This is a negative
preflight, not a claim that every possible hierarchy construction is
impossible.

## Frozen question and inputs

The question was whether global context at *every* DAG level, rather than a
single research-only global root, could preserve the source mesh's quality
while retaining a clustered hierarchy. The source was the existing Poly Haven
`chinese_armchair` development asset, imported through the same Linux `mmgeo`
build used for the other local screens. The control was the independently
normalized 1,337-face meshoptimizer cut from the same source.

Both candidates were scored from the original fair-normal source at three
fixed eyes, 256x256, 4x MSAA, 16 frames and three timing batches on Intel Iris
Xe / D3D12. These are desktop offscreen measurements, not complete-frame or
mobile evidence.

## Results

| Candidate | Graph | PSNR (dB) | SSIM | LDR-FLIP | silhouette XOR | GPU p50 (ms) | vs meshoptimizer GPU |
|---|---:|---:|---:|---:|---:|---:|---:|
| meshoptimizer control | n/a | 39.1457 | 0.996912 | 0.007875 | 0.000539 | 0.12677 | baseline |
| global-context, strict gate | 167 nodes / 11 levels | 32.8249 | 0.990974 | 0.013109 | 0.002569 | 0.13042 | +2.88% |
| global-context, topology-only diagnostic | 170 nodes / 10 levels | 32.9863 | 0.990910 | 0.012528 | 0.002619 | 0.13034 | +2.81% |

The strict candidate therefore differed from the control by -6.3208 dB PSNR,
-0.005938 SSIM, +0.005234 LDR-FLIP and +0.002029 silhouette XOR. The
topology-only diagnostic changed those deltas to -6.1594 dB, -0.006002,
+0.004653 and +0.002080. Its strict topology summary was clean, but relaxing
the geometry/attribute gate did not make the image result competitive.

The `ratio=0.8` and `ratio=0.7` strict runs emitted the same normalized
1,337-face candidate (the same fair PLY hash), so the result is not a hidden
layer-spacing effect. The topology-only run is retained only to separate gate
rejection from the quality deficit; it is not an eligible method arm.

## Reproduction and hashes

Strict construction:

```text
mmgeo geometry.obj --mode dag --levels 8 --ratio 0.8 --dag-group 1000 \
  --tier balanced --target-ratio-cut 0.5 --attribute-qem 1 \
  --corner-seam 1 --quality-gate 1 --dump-format ply --write-dag 1
```

The `ratio=0.7` repeat used the same command with `--levels 10 --ratio 0.7`.
The topology-only diagnostic kept `--quality-gate 1` and added
`--topology-only-gate 1`.

| Artifact | SHA-256 |
|---|---|
| strict graph JSON | `d0ec4ef589393a89205a2d928dbb05271e86efb3dfbf31ba8878a48a0e4a074c` |
| strict graph MMB | `f059797035ecb0f092bb1006f3dca690877bce7ab8deee1f1e6be8874928bfa` |
| strict fair selected PLY | `da5ffbb79669d5347ea31d47197188bfdcc5242a11a56b22fb5f519cf8f93b0e` |
| strict source-relative receipt | `6c6d9f2f101c57cb20c3df12ee0a006bca7e419ab752349af9e99de2cf035435` |
| topology-only graph JSON | `a2ece9bfb35dcfd95a6a838a78c3bbf417df11329498606182649ac606693d25` |
| topology-only fair selected PLY | `9f16aeb5df54bd4f0e4c27517bdf4e62c5cedc88659260a894259acfba4fb100` |
| topology-only source-relative receipt | `c84ce5432869213927779f0bac8b6181b00d5d5a1015220ba85d66c7b8b5e209` |

## Next decision

Do not add a global-context switch to the public algorithm or format. The
remaining active line is still the measured quality-floor controller over a
strong hierarchy; if it cannot produce a repeatable complete-cost win, the
project should be reported as a benchmark/negative-result study rather than a
SIGGRAPH method.
