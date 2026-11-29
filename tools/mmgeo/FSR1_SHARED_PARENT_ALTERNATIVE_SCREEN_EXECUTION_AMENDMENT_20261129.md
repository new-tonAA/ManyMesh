# Execution provenance amendment: same-child parent FSR1 screen

This amendment records a provenance discrepancy found while auditing the
result on 2026-11-29. It does not change the frozen views, geometry, renderer,
metrics, or decision thresholds in the
[protocol](FSR1_SHARED_PARENT_ALTERNATIVE_SCREEN_PROTOCOL_20261129.md).

The protocol records the variant-preparation script SHA-256 as
`93559d6871881ce7c7ecee47e410513a93c65f65af7800c5f2719ee6c579dab`. The
script currently in the worktree,
`prepare_shared_parent_fsr1_variants.py`, hashes to
`93559d6871881ce7c7ecee47e410513a93c65e8c82a95db4d453de24874c8670`.
Therefore the frozen script-hash entry does not match the current script, and
the exact preparation-script bytes used to create the candidate are not
independently established by the retained machine receipt.

The final native and alternative OBJ input hashes, the geometry-audit hash,
the exporter hash, the renderer-runner hash, the executable hash, and the
per-capture mesh/image/camera hashes remain recorded in the protocol and raw
receipt. These establish which final geometry and rendered images were
compared, but do not repair the preparation-script provenance gap. The image
comparison and its zero-delta result remain scoped to those pinned final OBJ
files; do not claim a byte-for-byte replay of the preparation step.

The local raw receipt is
`out/shared-parent-fsr1-20261129/render/result.json`, SHA-256
`31159b852d5e1c33d511f3b8c9736482d9aaf06542aa93110a0119e2a3a6df3c`. The
protocol remains unchanged as the record frozen before rendering.
