# Archived node quotas explain part of the remaining cut gap

On the **16 of 21** development models with verified source ownership and
exact per-node face counts, imposing the archived ManyMesh quotas on the same
seam-locked QEM solver cost **0.983 dB PSNR** [0.549, 1.425] and raised mean
LDR-FLIP by **0.000062** [0.000035, 0.000091]. The frozen rule leaves the full
cohort decision unresolved because five models were ineligible.

QEM with the same seams and the same face count in every node still
improved upon the archived ManyMesh cut by **5.489 dB** [4.557, 6.547] and
reduced mean LDR-FLIP by **0.000607** [0.000491, 0.000731]. Both directions
held on all 16 eligible models. The 5.489 dB contrast still includes the
effects of intermediate hierarchy construction, local collapse and placement
policy, and possible attribute constraints. The direct control first needs
parity with the strong meshoptimizer baseline.

## Results

Same original source, exact total face counts, 24 view-distance pairs per
model, and 640×360 full-resolution 4× MSAA on Iris Xe through WSLg D3D12.
Means and percentile 95% intervals weight the 12 eligible source groups
equally after averaging views and models. This is a reused development
subset. The meshoptimizer and archived QEM arms match total faces.

| Arm | PSNR (dB) ↑ | SSIM ↑ | LDR-FLIP ↓ | Silhouette XOR (% pixels) ↓ |
|---|---:|---:|---:|---:|
| Archived ManyMesh | 50.934 | 0.996501 | 0.001405 | 0.1340 |
| Archived QEM | 55.748 | 0.998309 | 0.000981 | 0.0837 |
| Archived meshoptimizer | 58.795 | 0.999012 | 0.000741 | 0.0513 |
| Seam-locked QEM with global allocation | 57.405 | 0.998777 | 0.000737 | 0.0670 |
| Seam-locked QEM with ManyMesh quotas | 56.422 | 0.998588 | 0.000799 | 0.0744 |

Global allocation led quota QEM on 15/16 models for PSNR and 14/16 for
LDR-FLIP. The two arms assigned a different owner to the equivalent of
86–1,276 faces in the budget vector (median 277, half the absolute difference
of the node counts). Quota QEM trailed meshoptimizer by 2.373 dB
[1.509, 3.179]; the paired FLIP interval against meshoptimizer crossed zero.

At 100,000 surface samples per direction, the source-group mean bidirectional
p95 sample distance was 0.007328 for global allocation and 0.007354 for
archived quotas, in normalized source units. The mean absolute normal dot
was 0.989761 and 0.989322, respectively. Median Python solver time on the
eligible subset was 7.22 s and 6.91 s. These are offline timings from the
geometry preparation run and exclude image capture.

## Eligibility and audit

- The existing Linux binary produced different cuts on both replayed
  examples. Reconstruction from the archived interfaces verified a unique
  static source ownership and exact `baseTri` agreement for 19 models.
  SchoolChair and Megaphone had a closed region without a unique unchanged
  source face witness.
- In the initial per-node audit, 16 of the 19 mapped source meshes had a
  vertex with disjoint incident fans inside one cut patch. The clarified
  protocol audited cut-open corners and kept the assembled welded topology
  audit and exact seam owner sets. All 19 global QEM controls then replayed
  byte-for-byte against BC-1.
- Three quota runs exhausted legal collapses above the exact target.
  Iceplant node 304 retained 38 faces for 36, Sofa nodes 77, 89 and 95
  each retained 14 for 12, and Bronze Shark node 171 retained 22 for 20.
  These are failures of the tested QEM sequence to meet the archived quotas.
  They were excluded before scoring.
- The 16 admitted models match all 683 selected node quotas. The 32 new
  renders supplied 384 images. The independent audit checked both arms'
  image hashes, GPU logs and camera files, reproduced every paired PSNR
  score to 1.43e-14 dB, and reproduced the primary interval.

## Decision

Keep the observed quota effect as a partial explanation. A follow-up geometry
check found that 94.74% of unique ManyMesh output positions lie within one
float32 epsilon of a source vertex in normalized units. Seam-locked QEM
with the same quotas yielded 58.46%, with a lower fraction on every asset.
The percentages weight eligible source groups equally. This measures output
coordinates. Intermediate ancestry and the quality effect of placement
remain unresolved.

The next controlled intervention restricts the same QEM solver to the two
current endpoint positions for each collapse. It uses the same fixed seams
and node quotas. The outcome tests whether excluding midpoints and QEM
optima materially reduces quality or makes those quotas unattainable.
Equal frame time, mobile performance, mixed-level DAG transitions and
independent assets remain separate gates.

## Artifacts

- [Frozen protocol](BASE_CUT_BC2_PROTOCOL_20261202.md)
- [Cross-build replay check](base_cut_bc2_cross_build_replay_20261202.json)
- [Source ownership](base_cut_bc2_ownership_20261202.json)
- [Initial topology preflight](base_cut_bc2_initial_geometry_20261202.json)
- [Final per-node counts and eligibility](base_cut_bc2_geometry_20261202.json)
- [Per-view images and metrics receipt](base_cut_bc2_scores_20261202.json)
- [Independent capture and PSNR audit](base_cut_bc2_scores_AUDIT_20261202.json)
- [Source vertex position reuse](base_cut_bc2_placement_20261202.json)
