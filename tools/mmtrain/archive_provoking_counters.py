"""Check calibration, compare reuse models and retain all counter observations."""
import argparse
from collections import Counter, OrderedDict
import json
from pathlib import Path

from archive_nested_provoking import gray, metrics, summarize
from bench_nested_provoking import ORDERS, PARENTS, manifest
from bench_provoking_counters import (ARMS, HERE, PROTOCOL, ROOT, STATS, digest, np, prepare, require,
                                      trials)
from screen_nested_provoking import SIZES, streams


def misses(indices, capacity, lru):
    cache = OrderedDict()
    result = 0
    for key in indices:
        if key in cache:
            if lru:
                cache.move_to_end(key)
        else:
            result += 1
            if len(cache) > capacity-1:
                cache.popitem(last=False)
            cache[key] = None
    return result


def predictions(cache, name, nested, sliding):
    result = {}
    for mode, _, slots, *_ in streams(cache):
        if mode == "global":
            continue
        key = dict(upstream="G", routing="R", nested="N")[mode]
        indices = [x for row in slots for x in row]
        output = {}
        for w in SIZES:
            output["aligned"+str(w)] = nested[name]["methods"][mode]["by_size"][str(w)]
            output["offset"+str(w)] = sliding[name]["totals"][mode][str(w)]/w
            for typ in ("fifo", "lru"):
                output[typ+str(w)] = misses(indices, w, typ == "lru")
        result[key] = output
    return result


def analyze(cap, c, trial, extra, parent, labels, flips, scores, frames):
    name, paths, v, cache, old = trial
    require(cap["name"] == name == extra["name"] and cap["columns"] == c == extra["columns"]
            and cap["adapter"]["backend_type"] == "Vulkan" and cap["protocol"] == digest(PROTOCOL)
            and cap["script"] == digest(HERE/"bench_provoking_counters.py")
            and cap["renderer"] == digest(HERE/"bench_nested_provoking.py"), "capture changed")
    folder = frames/(name+"-"+str(c))
    geom = parent["geometry_vs_source"]
    cap["geometry_vs_source"] = geom
    sizes = {k: sum(x.nbytes for x in buf) for k, buf in prepare(paths["source"], v, cache).items()}
    require(cap["sizes"] == sizes == parent["sizes"], "changed upload")
    first, repeat = [], []
    for j, (view, r, prev) in enumerate(zip(cap["views"], extra["views"], old["views"], strict=True)):
        require(view["eye"] == r["eye"] == prev["eye"], "wrong view")
        for order, times in zip(ORDERS, view["times"], strict=True):
            require("".join(times) == order and all(len(t) == 16 and min(t) > 0 for t in times.values()),
                    "bad sweep")
        for order, counts in zip((ARMS, ARMS[::-1]), view["counters"], strict=True):
            require("".join(counts) == order, "bad counter order")
            first.append([[counts[k][field] for field in STATS] for k in ARMS])
        require(len(r["values"]) == 20, "repeat length")
        repeat.extend(r["values"])
        view["metrics"] = {}
        for k in ["source", *ARMS]:
            png = folder/f"{j}_{k}.png"
            require(digest(png) == view["png"][k], "image changed")
            if k == "source":
                ref = gray(png)
                continue
            label = labels[view["png"]["source"], view["png"][k]]
            if label not in scores:
                scores[label] = metrics(ref, gray(png), flips[label])
            view["metrics"][k] = scores[label]
    cap["equal"] = all(len({v["png"][a] for a in ARMS}) == 1 for v in cap["views"])
    cap["means"] = {slot: {a: float(np.mean([np.median(v["times"][j][a])
                           for v in cap["views"] for j in ids])) for a in ARMS}
                    for slot, ids in (("first", (0, 1)), ("second", (2, 3)), ("pooled", range(4)))}
    unique = int(geom["faces"]*c*c)
    for batch, data in (("initial", first), ("repeat", repeat)):
        arr = np.array(data)
        require(np.all(arr[:, :, 1] == unique) and np.all(arr[:, 4, 0] == 3*unique)
                and np.all(arr[:, :, 3] > 0), "clipper, expanded or fragment calibration")
        obs = dict(mismatch=int(np.sum(arr[:, 0, 0] != arr[:, 1, 0])))
        for idx, a in enumerate(ARMS):
            counts = arr[:, idx, 0].tolist()
            mode, frequency = Counter(counts).most_common(1)[0]
            obs[a] = dict(mode=mode, frequency=frequency, low=min(counts), high=max(counts),
                          mean=float(np.mean(counts)), fragments=float(np.mean(arr[:, idx, 3])))
        cap[batch] = obs
    return cap


