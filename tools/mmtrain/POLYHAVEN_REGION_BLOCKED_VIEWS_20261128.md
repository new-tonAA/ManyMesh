# Poly Haven region-blocked camera manifest

Frozen 2026-11-28 as a camera-split supplement only. The original 30-model
confirmation pool remains unscored and scoring remains disabled until a method
passes its development gate.

## Split

- Assets: 30 Poly Haven CC0 models, 25 source-family groups, nine categories.
- Evaluation: 12 equal-area directions inside one contiguous spherical cap
  centered at `[1.0, 0.0, 0.0]`, with a 55-degree
  radius; render each at distances 3.3 and 5.2.
- Training: 16 maximin directions outside the cap plus a
  15-degree guard band; render at both distance bands.
- The sampled train/evaluation separation is
  21.94 degrees. The continuous cap-to-training
  region gap is at least 15.00 degrees.
- Counts: 32 training camera-distance pairs and
  24 evaluation camera-distance pairs per asset.

All 30 assets' five frozen geometry/material exports were re-hash-checked
(150 files); zero assets had been image-quality scored.
The 30-model pool and legacy confirmation protocol hashes are recorded in the
JSON manifest. The current camera-fitting and rendering source hashes are
recorded too. The rendering source no longer matches the legacy protocol's
source hash, so a future final scorer must freeze its current source and binary
before any scoring.

This file supersedes only the old sampled-view split. It does not update the
asset pool, method, renderer settings, metrics, margins, or authorize scoring.
No rendering or image-quality computation was performed.

Reproduce with `python tools/mmtrain/freeze_polyhaven_region_blocked_views.py`.
Generator SHA-256: `4a224b5578d22a4ce95e89e23be0031034d557c18f9e7847615b675c1c1236c1`. Camera manifest SHA-256: `541ca0b9a6d9370af483bb5f0c733dfe1cd366ef8d54b30e682a25df5d429db4`.

See [the original frozen confirmation protocol](POLYHAVEN_CONFIRMATION_PROTOCOL_20261125.md),
[the unscored asset pool](POLYHAVEN_CONFIRMATION_POOL_20261125.md), and the
[machine-readable camera manifest](polyhaven_region_blocked_views_20261128.json).
