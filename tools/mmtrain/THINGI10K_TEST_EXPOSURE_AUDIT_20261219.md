# Thingi10K pilot test exposure audit (2026-12-19)

## Finding

All eight assets in the pilot's nominal test split already have per-asset
scores in the retained ranker-screen report. The report records 16 training,
8 validation, and 8 test assets, and includes a validation-based ranker
selection field. The original screen's test evaluation remains reportable as
that study's test result; this audit does not show that its test results
influenced ranker selection.

The eight assets are no longer an unexposed confirmation cohort for subsequent
ManyMesh method development and repeated comparisons. Use them as development
or benchmark assets only. Future confirmation claims need a newly recruited,
licensed cohort selected and frozen before candidate scores are inspected.

## Reproduction and identity check

Run from the repository root after the ignored pilot data is present:

```powershell
python tools/mmtrain/audit_thingi10k_test_exposure.py
```

The audit checks that the eight test identities agree across the split
manifest, source records, the report's declared test list, and its per-asset
score table. It also records both input hashes in the generated JSON receipt.

- Split manifest: `out/thingi10k-metadata/selected-32.json`
- Prior score report: `out/thingi10k-metadata/model-screen/results.json`
- Machine-readable audit: [JSON receipt](thingi10k_test_exposure_audit_20261219.json)

The committed receipt records the verified counts and input hashes. The
underlying mesh and raw score data remain in ignored local files, so they are
not distributed with the repository; reproduce the audit on a machine that
has those same inputs and compare their hashes with the receipt.

## Scope

This is an exposure audit, not a new quality or performance result. It covers
the retained manifest and one indexed raw report and cannot rule out
unarchived experiments. The 32-object pilot remains small and category-
imbalanced, as documented in the [dataset note](THINGI10K_PILOT_DATA_20261120.md).
