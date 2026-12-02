# Endpoint placement explains part of the matched cut gap

Restricting the BC-2 quota QEM solver to the two collapse endpoints cost
**0.853 dB PSNR** [0.615, 1.100] and increased LDR-FLIP by **0.000094**
[0.000077, 0.000110]. Both directions held on **all 16** development models.
This is an intermediate effect under the frozen 0.5 and 2.75 dB thresholds.
Every model still met every original node quota.

The endpoint-only control retained **4.636 dB** [3.801, 5.540] and
**0.000512** lower LDR-FLIP [0.000408, 0.000625] versus ManyMesh.
It improved all four image metrics on all 16 models. It trailed archived
meshoptimizer by **3.226 dB** [2.302, 4.167] and had **0.000151** higher
LDR-FLIP [0.000086, 0.000213].

## Paired measurements

Same full source mesh, exact total faces, 683 exact ManyMesh node quotas
for the two QEM controls, the same seam locks, 24 fixed view-distance pairs
per model, and 640×360 4× MSAA on Iris Xe under WSLg D3D12. Means weight
12 source groups equally, after averaging across views and assets. The
meshoptimizer control matches the total face count.

| Arm | PSNR (dB) ↑ | SSIM ↑ | LDR-FLIP ↓ | Silhouette XOR (% pixels) ↓ |
|---|---:|---:|---:|---:|
| Archived ManyMesh | 50.934 | 0.996501 | 0.001405 | 0.1340 |
| Archived meshoptimizer | 58.795 | 0.999012 | 0.000741 | 0.0513 |
| Free placement, seam-locked quota QEM | 56.422 | 0.998588 | 0.000799 | 0.0744 |
| Endpoint placement, seam-locked quota QEM | 55.570 | 0.998430 | 0.000893 | 0.0778 |

Endpoint placement increased the group-mean bidirectional p95 sampled
distance from 0.007354 to 0.007438 in normalized source units and reduced
mean absolute normal dot from 0.989322 to 0.988691. These estimates use
100,000 samples per direction. Median endpoint solver time was 9.31 s in
this Python run.

## Verification and decision

- All outputs met the assembled topology, directed cut-open patch
  boundaries, and seam owner checks. The 69,172 output triangles match
  the combined BC-2 face count. Every exported endpoint coordinate occurs
  exactly in the corresponding original source mesh.
- The 32 new Iris Xe renders supplied 384 images. An independent audit
  rehashed the two arms' images, verified the camera files and device
  logs, and reproduced PSNR within 1.43e-14 dB and the paired interval.
- The measured effect concerns restricting the candidate placements, which
  can also change the greedy collapse sequence. It cannot identify how much
  of the actual ManyMesh loss arises from vertex placement. The remaining
  4.636 dB motivates an intervention on collapse ranking or intermediate
  hierarchy construction under the same final seams and quotas.

The cohort is the BC-2 eligible development subset. These measurements do
not establish an improved DAG, a timed runtime improvement, mobile
performance or preference.

## Artifacts

- [Frozen protocol](BASE_CUT_BC3_PROTOCOL_20261202.md)
- [Geometry and quota receipt](base_cut_bc3_geometry_20261202.json)
- [Per-view scores and capture hashes](base_cut_bc3_scores_20261202.json)
- [Independent PSNR and capture audit](base_cut_bc3_scores_AUDIT_20261202.json)