def compare(rows, predictions_by_name):
    samples = np.random.default_rng(20261220).integers(0, 7, (200000, 7))
    result = {}
    for c in (1, 8):
        selected = [r for r in rows if r["columns"] == c]
        paired = {}
        for typ in ("initial", "mode", "low", "high", "vs_routing"):
            values = {}
            for r in selected:
                def stat(arm):
                    if typ == "initial":
                        return r["initial"][arm]["mean"]
                    if typ in ("mode", "vs_routing"):
                        return r["repeat"][arm]["mode"]
                    low = (typ == "low") == (arm == "N")
                    fn, key = (min, "low") if low else (max, "high")
                    return fn(r[q][arm][key] for q in ("initial", "repeat"))
                ratio = stat("N")/stat("R" if typ == "vs_routing" else "G")
                values.setdefault(r["name"].split("-")[0], []).append(100*(ratio-1))
            require(len(values) == 7 and all(len(x) == 2 for x in values.values()), "wrong units")
            means = np.array([np.mean(x) for x in values.values()])
            paired[typ] = dict(mean=float(means.mean()),
                               ci95=np.quantile(means[samples].mean(axis=1), [.025, .975]).tolist())
        draw = {a+b: summarize(rows, c, a, b) for a, b in ("NG", "NR", "NE", "NP", "DG")}
        models = {}
        for model in next(iter(predictions_by_name.values()))["G"]:
            errors, correct = [], 0
            for r in selected:
                est = predictions_by_name[r["name"]]
                actual = r["repeat"]
                for a in "GRN":
                    errors.append(abs(est[a][model]*c*c/actual[a]["mode"]-1))
                correct += int(np.sign(est["N"][model]-est["G"][model]) ==
                               np.sign(actual["N"]["mode"]-actual["G"]["mode"]))
            models[model] = dict(mape=float(np.mean(errors)), sign=correct)
        counts = {k: sum(r[k]["mismatch"] for r in selected) for k in ("initial", "repeat")}
        stable = all(abs(draw["DG"][k]["mean"]) < 2 for k in ("first", "second"))
        exact = all(r["equal"] for r in selected)
        passed = stable and exact and all(draw[p]["pooled"]["ci95"][1] < 0 and
                all(draw[p][s]["mean"] <= -5 for s in ("first", "second")) for p in ("NG", "NR"))
        result[c] = dict(duplicate_mismatches=counts, strict_calibration=counts["initial"] == 0,
                         paired=paired, draw=draw, models=models, stable=stable, exact=exact, passed=passed)
        print(c, counts, paired, stable, exact, passed)
        print([(k, round(s["pooled"]["mean"], 4)) for k, s in draw.items()])
        print(sorted(models.items(), key=lambda item: item[1]["mape"])[:4])
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("upstream", type=Path)
    p.add_argument("folder", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    extra = json.loads((args.folder/"repeat.json").read_text())
    require(extra["arms"] == ARMS and tuple(extra["fields"]) == STATS and
            extra["script"] == digest(HERE/"repeat_provoking_counters.py") and
            extra["protocol"] == digest(HERE/"PROVOKING_COUNTER_REPEAT_20261220.md")
            and extra["renderer"] == digest(HERE/"bench_provoking_counters.py"), "wrong follow-up")
    by_source = {r["name"]: r for r in json.loads(PARENTS.read_text())["rows"] if r["columns"] == 1}
    nested, sliding = [{r["name"]: r["cache"] for r in json.loads((HERE/(k+
                       "_provoking_raw_20261220.json")).read_text())["rows"]} for k in ("nested", "sliding")]
    jobs, estimates = [], {}
    for trial in trials(args.upstream):
        name = trial[0]
        estimates[name] = predictions(trial[3], name, nested, sliding)
        for c in (1, 8):
            cap = json.loads((args.folder/(name+"-"+str(c))/"capture.json").read_text())
            require(cap["adapter"] == extra["adapter"], "adapter changed")
            jobs.append((cap, c, trial, extra["rows"][len(jobs)], by_source[name]))
    labels, tsv = manifest(args.folder, [t[0] for t in jobs])
    helper = ROOT/"out/embedded-flips-20261219/flip_mean"
    require((args.folder/"pairs.tsv").read_text() == tsv, "wrong FLIP input")
    alternative = args.folder/"flip.python.json"
    if alternative.exists():
        helper = HERE/"score_provoking_flip.py"
        require(json.loads(alternative.read_text()) == dict(
                version="1.7", script=digest(helper), scores=digest(args.folder/"flip.tsv"),
                manifest=digest(args.folder/"pairs.tsv")), "wrong Python FLIP metadata")
    else:
        require(digest(helper) == "858ff7c7acd017eb229646a7c69bd1a83bc05c0c171b123d59b6c05aaadae085",
                "wrong FLIP binary")
    lines = (args.folder/"flip.tsv").read_text().splitlines()
    flips = {k: float(x) for k, x in (line.split() for line in lines)}
    require(set(flips) == set(labels.values()) and len(flips) == len(lines) == len(labels)
            and all(0 <= x <= 1 for x in flips.values()),
            "wrong FLIP scores")
    scores = {}
    rows = [analyze(*job, labels, flips, scores, args.folder) for job in jobs]
    summary = compare(rows, estimates)
    typical = all(r["repeat"][a]["frequency"] > 45 and
                  r["repeat"]["G"]["mode"] == r["repeat"]["D"]["mode"]
                  for r in rows for a in ARMS)
    scaled = all(b["repeat"][a]["mode"] == 64*r["repeat"][a]["mode"]
                 for r, b in zip(rows[::2], rows[1::2]) for a in ARMS)
    ratios = summary[8]["paired"]
    robust = (ratios["low"]["mean"] <= -10.67) == (ratios["high"]["mean"] <= -10.67)
    print("typical / scaled / robust", typical, scaled, robust)
    data = dict(rows=rows, repeat=extra, models=estimates, summary=summary,
                representative=typical and scaled and robust, script=digest(Path(__file__)),
                hashes={p.name: digest(p) for p in (helper, args.folder/"pairs.tsv",
                        args.folder/"flip.tsv", PARENTS, HERE/"archive_nested_provoking.py")})
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(data, out, allow_nan=False, separators=(",", ":"))
        out.write("\n")


if __name__ == "__main__":
    main()
