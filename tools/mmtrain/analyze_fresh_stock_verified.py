"""Evaluate the stock-verified exchange rule on the fresh cohort (development)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "out/polyhaven-fresh-cohort-20261223"


def main():
    selection = json.loads((OUT / "selection.json").read_text())
    report = dict(rule="even-level ladder, stock-verified subset, min actual 12-dir SSE",
                  assets={})
    passes = 0
    scored = 0
    for slug in selection["selected"]:
        receipt = ROOT / f"out/endpoint-fresh-stockverified-{slug}-20261223.json"
        if not receipt.exists():
            report["assets"][slug] = dict(scored=False)
            continue
        data = json.loads(receipt.read_text())
        rows = [r for r in data["rows"] if r.get("eligible")]
        if not rows:
            report["assets"][slug] = dict(scored=True, sourceFaces=data["sourceFaces"],
                                          eligibleConfigs=0, evenSampledPasses=0,
                                          evenContinuousPasses=0, assetPass=False)
            continue
        scored += 1
        by = {r["pair"]: r for r in rows}
        budgets = {}
        for k in (2, 4, 6, 8, 10, 12, 14):
            opts = []
            for span, pair in ((2, f"{k-1}-{k+1}"), (4, f"{k-2}-{k+2}")):
                if pair in by:
                    opts.append((span, pair, by[pair]))
            if not opts:
                budgets[k] = dict(pair=None, passSampled=False, passContinuous=False)
                continue
            def key(item):
                span, pair, r = item
                sv = r.get("stockVerified", {})
                feas = 1 if sv.get("feasible", 0) > 0 else 0
                iso = sv.get("iso12")
                iso = float("inf") if iso is None else iso
                return (-feas, iso, span)
            span, pair, pick = min(opts, key=key)
            sv = pick.get("stockVerified", {})
            budgets[k] = dict(pair=pair, span=span, targetFaces=pick["targetFaces"],
                              stockVerifiedFeasible=sv.get("feasible", 0),
                              chosenWeight=sv.get("chosenWeight"),
                              iso12=sv.get("iso12"),
                              pooledSSEChangePercent=pick.get("pooledSSEChangePercent"),
                              wins=pick.get("wins"),
                              imageChecks=pick.get("imageChecks"),
                              sampledDistance=pick.get("sampledDistance"),
                              sampledNormal=pick.get("sampledNormal"),
                              passSampled=pick.get("passSampled"),
                              passContinuous=pick.get("passContinuous"))
        n_s = sum(1 for b in budgets.values() if b.get("passSampled"))
        n_c = sum(1 for b in budgets.values() if b.get("passContinuous"))
        asset_pass = n_s >= 5
        passes += int(asset_pass)
        report["assets"][slug] = dict(
            scored=True, sourceFaces=data["sourceFaces"], eligibleConfigs=len(rows),
            evenSampledPasses=n_s, evenContinuousPasses=n_c, assetPass=asset_pass,
            budgets=budgets)
        print(slug, "F", data["sourceFaces"], "eligCfg", len(rows),
              "even S/C", f"{n_s}/7 {n_c}/7", "assetPass", asset_pass)
    report["summary"] = dict(scored_assets=scored, assetPasses=passes)
    print("SUMMARY", report["summary"])
    (OUT / "stockverified_gate_report.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8",
        newline="\n")


if __name__ == "__main__":
    main()
