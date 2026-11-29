"""Freeze the unscored asset list for a contour-priority QEM validation screen."""

import argparse
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
COHORT = ROOT / "tools/mmtrain/polyhaven_quality_cohort_20261124.json"
PRECHECKED = {"crystalline_iceplant", "food_apple_01", "rock_09"}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    cohort = json.loads(COHORT.read_text(encoding="utf-8"))
    assets = []
    excluded = []
    for name, row in sorted(cohort["assets"].items()):
        if name in PRECHECKED:
            excluded.append({"asset": name,
                             "reason": "used in the three-asset contour-priority preflight"})
            continue
        geometry_dir = Path(row["geometry_dir"])
        source = ROOT / geometry_dir / "reference.obj"
        expected = row["frozen_exports"]["obj_exports_sha256"]["reference.obj"]
        if not source.is_file():
            raise FileNotFoundError(source)
        actual = digest(source)
        if actual != expected:
            raise ValueError(f"{name}: reference OBJ hash differs from frozen export")
        source_faces = int(row["source_faces"])
        target_faces = int(row["control_faces"])
        if (not 0 < target_faces < source_faces
                or (source_faces - target_faces) % 2):
            raise ValueError(f"{name}: target cannot be reached by two-face collapses")
        if row.get("license") != "CC0 per Poly Haven terms":
            raise ValueError(f"{name}: unexpected asset license record")
        assets.append({
            "asset": name,
            "class": row["class"],
            "license": row["license"],
            "uncertainty_group": row["uncertainty_group"],
            "source_relative_path": source.relative_to(ROOT).as_posix(),
            "source_sha256": actual,
            "source_faces": source_faces,
            "target_faces": target_faces,
        })

    output = {
        "schema": 1,
        "status": "frozen before contour-priority validation scoring",
        "date": "2026-11-28",
        "purpose": "development-only validation; these assets were used in an earlier baseline study",
        "source_cohort": "tools/mmtrain/polyhaven_quality_cohort_20261124.json",
        "source_cohort_sha256": digest(COHORT),
        "prechecked_assets_excluded": excluded,
        "asset_count": len(assets),
        "uncertainty_group_count": len({a["uncertainty_group"] for a in assets}),
        "assets": assets,
    }
    excluded_groups = {row["uncertainty_group"] for name, row in cohort["assets"].items()
                       if name in PRECHECKED}
    shared_groups = sorted({row["uncertainty_group"] for row in assets} & excluded_groups)
    if shared_groups:
        raise ValueError(f"Development/validation family leakage: {shared_groups}")
    if len(assets) != 18:
        raise ValueError(f"Expected 18 un-prechecked assets, found {len(assets)}")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, indent=2) + "\n",
                           encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
