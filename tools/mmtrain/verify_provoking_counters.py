"""Replay calibration, model errors and paired intervals from the two counter samples."""
from collections import Counter
import hashlib
from statistics import mean, median

from verify_provoking_receipts import ARMS, HERE, digest, np, read, require


def close(x, y):
    np.testing.assert_allclose(x, y, rtol=0, atol=1e-10)


def verify_row(row, extra, parent, fields):
    c = row["columns"]
    f = row["geometry_vs_source"]["faces"]*c*c
    require(row["name"] == extra["name"] == parent["name"] and c == extra["columns"]
            and row["sizes"] == parent["sizes"] and row["sizes"]["N"]*c*c == 36*f
            and row["geometry_vs_source"] == parent["geometry_vs_source"], "parent mismatch")
    require(len(row["views"]) == 3 and row["equal"], "capture")
    initial, repeat = [], []
    for j, (v, q) in enumerate(zip(row["views"], extra["views"], strict=True)):
        require(v["eye"] == q["eye"] == parent["views"][j]["eye"], "camera")
        require(len({v["png"][a] for a in ARMS}) == 1 and
                all(v["metrics"][a] == v["metrics"]["E"] for a in ARMS), "pixels")
        for s, order in zip(v["times"], ("GDRNEP", "PENRDG", "NEPGDR", "RDGPEN"), strict=True):
            require("".join(s) == order and all(min(t) > 0 and len(t) == 16 for t in s.values()),
                    "timing")
        for obs, order in zip(v["counters"], (ARMS, ARMS[::-1]), strict=True):
            require("".join(obs) == order, "counter order")
            initial.append([[obs[a][k] for k in fields] for a in ARMS])
        require(len(q["values"]) == 20, "missing repeat")
        repeat.extend(q["values"])
    for k, sample in (("initial", initial), ("repeat", repeat)):
        data = np.asarray(sample)
        require(data.shape == (len(sample), 6, 4) and np.all(data[:, 4, 0] == 3*f) and
                np.all(data[:, :, 1] == f) and np.all(data[:, :, 3] > 0), "control")
        require(row[k]["mismatch"] == np.count_nonzero(data[:, 0, 0] != data[:, 1, 0]), "duplicate")
        for j, a in enumerate(ARMS):
            vs = data[:, j, 0].tolist()
            mode, freq = Counter(vs).most_common(1)[0]
            d = row[k][a]
            require((mode, freq, min(vs), max(vs)) ==
                    (d["mode"], d["frequency"], d["low"], d["high"]), "distribution")
            close([mean(vs), data[:, j, 3].mean()], [d["mean"], d["fragments"]])
            if k == "repeat":
                require(freq > 45 and d["mode"] == parent["repeat"][a]["mode"]*c*c, "scaling")
    require(row["repeat"]["G"]["mode"] == row["repeat"]["D"]["mode"], "typical G/D")
    for a in ARMS:
        for k, ids in (("first", [0, 1]), ("second", [2, 3]), ("pooled", range(4))):
            close(mean(median(v["times"][i][a]) for v in row["views"] for i in ids),
                  row["means"][k][a])


