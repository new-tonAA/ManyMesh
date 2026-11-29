# Filament FSR1 adjoint on a boundary-locked ManyMesh DAG cut

Status: **directional-estimator gate passed; no geometry optimizer or quality result.**

The predeclared midpoint estimator was tested on the 5,290-face, 29-node,
50%-retention cut of the existing MMLG v7 graph for Thingi10K train asset
84736. Of 2,645 cut vertices, all 1,109 inter-cluster boundary vertices were
locked; 1,536 interior vertices were eligible to move. The geometry preflight
selected 32 of 64 directions using only boundary, topology, and face-normal
constraints, before rendering or inspecting image losses.

For each direction, positive and negative meshes were rendered in Filament at
the 12 frozen camera poses. Midpoint CPU FSR1 gradients were projected onto
the captured 320x180 postprocess-input secants and compared with actual
640x360 Filament FSR1 loss finite differences against the paired full-source
4x-MSAA reference.

| Gate | Result | Required | Outcome |
| --- | ---: | ---: | --- |
| CPU FSR mean RGB RMSE at base | 0.004009 | <= 0.015 | pass |
| CPU FSR maximum view RMSE | 0.004945 | <= 0.030 | pass |
| CPU FSR mean Pearson correlation | 0.998989 | >= 0.990 | pass |
| Midpoint directional Spearman rho | 0.9945 | >= 0.50 | pass |
| 2,000-resample direction-bootstrap 95% lower bound | 0.9749 | > 0 | pass |
| Direction sign agreement | 100% (32/32) | >= 70% | pass |

An independent audit passed for all 1,572 captured PNGs and camera manifests.
It also checked all 64 perturbed OBJ files: every locked coordinate is exactly
unchanged and every face index is identical to the base cut. There were no
missing frames or camera mismatches. The score receipt pins the source revision,
MMLG hash, cut/reference geometry hashes, locked-mask hash, direction hash,
protocol hash, runner hash, and local `mm_bench` binary hash.
The 128 perturbed-geometry Filament capture commands summed to 243.63 seconds;
this excludes CPU gradient work, base renders, and total process wall time.

During an earlier geometry-only preflight attempt, one perturbation failed the
0.20 normal floor after OBJ serialization. It produced only base reference/cut
captures and no perturbed render or candidate score. That attempt is preserved
under `../../out/fsr1-dag-interior-adjoint-20261128/render/` and excluded. The
protocol now performs the eligibility bisection on the exact serialized OBJ
coordinates; the scored run is under `render_v2/`.

This is a one-asset, one-cut derivative check on Vulkan llvmpipe. It verifies
the estimator under a real DAG boundary mask, but it does not test shared
positions across multiple hierarchy levels, optimize a mesh, compare image
quality with QEM or meshoptimizer, or measure mobile/hardware performance.
The next gate must build a legal multi-cut optimizer and compare it at equal
face budgets against raw and fitted QEM and meshoptimizer controls on held-out
views. This result alone supports no novelty or SIGGRAPH claim.

See the [frozen protocol](FILAMENT_FSR1_DAG_INTERIOR_ADJOINT_PROTOCOL_20261128.md),
[geometry preflight](filament_fsr1_dag_interior_adjoint_20261128.json),
[score receipt](filament_fsr1_dag_interior_adjoint_20261128_RESULT.json),
[image/camera/topology audit](filament_fsr1_dag_interior_adjoint_20261128_IMAGES.json),
[preflight runner](preflight_fsr1_dag_interior_directions.py),
[capture/score runner](probe_filament_fsr1_dag_interior_adjoint.py), and
[independent audit](audit_filament_fsr1_dag_interior_adjoint.py). The original
MMLG and fitted-control study is the
[multi-cut report](CLUSTER_DAG_MULTICUT_PROJECTIVE_FIT_20261127.md).
