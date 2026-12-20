"""Verify released counts and recompute paired asset statistics without source meshes."""
import json
from pathlib import Path
from statistics import mean, median

import numpy as np
from provoking_inputs import digest

HERE = Path(__file__).resolve().parent
SIZES = (8, 16, 32, 64, 128, 256)
ARMS = "GDRNEP"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(name):
    return json.loads((HERE/(name+"_raw_20261220.json")).read_text())


def counts():
    nested, sliding = read("nested_provoking"), read("sliding_provoking")
    require(sliding["nested"] == digest(HERE/"nested_provoking_raw_20261220.json"), "wrong parent")
    for name, raw in (("nested_provoking", nested), ("sliding_provoking", sliding)):
        require(digest(HERE/(name+".py")) == raw["scripts"][name], "changed algorithm")
    checked = 0
    for n, s in zip(nested["rows"], sliding["rows"], strict=True):
        require(n["name"] == s["name"] and n["parent"] == s["parent"], "wrong parent")
        f = n["faces"]
        for order in ("cache", "input"):
            a, b = n[order], s[order]
            offset = 0
            for w in SIZES:
                start = offset
                for lo in range(0, f, w):
                    x, y, vertices, rank = a["blocks"][offset]
                    require((x, y) == (lo, min(lo+w, f)), "bad interval")
                    require(0 <= rank <= min(vertices, y-x), "rank out of range")
                    bound = y-x+vertices-rank
                    require(a["methods"]["nested"]["counts"][offset] == bound, "missed optimum")
                    require(min(t["counts"][offset] for t in a["methods"].values()) == bound,
                            "better than lower bound")
                    offset += 1
                for data in a["methods"].values():
                    require(sum(data["counts"][start:offset]) == data["by_size"][str(w)], "sum")
                cost = 3*f*w-sum(max(0, w-d) for d in b["kept"])
                require(cost == b["totals"]["sliding"][str(w)] ==
                        min(t[str(w)] for t in b["totals"].values()), "gap sum")
            x, y, vertices, rank = a["blocks"][offset]
            require((x, y, vertices) == (0, f, n["positions"]), "root")
            require(f+vertices-rank == b["records"] == 3*f-len(b["kept"]) ==
                    a["methods"]["nested"]["counts"][offset], "global rank")
            for m in a["methods"].values():
                require(m["records"] == m["counts"][-1] and
                        m["payload"] == m["records"]*24+12*f, "bytes")
            checked += offset+1
    require(checked == 20408 and len(nested["rows"]) == 14, "batch count")
    for order in ("cache", "input"):
        for raw, opt in ((nested, "nested"), (sliding, "sliding")):
            for other, summary in raw["summary"][order].items():
                for width, reported in summary.items():
                    def cost(row, mode):
                        if opt == "sliding":
                            return row[order]["totals"][mode][width]
                        m = row[order]["methods"][mode]
                        return m["payload"] if width == "bytes" else m["by_size"][width]
                    actual = mean(1-cost(r, opt)/cost(r, other) for r in raw["rows"])
                    require(abs(reported-actual) < 1e-12, "wrong improvement")
    print("Verified", checked, "batch bounds and both gap summaries")


def hardware(name):
    data = read(name)
    names = {r["name"] for r in read("nested_provoking")["rows"]}
    boot = np.random.default_rng(20261220).integers(0, 7, (200000, 7))
    frames = 0
    for c in (1, 8):
        rows = [r for r in data["rows"] if r["columns"] == c]
        require(len(rows) == 14 and {r["name"] for r in rows} == names, "cohort")
        for r in rows:
            require(r["adapter"]["backend_type"] == "D3D12" and
                    "Iris(R) Xe" in r["adapter"]["device"], "device")
            require(len(r["views"]) == 3, "eye count")
            if name == "nested_gpu_repeat":
                require(digest(HERE/"bench_nested_provoking.py") == r["script"] and
                        digest(HERE/"NESTED_PROVOKING_GPU_20261220.md") == r["protocol"],
                        "repeat provenance")
            for view in r["views"]:
                require(len({view["png"][k] for k in ARMS}) == 1, "image mismatch")
                for arm in ARMS:
                    require(view["metrics"][arm] == view["metrics"]["E"], "metric mismatch")
                for s, seq in zip(view["times"], ("GDRNEP", "PENRDG", "NEPGDR", "RDGPEN"), strict=True):
                    require("".join(s) == seq, "sweep order")
                    for times in s.values():
                        require(len(times) == 16 and min(times) > 0, "timing")
                        frames += len(times)
            for arm in ARMS:
                for slot, ids in (("first", (0, 1)), ("second", (2, 3)), ("pooled", range(4))):
                    observed = mean(median(v["times"][j][arm]) for v in r["views"] for j in ids)
                    require(abs(observed-r["means"][slot][arm]) < 1e-12, "median")
        summary = data["summary"][str(c)]
        for pair, periods in summary["delta"].items():
            for slot, report in periods.items():
                vals = {}
                for r in rows:
                    t = r["means"][slot]
                    ratio = 100*(t[pair[0]]-t[pair[1]])/t[pair[1]]
                    vals.setdefault(r["name"].split("-")[0], []).append(ratio)
                require(len(vals) == 7 and all(len(v) == 2 for v in vals.values()), "grouping")
                x = np.array([mean(a) for a in vals.values()])
                interval = np.quantile(x[boot].mean(axis=1), [.025, .975])
                require(abs(x.mean()-report["mean"]) < 1e-11 and
                        np.allclose(report["ci95"], interval, atol=1e-10, rtol=0), "bootstrap")
        changes = summary["delta"]
        stable = all(abs(changes["DG"][s]["mean"]) < 2 for s in ("first", "second"))
        passed = stable and all(changes[k]["pooled"]["ci95"][1] < 0 and
                                max(changes[k][s]["mean"] for s in ("first", "second")) <= -5
                                for k in ("NG", "NR"))
        require((summary["passed"], summary["stable"]) == (passed, stable), "gate")
    print(name, frames, "timings verified")


if __name__ == "__main__":
    counts()
    hardware("nested_gpu")
    hardware("nested_gpu_repeat")
