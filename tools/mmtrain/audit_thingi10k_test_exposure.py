#!/usr/bin/env python3
"""Verify whether the pilot Thingi10K test split has prior score exposure."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SPLIT_MANIFEST = ROOT / "out/thingi10k-metadata/selected-32.json"
SCREEN_REPORT = ROOT / "out/thingi10k-metadata/model-screen/results.json"
OUTPUT = ROOT / "tools/mmtrain/thingi10k_test_exposure_audit_20261219.json"


def load_json(path: Path) -> dict:
    if not path.is_file():
        raise FileNotFoundError(f"Required audit input is missing: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    split_manifest = load_json(SPLIT_MANIFEST)
    report = load_json(SCREEN_REPORT)

    rows = split_manifest.get("items")
    sources = report.get("source", {}).get("sources")
    if not isinstance(rows, list) or not isinstance(sources, list):
        raise ValueError("Unexpected split manifest or screen report schema")

    expected = {
        f"thing_{row['thing_id']}_{row['file_id']}"
        for row in rows
        if row.get("split") == "test"
    }
    reported_test = set(report.get("testAssets", []))
    scored_test = set(report.get("testPerAsset", {}))
    source_test = {
        source["name"]
        for source in sources
        if source.get("split") == "test"
    }

    if len(expected) != 8:
        raise ValueError(f"Expected eight pilot test assets, found {len(expected)}")
    if not (expected == reported_test == scored_test == source_test):
        raise ValueError(
            "The manifest, source rows, declared test list, and scored test rows "
            "do not identify the same test assets"
        )

    output = {
        "audit_date": "2026-12-19",
        "status": "all_pilot_test_assets_scored_in_prior_ranker_screen",
        "split_manifest": {
            "path": SPLIT_MANIFEST.relative_to(ROOT).as_posix(),
            "sha256": sha256(SPLIT_MANIFEST),
        },
        "prior_screen_report": {
            "path": SCREEN_REPORT.relative_to(ROOT).as_posix(),
            "sha256": sha256(SCREEN_REPORT),
            "metric": report.get("metric"),
            "ranker_selection_field": "selectionByValidation",
        },
        "asset_counts": {
            "train": len(report.get("trainingAssets", [])),
            "validation": len(report.get("validationAssets", [])),
            "test_in_manifest": len(expected),
            "test_in_source_rows": len(source_test),
            "test_declared_in_report": len(reported_test),
            "test_with_per_asset_scores": len(scored_test),
        },
        "test_assets": sorted(expected),
        "interpretation": (
            "The 16/8/8 pilot split was used by the recorded ranker screen, "
            "which reports per-asset scores for all eight test assets and has "
            "a validation-based ranker-selection field. This documents that "
            "screen's reported test evaluation; it does not establish that the "
            "screen's result is biased. The test assets are no longer an "
            "unexposed confirmation cohort for subsequent ManyMesh method "
            "development and repeated comparisons. Recruit and freeze a new "
            "licensed asset cohort for future confirmation claims."
        ),
        "scope_limit": (
            "This audit verifies the indexed pilot manifest and one retained "
            "raw score report. It cannot rule out additional unarchived use."
        ),
    }
    OUTPUT.write_text(
        json.dumps(output, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps({
        "status": output["status"],
        "test_assets_scored": len(scored_test),
        "receipt": OUTPUT.relative_to(ROOT).as_posix(),
    }, separators=(",", ":")))


if __name__ == "__main__":
    main()
