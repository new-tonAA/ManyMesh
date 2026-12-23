"""Evaluate the frozen fresh-cohort gate (FRESH_COHORT_PROTOCOL_20261223.md)."""
import collections
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "out/polyhaven-fresh-cohort-20261223"


def main():
    selection = json.loads((OUT / "selection.json").read_text())
    manifest = json.loads((OUT / "manifest.json").read_text())
    acquisition = {row["asset"]: row for row in manifest["assets"]}
    report = dict(protocol="FRESH_COHORT_PROTOCOL_20261223.md",
                  selected=selection["selected"], assets={}, weldBound=[]
                  )
    total_audit_pass = 0
    total_asset_pass = 0
    for slug in selection["selected"]:
        row = dict(acquisitionStatus=acquisition[slug].get("acquisition_status"),
                   extraction=acquisition[slug].get("extraction", {}).get("status"))
        receipt = ROOT / f"out/endpoint-fresh-cohort-{slug}-20261223.json"
        if not receipt.exists():
            row.update(eligible=False, reason="no receipt (extraction/weld/audit fail)")
            report["assets"][slug] = row
            print(slug, "NO RECEIPT", row["extraction"], row["acquisitionStatus"])
            continue
        data = json.loads(receipt.read_text())
        total_audit_pass += 1
        rows = [r for r in data["rows"] if r.get("eligible")]
        if not rows:
            row.update(eligible=False, reason="no eligible bracket config",
                       sourceFaces=data["sourceFaces"], assetPass=False,
                       eligibleConfigs=0)
            report["assets"][slug] = row
            print(slug, "F", data["sourceFaces"], "no eligible config; assetPass False")
            continue
        by_pair = {r["pair"]: r for r in rows}
        budgets = {}
        for k in (2, 4, 6, 8, 10, 12, 14):
            opts = []
            for span, pair in ((2, f"{k-1}-{k+1}"), (4, f"{k-2}-{k+2}")):
                if pair in by_pair:
                    opts.append(by_pair[pair])
            if not opts:
                budgets[k] = dict(passSampled=False, passContinuous=False,
                                  note="no eligible pair")
                continue
            pick = max(opts, key=lambda r: (r["meshSampled"]["normal"], -r["span"]))
            budgets[k] = dict(pair=pick["pair"], span=pick["span"],
                              targetFaces=pick["targetFaces"],
                              pooledSSEChangePercent=pick.get("pooledSSEChangePercent"),
                              wins=pick.get("wins"),
                              imageChecks=pick.get("imageChecks"),
                              sampledDistance=pick.get("sampledDistance"),
                              sampledNormal=pick.get("sampledNormal"),
                              continuousDistance=pick.get("continuousDistance"),
                              continuousNormal=pick.get("continuousNormal"),
                              passSampled=pick.get("passSampled"),
                              passContinuous=pick.get("passContinuous"))
        n_s = sum(1 for b in budgets.values() if b.get("passSampled"))
        n_c = sum(1 for b in budgets.values() if b.get("passContinuous"))
        oracle_s = 0
        for k in (2, 4, 6, 8, 10, 12, 14):
            opts = [by_pair.get(f"{k-1}-{k+1}"), by_pair.get(f"{k-2}-{k+2}")]
            if any(o is not None and o.get("passSampled") for o in opts):
                oracle_s += 1
        asset_pass = n_s >= 5
        total_asset_pass += int(asset_pass)
        row.update(eligible=True, sourceFaces=data["sourceFaces"],
                   eligibleConfigs=len(rows), totalConfigs=28,
                   sampledPassConfigs=sum(1 for r in rows if r.get("passSampled")),
                   continuousPassConfigs=sum(1 for r in rows if r.get("passContinuous")),
                   oracleEvenSampled=oracle_s,
                   evenLadderSampledPasses=n_s, evenLadderContinuousPasses=n_c,
                   assetPass=asset_pass, budgets=budgets)
        report["assets"][slug] = row
        print(slug, "F", data["sourceFaces"], "eligCfg", len(rows),
              "even S/C", f"{n_s}/7 {n_c}/7", "oracleEvenS", oracle_s,
              "assetPass", asset_pass,
              "pairs", [budgets[k].get("pair") for k in sorted(budgets)])
    report["summary"] = dict(
        selected=len(selection["selected"]),
        weldAuditPassing=total_audit_pass, assetPasses=total_asset_pass,
        clearanceRequired=int((total_audit_pass + 1) // 2),
        cleared=(total_asset_pass * 2 >= total_audit_pass and total_audit_pass > 0))
    print("SUMMARY", report["summary"])
    (OUT / "gate_report.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n",
        encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
