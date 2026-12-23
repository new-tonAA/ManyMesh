"""Fetch the frozen fresh PolyHaven CC0 cohort (see FRESH_COHORT_PROTOCOL_20261223.md)."""
import json
import sys
import hashlib
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import screen_polyhaven_expansion as spe

OUT = ROOT / "out/polyhaven-fresh-cohort-20261223"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    selection_path = OUT / "selection.json"
    if selection_path.exists():
        raise SystemExit("selection already frozen")
    counters = {"requests": 0, "retries": 0}
    catalog_bytes = spe.get_bytes("https://api.polyhaven.com/assets?t=models", counters)
    catalog = json.loads(catalog_bytes)
    (OUT / "catalog.json").write_bytes(catalog_bytes)
    exposed = set()
    for tree in (ROOT / "out").glob("polyhaven*/assets"):
        if tree.is_dir():
            for child in tree.iterdir():
                if child.is_dir():
                    exposed.add(child.name)
    for rel in ("tools/mmtrain/polyhaven_confirmation_pool_20261125.json",
                "tools/mmtrain/polyhaven_confirmation_protocol_20261125.json"):
        text = (ROOT / rel).read_text(encoding="utf-8", errors="replace")
        for slug in catalog:
            if slug in text:
                exposed.add(slug)
    fresh = [slug for slug in sorted(catalog) if slug not in exposed]
    bounded = [slug for slug in fresh
               if 800 <= int(catalog[slug].get("polycount") or 0) <= 6000]
    selected = bounded[:12]
    candidates = [dict(asset=slug, authors=catalog[slug].get("authors", {}),
                       catalog_files_hash=catalog[slug].get("files_hash"),
                       polycount=catalog[slug].get("polycount"),
                       category=catalog[slug].get("category"))
                  for slug in selected]
    selection = dict(
        schema=1, frozen_utc=datetime.now(timezone.utc).isoformat(),
        protocol="FRESH_COHORT_PROTOCOL_20261223.md",
        catalog_sha256=sha(catalog_bytes), catalog_models=len(catalog),
        exposed_count=len(exposed), fresh_count=len(fresh),
        fresh_bounded_count=len(bounded),
        selection_rule="fresh (not exposed), 800<=polycount<=6000, ASCII slug order, first 12",
        selected_count=len(candidates), selected=[c["asset"] for c in candidates],
        candidates=candidates)
    selection_path.write_text(json.dumps(selection, indent=2, allow_nan=False) + "\n",
                              encoding="utf-8", newline="\n")
    from audit_static_obj_topology import audit
    from extract_static_gltf_geometry import extract, write_obj
    manifest = dict(selection_sha256=sha(selection_path.read_bytes()),
                    started_utc=datetime.now(timezone.utc).isoformat(),
                    request_counters=counters, assets=[])
    for index, candidate in enumerate(candidates, 1):
        try:
            row = spe.acquire_candidate(candidate, OUT / "assets", counters,
                                        extract, write_obj, audit)
            row["acquisition_status"] = "pass"
        except Exception as error:
            row = {**candidate, "acquisition_status": "fail",
                   "acquisition_error": f"{type(error).__name__}: {error}"}
        manifest["assets"].append(row)
        (OUT / "manifest.json").write_text(
            json.dumps(manifest, indent=2, allow_nan=False) + "\n",
            encoding="utf-8", newline="\n")
        ext = row.get("extraction", {})
        print(index, row["asset"], row["acquisition_status"],
              ext.get("triangles"), ext.get("topology_status", ext.get("error", "")),
              flush=True)
    manifest["completed_utc"] = datetime.now(timezone.utc).isoformat()
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2, allow_nan=False) + "\n",
        encoding="utf-8", newline="\n")
    print("done; requests", counters, flush=True)


if __name__ == "__main__":
    main()
