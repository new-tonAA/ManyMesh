# Static cut seams explain part of the ManyMesh quality deficit

On 21 reused Poly Haven models, fixing the ManyMesh cut's internal seams in
the same global QEM solver cost **1.539 dB PSNR** at equal faces. The
source-group 95% interval was **[1.261, 1.849] dB**. This is an intermediate
result under the [frozen BC-1 rule](BASE_CUT_BC1_PROTOCOL_20261202.md). The
interval lies above the small-effect band and below the 2.1 dB threshold.

The seam-locked QEM control still beat the current ManyMesh cut on **all 21
models** under all four image metrics. Its mean PSNR advantage was **6.159 dB**
[5.113, 7.228], and its mean LDR-FLIP reduction was **0.000631**
[0.000503, 0.000753]. These two contrasts to ManyMesh are descriptive, with
paired source-group intervals. The 6.159 dB remainder includes any effects of
intermediate hierarchy constraints, per-group triangle budgets, error metrics,
placement and solver implementation. The experiment does not identify their
individual contributions.

## Results

Same source geometry, exact per-model face match, 12 views at each of two
distances, full-resolution 4× MSAA at 640×360, and the original mesh as
reference. Capture used the pinned Filament binary on Intel Iris Xe via WSLg
D3D12. All means below first average views per model and models per source
family, then weight each of the 16 source families equally.

| Arm | PSNR (dB) ↑ | SSIM ↑ | LDR-FLIP ↓ | Silhouette XOR (% pixels) ↓ |
|---|---:|---:|---:|---:|
| Archived ManyMesh DAG cut | 51.199 | 0.996658 | 0.001299 | 0.1316 |
| Archived global QEM | 55.233 | 0.998179 | 0.001000 | 0.0879 |
| Archived meshoptimizer | 58.157 | 0.998951 | 0.000741 | 0.0559 |
| Reference QEM, physical borders fixed | 58.897 | 0.999160 | 0.000552 | 0.0511 |
| Reference QEM, physical borders and internal seams fixed | 57.358 | 0.998871 | 0.000669 | 0.0648 |

The two new arms isolate the effect of the static seam contract in one solver.
The locked arm also loses to its unlocked pair on every model for SSIM,
LDR-FLIP and silhouette XOR. Relative to archived meshoptimizer the locked
arm has lower mean PSNR and lower mean FLIP. Both paired intervals cross zero
(PSNR -0.799 dB [-1.537, 0.008], FLIP -0.000072 [-0.000155, 0.000004]).
The archived 4.23 dB benchmark figure used a different aggregation, and the
two global QEM implementations have different quality. Dividing the measured
seam penalty by that archived gap would mix contrasts. Within the new paired
comparison the penalty is approximately 20% of the 7.698 dB gap between the
new unlocked QEM control and archived ManyMesh, in PSNR units.

The secondary geometry diagnostic uses 100,000 samples in each direction.
Across models, mean bidirectional p95 sample distance (source normalized
units) was 0.006703 for unlocked QEM, 0.006712 for locked QEM and 0.008071
for ManyMesh. Mean absolute normal dot was 0.984738, 0.983706 and 0.974509.
These are point sample statistics with a sampling floor.

## Verification and decision

- The archived cut mapping recovered 19,791 internal edges across the 21
  models, with 285 to 2,422 per model. Two near-coincident vertices on
  Ottoman were disambiguated using the hash-verified original OBJ. The
  largest normalized seam coordinate difference was 6.71e-8.
- All 42 new geometry arms passed exact face count, source border, component
  Euler and vertex link tests. The locked arms additionally retained the
  positions and two-face incidence of their protected source edges. All
  archived controls passed the specified boundary and topology audit.
- The score receipt covers 84 new renderer runs and 1,008 new control images.
  The independent audit rehashed the input/output image bytes, reproduced
  the PSNR scores to 1.85e-14 dB and reproduced the main interval.
- This gate establishes partial attribution. The next useful control is to
  hold the source ownership and seams fixed and replay the same QEM solver
  at the exact per-node face quotas of the ManyMesh cut. Compare that with the
  current global locked arm to isolate the cost of distributing triangles
  across the fixed groups. First verify full source face ownership and exact
  feasibility. The 30-model confirmation pool remains reserved.

These results concern static equal-face fidelity on reused development
assets. They do not establish an improved DAG method, topology across
mixed-level transitions, a complete frame time improvement, mobile
performance, or observer preference.

## Artifacts

- [Seam mapping receipt](base_cut_bc1_seams_20261202.json)
- [Geometry and budget receipt](base_cut_bc1_geometry_20261202.json)
- [Sampled surface metrics](base_cut_bc1_surface_20261202.json)
- [Every model and view, with capture hashes](base_cut_bc1_scores_20261202.json)
- [Independent PSNR audit](base_cut_bc1_scores_AUDIT_20261202.json)