def main():
    path = HERE/"provoking_counters_raw_20261220.json"
    require(hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest() ==
            "ea06d6b937a51cf0598b4ef5376edd9d84ec1b0613c0778055f9c24dafd8f3d4", "raw digest")
    data = read("provoking_counters")
    repeat = data["repeat"]
    require(repeat["arms"] == ARMS and data["representative"], "archive")
    for key, file in (("script", "repeat_provoking_counters.py"),
                      ("protocol", "PROVOKING_COUNTER_REPEAT_20261220.md"),
                      ("renderer", "bench_provoking_counters.py")):
        require(repeat[key] == digest(HERE/file), file)
    require(data["script"] == digest(HERE/"archive_provoking_counters.py"), "archive script")
    singles = {r["name"]: r for r in data["rows"] if r["columns"] == 1}
    parents = {r["name"]: r for r in read("nested_gpu")["rows"] if r["columns"] == 1}
    require(singles.keys() == parents.keys() and len(singles) == 14, "inputs")
    for r, q in zip(data["rows"], repeat["rows"], strict=True):
        old = parents[r["name"]]
        require(r["adapter"] == repeat["adapter"] and r["adapter"]["backend_type"] == "Vulkan"
                and r["script"] == repeat["renderer"] and r["renderer"] ==
                digest(HERE/"bench_nested_provoking.py") and r["protocol"] ==
                digest(HERE/"PROVOKING_COUNTER_PROTOCOL_20261220.md"), "capture provenance")
        verify_row(r, q, dict(old, repeat=singles[r["name"]]["repeat"]), repeat["fields"])

    rng = np.random.default_rng(20261220)
    weights = np.eye(7, dtype=np.int8)[rng.integers(7, size=(200000, 7))].sum(axis=1)
    for c in (1, 8):
        rows = [r for r in data["rows"] if r["columns"] == c]
        report = data["summary"][str(c)]
        require(len(rows) == 14 and {r["name"] for r in rows} == singles.keys(), "grid")
        for k in ("initial", "repeat"):
            require(sum(r[k]["mismatch"] for r in rows) ==
                    report["duplicate_mismatches"][k], "duplicate count")
        stable = all(abs(report["draw"]["DG"][s]["mean"]) < 2 for s in ("first", "second"))
        passed = stable and all(report["draw"][pair]["pooled"]["ci95"][1] < 0 and
                max(report["draw"][pair][s]["mean"] for s in ("first", "second")) <= -5
                for pair in ("NG", "NR"))
        require(report["strict_calibration"] == (report["duplicate_mismatches"]["initial"] == 0)
                and stable == report["stable"] and report["exact"] and passed == report["passed"],
                "gates")

        def check(values, stored):
            groups = {}
            for row, x in zip(rows, values, strict=True):
                groups.setdefault(row["name"].split("-")[0], []).append(100*(x-1))
            require(len(groups) == 7 and all(len(u) == 2 for u in groups.values()), "pairs")
            assets = [mean(u) for u in groups.values()]
            close(mean(assets), stored["mean"])
            close(np.percentile((weights*assets).sum(axis=1)/7, [2.5, 97.5]), stored["ci95"])
            if "by_asset" in stored:
                close(assets, stored["by_asset"])

        for (a, b), table in report["draw"].items():
            for k, stored in table.items():
                check([r["means"][k][a]/r["means"][k][b] for r in rows], stored)
        for k, stored in report["paired"].items():
            def count(r, a):
                if k == "initial":
                    return r["initial"][a]["mean"]
                if k in ("mode", "vs_routing"):
                    return r["repeat"][a]["mode"]
                low = (a == "N") == (k == "low")
                return (min if low else max)(r[t][a]["low" if low else "high"]
                                             for t in ("initial", "repeat"))
            check([count(r, "N")/count(r, "R" if k == "vs_routing" else "G") for r in rows], stored)
            require(stored["mean"] > -10.67, "invocation threshold")
        require(len(report["models"]) == 24, "missing model")
        for k, x in report["models"].items():
            errors = []
            for r in rows:
                model = data["models"][r["name"]]
                for a in "GRN":
                    errors.append(abs(model[a][k]*c*c/r["repeat"][a]["mode"]-1))
                require(model["N"][k] < model["G"][k] and
                        r["repeat"]["N"]["mode"] < r["repeat"]["G"]["mode"], "sign")
            close(mean(errors), x["mape"])
            require(x["sign"] == 14, "sign total")
        f = [r["geometry_vs_source"]["faces"] for r in rows]
        for a in "GN":
            calls = [r["repeat"][a]["mode"]//(c*c) for r in rows]
            print(c*c, a, sum(calls), sum(f), mean(100*(1-y/x) for x, y in zip(calls, f)))
    print("Checked 32,256 frames, 11,088 counter draws and 24 prediction errors at each grid")


if __name__ == "__main__":
    main()
