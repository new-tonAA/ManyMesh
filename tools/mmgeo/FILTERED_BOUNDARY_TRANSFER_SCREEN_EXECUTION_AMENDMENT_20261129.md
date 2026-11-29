# Execution provenance amendment: 18-asset transfer screen

This post-run amendment records a protocol detail omitted from the machine
receipts. The frozen protocol required the NumPy and SciPy versions in the
prepared receipt, but the runner did not serialize those fields into
`preflight.json` or `transfer_result.json`.

The exact WSL metrics environment was queried after the run and reported:

- NumPy `2.5.5`
- SciPy `1.18.1`

The frozen protocol, runner, manifest, candidate sampler, and scorer hashes are
listed in the [result report](FILTERED_BOUNDARY_TRANSFER_SCREEN_RESULT_20261129.md).
The copied local receipt hashes are also listed there. This amendment does not
change candidate selection, scoring, or the gate decision. The per-asset
capture and score files remain on the D-drive WSL filesystem alongside the
compact receipts copied into `out/filtered-boundary-transfer-20261129/`.
