# FSR1 base OBJ replay result

Status: **fresh raw-base and attribute-preserving identity renders match exactly; two retained base capture sets do not reproduce.** The Poly Haven optimizer evidence must be rerun using paired reference, base, derivative, and candidate captures from one current renderer environment.

## Measurements

The pinned raw OBJ was rendered again with the same `mm_bench` binary, 12-view
orbit, 320x180 input, and 4x MSAA. Only frames 0 to 7 were read. On all three
arms, each fresh raw-base frame was pixel-identical to the zero-displacement,
attribute-preserving OBJ rewrite (8/8 views per arm). The raw-base replay also
matched the retained base capture on all eight views for ManyMesh. On
meshoptimizer and QEM, views 2 to 7 differed from the retained base frames,
with mean RGB RMSE around 0.0019 to 0.0022. The fresh raw-base replay and
identity rewrite were pixel-identical to each other on those same views.

The old captures have valid recorded hashes, but their discrepancy means they
cannot serve as base targets for a new candidate capture until regenerated in
the same paired run. The reason the previous retained frames differ is not
identified. This replay confirms that the attribute-preserving serializer
matches the current raw OBJ renderer input; it does not by itself validate the
old training losses, CPU/Filament parity, or any optimizer.

## Decision

Rebuild the Poly Haven source-reference and all three base-arm captures with
the pinned current renderer in one fresh capture set. Then run attribute-
preserving signed probes, validate base parity and derivative fidelity, and
only then repeat the all-arm training gate. Keep views 8 to 11 and the reserved
asset pool untouched. The previous candidate-loss arithmetic remains correct
for its captured files, but its cross-asset method interpretation is invalid.

## Reproduction artifacts

- [Replay protocol](FILAMENT_FSR1_OBJ_ATTRIBUTE_BASE_REPLAY_PROTOCOL_20261128.md)
- [Replay runner](replay_fsr1_obj_attribute_base.py)
- [Machine receipt](filament_fsr1_obj_attribute_base_replay_20261128.json)
- [Original attribute audit](FILAMENT_FSR1_OBJ_ATTRIBUTE_PRESERVATION_AUDIT_20261128.md)
- Raw images are under ignored `out/fsr1-obj-attribute-audit-20261128-v5/`.
