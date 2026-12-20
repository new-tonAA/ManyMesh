"""Recheck all streams, images and grouped draw-time gates."""
import argparse
import json
from pathlib import Path
import platform

from bench_nested_provoking import (ARMS, HERE, ORDERS, PARENTS, PROTOCOL, SCREEN, digest,
                                   manifest, np, prepare, require, trials, wgpu)
from PIL import Image
from skimage.metrics import structural_similarity


def gray(png):
    pixels = np.asarray(Image.open(png))
    require(pixels.shape == (512, 512, 4) and np.all(pixels[..., 3] == 255)
            and np.all(pixels[..., :3] == pixels[..., :1]), "invalid frame")
    return pixels[..., 0].astype(float)/255


def metrics(ref, im, flip):
    mse = np.mean((ref-im)**2)
    return dict(psnr_db=float(-10*np.log10(mse)),
                ssim=float(structural_similarity(ref, im, data_range=1.,
                                                 gaussian_weights=True, use_sample_covariance=False)),
                silhouette_xor=float(np.mean((ref > 0) != (im > 0))), ldr_flip=flip)


def summarize(rows, c, a, b):
    selected = [r for r in rows if r["columns"] == c]
    table = {}
    for slot in ("first", "second", "pooled"):
        changes = {}
        for r in selected:
            x = r["means"][slot]
            changes.setdefault(r["name"].split("-")[0], []).append(100*(x[a]/x[b]-1))
        require(len(changes) == 7 and all(len(v) == 2 for v in changes.values()), "incomplete group")
        values = np.asarray([np.mean(v) for v in changes.values()])
        idx = np.random.default_rng(20261220).integers(0, 7, (200000, 7))
        table[slot] = dict(mean=float(values.mean()), ci95=np.quantile(
                values[idx].mean(axis=1), [.025, .975]).tolist(), by_asset=values.tolist())
    return table


def analyze(cap, trial, parent, folder, labels, flip, scores):
    i, paths, v, cache, old = trial
    require(cap["script"] == digest(HERE/"bench_nested_provoking.py")
            and cap["screen"] == digest(SCREEN) and cap["protocol"] == digest(PROTOCOL)
            and cap["adapter"] == old["adapter"] and cap["name"] == i, "wrong capture")
    expected = prepare(paths["source"], v, cache)
    require(cap["sizes"] == {k: sum(a.nbytes for a in arr) for k, arr in expected.items()},
            "payload mismatch")
    diff = {k: 0 for k in ARMS}
    for j, (view, previous) in enumerate(zip(cap["views"], old["views"][:3], strict=True)):
        require(view["eye"] == previous["eye"], "camera changed")
        for order, s in zip(ORDERS, view["times"], strict=True):
            require("".join(s) == order and all(len(t) == 16 and min(t) > 0 for t in s.values()),
                    "timing mismatch")
        view["metrics"] = {}
        for k in ["source", *ARMS]:
            png = folder/f"{j}_{k}.png"
            require(digest(png) == view["png"][k], "image changed")
            if k == "source":
                ref = gray(png)
                continue
            label = labels[view["png"]["source"], view["png"][k]]
            if label not in scores:
                scores[label] = metrics(ref, gray(png), flip[label])
            view["metrics"][k] = scores[label]
            diff[k] += int(view["png"][k] != view["png"]["E"])
    cap["different"] = diff
    cap["geometry_vs_source"] = parent["geometry_vs_source"]
    cap["means"] = {slot: {k: float(np.mean([np.median(view["times"][j][k])
                                for view in cap["views"] for j in ids])) for k in ARMS}
                    for slot, ids in (("first", (0, 1)), ("second", (2, 3)), ("pooled", (0, 1, 2, 3)))}
    cap["image_means"] = {k: {key: float(np.mean([view["metrics"][k][key] for view in cap["views"]]))
                              for key in scores[label]} for k in ARMS}
    return cap


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("upstream", type=Path)
    p.add_argument("frames", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    parents = {r["name"]: r for r in json.loads(PARENTS.read_text())["rows"] if r["columns"] == 1}
    jobs = []
    for trial in trials(args.upstream):
        for c in (1, 8):
            folder = args.frames/(trial[0]+"-"+str(c))
            cap = json.loads((folder/"capture.json").read_text())
            require(cap["columns"] == c, "wrong grid")
            jobs.append((cap, trial, parents[trial[0]], folder))
    helper = args.frames/"flip_mean"
    if helper.exists():
        require(digest(helper) == "858ff7c7acd017eb229646a7c69bd1a83bc05c0c171b123d59b6c05aaadae085",
                "expected original WSL FLIP helper")
    else:
        helper = Path(__file__).with_name("score_provoking_flip.py")
        require((args.frames/"flip.python.json").is_file(), "missing alternative evaluator metadata")
        meta = json.loads((args.frames/"flip.python.json").read_text())
        require(meta == dict(version="1.7", script=digest(helper), scores=digest(args.frames/"flip.tsv"),
                             manifest=digest(args.frames/"pairs.tsv")), "changed Python FLIP results")
    labels, lines = manifest(args.frames, [t[0] for t in jobs])
    require(lines == (args.frames/"pairs.tsv").read_text(), "manifest mismatch")
    lines = (args.frames/"flip.tsv").read_text().splitlines()
    flip = {k: float(v) for k, v in (line.split() for line in lines)}
    require(set(flip) == set(labels.values()) and len(flip) == len(lines)
            and all(0 <= x <= 1 for x in flip.values()), "invalid FLIP")
    scores = {}
    rows = [analyze(*job, labels, flip, scores) for job in jobs]
    summary = {}
    for c in (1, 8):
        table = {a+b: summarize(rows, c, a, b) for a, b in ("NG", "NR", "NE", "NP", "DG")}
        different = {k: sum(r["different"][k] for r in rows if r["columns"] == c) for k in ARMS}
        stable = all(abs(table["DG"][s]["mean"]) < 2 for s in ("first", "second"))
        passed = not any(different.values()) and stable and all(
                table[k]["first"]["mean"] <= -5 and table[k]["second"]["mean"] <= -5
                and table[k]["pooled"]["ci95"][1] < 0 for k in ("NG", "NR"))
        summary[c] = dict(delta=table, different=different, stable=stable, passed=passed)
        print(c, different, stable, passed)
        for k, t in table.items():
            print(k, *(round(t[s]["mean"], 3) for s in ("first", "second", "pooled")),
                  t["pooled"]["ci95"])
    data = dict(rows=rows, summary=summary, python=platform.python_version(), numpy=np.__version__,
                wgpu=wgpu.__version__, unique=len(scores), hashes={p.name: digest(p) for p in
                (helper, PARENTS, Path(__file__), args.frames/"flip.tsv",
                 args.frames/"pairs.tsv")})
    with args.output.open("x", encoding="utf-8") as out:
        json.dump(data, out, allow_nan=False, separators=(",", ":"))
        out.write("\n")


if __name__ == "__main__":
    main()
