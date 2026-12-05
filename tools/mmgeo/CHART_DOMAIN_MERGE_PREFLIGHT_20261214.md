# Chart-domain merge preflight (2026-12-14)

## Decision

**Closed.** Allowing disconnected chart components to share simplification
domains did recover part of the current ManyMesh deficit, but neither a
distance closure nor a bounded nearest-neighbor pairing reached the matched
meshoptimizer quality floor. The result also did not reduce GPU cost. This is a
negative hierarchy-construction preflight, not a SIGGRAPH method.

## Question and controls

The existing `splitCharts=0` control recovers quality by allowing all imported
components into the same meshlet construction, but it is a coarse binary
switch. The tested research prototype retained material/submesh boundaries and
formed chart domains using spatial proximity:

1. **Distance closure:** union every same-material/submesh chart pair with a
   vertex distance <= 0.02 world units (the armchair extent diagonal is about
   1.97, so this is approximately 1% of the object scale).
2. **Mutual-nearest pairing:** with a 0.05-unit limit, merge only pairs that
   are each other's closest eligible chart. This caps every merge domain at two
   charts and avoids a transitive closure.

Both were compared at the frozen 1,337-face armchair cut. The existing
attribute/corner objective and a pure meshoptimizer objective on the fully
unsplit hierarchy were included as diagnostics.

## Hardware result

Three fixed eyes, 256x256, 4x MSAA, 16 frames, three batches, Intel Iris Xe /
D3D12. Metrics are measured against the original fair-normal source.

| candidate | graph | PSNR (dB) | SSIM | LDR-FLIP | silhouette XOR | GPU p50 (ms) |
|---|---:|---:|---:|---:|---:|---:|
| meshoptimizer control | n/a | 39.145732 | 0.9969118 | 0.0078751 | 0.0005391 | 0.125990 |
| distance closure, 0.02 | 95 nodes / 5 roots | 35.835428 | 0.9937254 | 0.0134815 | 0.0011292 | 0.131589 |
| mutual-nearest, 0.05 | 133 nodes / 17 roots | 32.762199 | 0.9898809 | 0.0129153 | 0.0028076 | 0.129245 |
| fully unsplit, meshoptimizer objective | 63 nodes / 3 roots | 36.270957 | 0.9938416 | 0.0100554 | 0.0016937 | 0.130182 |

The distance closure was the best new arm but remained **3.3103 dB** below
meshoptimizer (0.131589 ms versus 0.125990 ms GPU p50). The bounded pairing was
**6.3835 dB** below (0.129245 ms versus 0.127344 ms in its paired capture).
Replacing the attribute/corner objective with pure meshoptimizer QEM on the
fully unsplit hierarchy did not recover the gap; it was **2.8748 dB** below
(0.130182 ms versus 0.126953 ms). None passed the declared quality floor, so
no confirmation assets were scored.

## Reproduction artifacts

The generated outputs are ignored. SHA-256 values:

| artifact | SHA-256 |
|---|---|
| distance graph JSON | `6c496d2975b65ed4f8501af2d6b69dcbc8ee92ce0afda72c7f8fdb5d42224f0a` |
| distance fair PLY | `8b37f4b5f35766e1a67ef00f6e26f957dabc2f45bdbd344a3c1b53cc61e43b42` |
| distance receipt | `6b39d8d7201207574c8b54ebd6bbb04247a4f83edfa05ced6b4d74d107dec1d7` |
| mutual graph JSON | `a7c798b607deedf153485fc139ec2068bdd05af0dda4d649c1298735c8dce546` |
| mutual fair PLY | `502580da384fbd0394adad5a0160f08cf94e6a5b96cac04f244a0f044c39f0fa` |
| mutual receipt | `5e0fc094e02a6dc998f7739f1c49aaf708b86db36c3608d52694a51440db9a74` |
| pure-QEM graph JSON | `205d9a7e62a7993573d5699660991b30e51055ab8ed75150ff2bb97a9ed2e6f0` |
| pure-QEM fair PLY | `063d0cb1461b34d1421b62ca43fe45ddceeb5104e4d8f77ad69716a80fc9d8d9` |
| pure-QEM receipt | `3f8651ee27fc97a0ff32db972813e6257bbc0701202cf5a555c89f955e5e8dd1` |

The active line remains the quality-floor controller over a strong fixed
hierarchy; this prototype does not justify a public format/API change.
