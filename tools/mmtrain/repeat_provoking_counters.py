"""Distribution of real vertex invocation counters, without time inference."""
import argparse
import json
from pathlib import Path
import time

from bench_provoking_counters import (ARMS, HERE, STATS, MeasuredRaster, digest, prepare, require,
                                      select_adapter, trials)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("upstream", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    start = time.perf_counter()
    adapter = select_adapter("Iris(R) Xe", "Vulkan")
    require(adapter.info["vendor_id"] == 32902 and adapter.info["device_id"] == 42912
            and adapter.info["backend_type"] == "Vulkan", "GPU changed")
    device = adapter.request_device_sync(required_features=[
            "timestamp-query", "primitive-index", "pipeline-statistics-query"])
    rows = []
    try:
        renderers = {c: MeasuredRaster(device, 512, 512, c, False) for c in (1, 8)}
        for name, paths, v, cache, old in trials(args.upstream):
            arrays = prepare(paths["source"], v, cache)
            for c, gpu in renderers.items():
                meshes = {k: gpu.upload(*arrays[k]) for k in ARMS}
                views = []
                try:
                    for prev in old["views"][:3]:
                        gpu.set_eye(prev["eye"])
                        values = [[list(s[k].values()) for k in ARMS] for _ in range(10)
                                  for s in gpu.counters(meshes)]
                        views.append(dict(eye=prev["eye"], values=values))
                    rows.append(dict(name=name, columns=c, views=views))
                finally:
                    for buffers, *_ in meshes.values():
                        for b in buffers:
                            b.destroy()
            print(name, flush=True)
    finally:
        device.destroy()
    data = dict(rows=rows, fields=STATS, arms=ARMS, adapter=dict(adapter.info),
                script=digest(Path(__file__)), renderer=digest(HERE/"bench_provoking_counters.py"),
                protocol=digest(HERE/"PROVOKING_COUNTER_REPEAT_20261220.md"),
                seconds=time.perf_counter()-start)
    with args.output.open("x", encoding="utf-8") as out:
        json.dump(data, out, separators=(",", ":"), allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
