#!/usr/bin/env python3
"""Summarize footprint-distance policy and near-field SR trade-offs."""

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))

from probe_refinement_support import require, sha256

RESULT = ROOT / "out/footprint-distance-policy-20261224.json"
ASSETS = {
    "torus": ROOT / "out/footprint-distance-lod-20261224.json",
    "monkey": ROOT / "out/footprint-distance-lod-monkey-20261224.json",
    "rounded_cube": ROOT / "out/footprint-distance-lod-rounded-cube-v2-20261224.json",
}
HIGHRES = ROOT / "out/footprint-distance-highres-sr-20261224.json"


def main():
    require(not RESULT.exists(), "output receipt is create-only")
    summaries = {}
    for name, path in ASSETS.items():
        require(path.exists(), f"missing {name} receipt")
        data = json.loads(path.read_text())
        rows = data["distanceRows"]
        by_scale = data["minBudgetByFrameScale"]
        scales = {}
        taus = []
        for scale, budget in by_scale.items():
            if budget is None:
                scales[scale] = None
                continue
            match = [row for row in rows
                     if str(row["frameScale"]) == scale and row["faces"] == budget]
            if not match:
                scales[scale] = None
                continue
            row = match[0]
            tau = row["projectedArea"] / budget
            taus.append(tau)
            scales[scale] = dict(
                faces=budget, projectedArea=row["projectedArea"],
                footprintPx=tau, psnr=row["psnr"], xorRelative=row["xorRelative"],
                coverage=row["coverage"], grid=row["grid"],
            )
        valid = [v for v in scales.values() if v is not None]
        near = scales.get("1.0") or valid[-1] if valid else None
        far = scales.get("0.25") or valid[0] if valid else None
        face_ratio = (far["faces"] / near["faces"]
                      if far is not None and near is not None else None)
        summaries[name] = dict(
            source=path.name, sourceSha256=sha256(path),
            scales=scales,
            tauMedian=float(np.median(taus)) if taus else None,
            tauMin=float(np.min(taus)) if taus else None,
            tauMax=float(np.max(taus)) if taus else None,
            farVsNearFaceRatio=face_ratio,
        )

    require(HIGHRES.exists(), "missing high-res SR receipt")
    high = json.loads(HIGHRES.read_text())
    sr_actions = []
    for budget, row in high["results"].items():
        sr_actions.append(dict(
            faces=int(budget), task="near 32->64 torus",
            nativePsnr=row["native"]["psnr"], nativeXor=row["native"]["xor"],
            bicubicPsnr=row["bicubic"]["psnr"], bicubicXor=row["bicubic"]["xor"],
            fsr1Psnr=row["fsr1"]["psnr"], fsr1Xor=row["fsr1"]["xor"],
            tinyPsnr=row["tiny"]["psnr"], tinyXor=row["tiny"]["xor"],
            tinyGainDb=row["tinyGainDb"], tinyVsFsrDb=row["tinyVsFsrDb"],
            renderPixelRatioVsNative=0.25,
        ))
    policy = dict(
        scope="footprint distance LOD and near-field SR policy summary (CPU proxies)",
        scriptSha256=sha256(Path(__file__)),
        assets=summaries,
        highresTorus=dict(source=HIGHRES.name, sourceSha256=sha256(HIGHRES),
                          parameters=high["parameters"],
                          trainSeconds=high["trainSeconds"],
                          pureResolutionSR=high["pureResolutionSR"],
                          cpuBenchmark=high["cpuBenchmark"],
                          fsr1Cpu360pMs=high["fsr1Cpu360pMs"],
                          actions=sr_actions),
        rule=dict(
            far="render at native resolution with footprint budget "
                 "F_foot = clamp(A_px / tau, F_min, F_max); no SR needed",
            near="keep footprint/quality faces; optionally render at 0.5x internal "
                 "resolution and apply the local tiny SR only when its measured "
                 "gain over bicubic/FSR1 and latency meet the frozen budget",
            tauObserved="0.056..1.5 px^2 across exposed fixtures; detailed asset "
                        "Monkey is ~0.1 px^2",
            limits="CPU smooth proxy only; no materials, GPU, phone, or temporal "
                   "frames; SR cross-asset transfer currently fails",
        ),
    )
    with RESULT.open("x") as stream:
        json.dump(policy, stream, indent=2)
        stream.write("\n")
    print(json.dumps({
        "receipt": str(RESULT),
        "assets": {k: dict(tauMedian=v["tauMedian"],
                           tauMin=v["tauMin"], tauMax=v["tauMax"],
                           farVsNearFaceRatio=v["farVsNearFaceRatio"],
                           scales={s: (None if row is None else row["faces"])
                                   for s, row in v["scales"].items()})
                   for k, v in summaries.items()},
        "highresActions": sr_actions,
    }, indent=2))


if __name__ == "__main__":
    main()
