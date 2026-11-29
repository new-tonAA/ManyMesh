# Cross-asset FSR1 execution amendment

Frozen before any new candidate image capture. This narrows execution of the
[base protocol](FILAMENT_FSR1_CROSS_ASSET_ADJOINT_20261128_PROTOCOL.md) without
changing its asset, cameras, directions, geometry, or derivative thresholds.

Before computing any geometry derivative, compare the CPU FSR1 output of the
freshly captured base 320x180 input against the same-run actual Filament FSR1
base output. Require mean RGB RMSE <= 0.015, maximum per-view RMSE <= 0.030,
and mean Pearson RGB correlation >= 0.990. If any threshold fails, record the
parity failure and stop without computing or interpreting derivative
correlations.

The runner must pin this amendment's SHA-256 alongside the base protocol,
geometry preflight, serialized direction receipt, WSL renderer binary, and
all camera files. The parity images are development diagnostics; they do not
authorize reading held-out geometry-quality metrics.
