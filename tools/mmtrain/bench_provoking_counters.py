"""Hardware counters and separate uninstrumented Vulkan timings."""
import argparse
import json
from pathlib import Path
import time

from bench_nested_provoking import (ARMS, HERE, ORDERS, ROOT, Raster, digest, manifest, np, prepare,
                                    require, select_adapter, trials, wgpu)
from wgpu.backends.wgpu_native import extras

STATS = ("vertex-shader-invocations", "clipper-invocations",
         "clipper-primitives-out", "fragment-shader-invocations")
PROTOCOL = HERE/"PROVOKING_COUNTER_PROTOCOL_20261220.md"


class MeasuredRaster(Raster):
    query = None

    def draw_geometry(self, rendering, mesh, msaa):
        if self.query is not None:
            extras.begin_pipeline_statistics_query(rendering, *self.query)
        super().draw_geometry(rendering, mesh, msaa)
        if self.query is not None:
            extras.end_pipeline_statistics_query(rendering)

    def counters(self, meshes):
        order = ARMS+ARMS[::-1]
        qs = extras.create_statistics_query_set(self.device, count=len(order), statistics=STATS)
        size = 8*len(STATS)*len(order)
        dest = self.device.create_buffer(size=size, usage=wgpu.BufferUsage.QUERY_RESOLVE |
                                         wgpu.BufferUsage.COPY_SRC)
        try:
            encoder = self.device.create_command_encoder()
            for i, arm in enumerate(order):
                self.query = qs, i
                self.encode(encoder, meshes[arm], "msaa4")
            encoder.resolve_query_set(qs, 0, len(order), dest, 0)
            self.queue.submit([encoder.finish()])
            values = np.frombuffer(self.queue.read_buffer(dest), dtype="<u8").reshape(len(order), -1)
            return [{arm: dict(zip(STATS, row.tolist(), strict=True)) for arm, row in
                     zip(order[j:j+len(ARMS)], values[j:j+len(ARMS)], strict=True)}
                    for j in (0, len(ARMS))]
        finally:
            self.query = None
            dest.destroy()
            qs.destroy()


def capture(gpu, trial, c, folder, adapter):
    from bench_component_gpu import linear_gray_to_srgb
    from PIL import Image

    name, paths, v, cache, old = trial
    start = time.perf_counter()
    data = prepare(paths["source"], v, cache)
    built = time.perf_counter()
    meshes = {k: gpu.upload(*arr) for k, arr in data.items()}
    ready = time.perf_counter()
    views, query_s = [], 0.
    try:
        for vi, prev in enumerate(old["views"][:3]):
            gpu.set_eye(prev["eye"])
            row = dict(eye=prev["eye"], times=[], png={})
            for j, order in enumerate(ORDERS):
                sweep = {}
                for key in (["source"] if j == 0 else [])+list(order):
                    require(gpu.query is None, "query in timed path")
                    timing, gray = gpu.run(meshes[key], "msaa4", 1 if key == "source" else 16, j == 0)
                    if key != "source":
                        sweep[key] = timing["gpuMs"]
                    if j == 0:
                        png = folder/f"{vi}_{key}.png"
                        rgba = np.empty((512, 512, 4), dtype=np.uint8)
                        rgba[..., :3] = linear_gray_to_srgb(gray)[..., None]
                        rgba[..., 3] = 255
                        Image.fromarray(rgba).save(png)
                        row["png"][key] = digest(png)
                row["times"].append(sweep)
            begin = time.perf_counter()
            row["counters"] = gpu.counters(meshes)
            query_s += time.perf_counter()-begin
            views.append(row)
    finally:
        for buffers, *_ in meshes.values():
            for b in buffers:
                b.destroy()
    return dict(name=name, columns=c, adapter=dict(adapter.info), views=views,
                sizes={k: sum(a.nbytes for a in arr) for k, arr in data.items()},
                prepare_s=built-start, upload_s=ready-built, capture_s=time.perf_counter()-ready,
                query_s=query_s, script=digest(Path(__file__)), protocol=digest(PROTOCOL),
                renderer=digest(HERE/"bench_nested_provoking.py"), wgpu=wgpu.__version__)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("upstream", type=Path)
    p.add_argument("out", type=Path)
    args = p.parse_args()
    require(digest(HERE/"bench_nested_provoking.py") ==
            "ba8b4364b828537d0de2cc18b6389e19aafff0ee1f88c6e6313d3a1e775c4444", "renderer changed")
    adapter = select_adapter("Iris(R) Xe", "Vulkan")
    require(adapter.info["vendor_id"] == 32902 and adapter.info["device_id"] == 42912
            and adapter.info["backend_type"] == "Vulkan", "wrong GPU")
    device = adapter.request_device_sync(required_features=[
            "timestamp-query", "primitive-index", "pipeline-statistics-query"])
    args.out.mkdir(exist_ok=True)
    rows = []
    try:
        renderers = {c: MeasuredRaster(device, 512, 512, c, False) for c in (1, 8)}
        for trial in trials(args.upstream):
            for c, gpu in renderers.items():
                folder = args.out/(trial[0]+"-"+str(c))
                record = folder/"capture.json"
                if not record.exists():
                    folder.mkdir()
                    row = capture(gpu, trial, c, folder, adapter)
                    record.write_text(json.dumps(row, allow_nan=False))
                row = json.loads(record.read_text())
                require(row["script"] == digest(Path(__file__)) and row["protocol"] == digest(PROTOCOL)
                        and row["adapter"] == dict(adapter.info) and row["name"] == trial[0]
                        and row["columns"] == c, "capture mismatch")
                a = row["views"][0]["counters"][0]
                print(row["name"], c, [a[k][STATS[0]] for k in ARMS], list(a["E"].values()),
                      flush=True)
                rows.append(row)
        lookup, lines = manifest(args.out, rows)
        with (args.out/"pairs.tsv").open("x", encoding="utf-8") as out:
            out.write(lines)
        print("unique pairs", len(lookup))
    finally:
        device.destroy()


if __name__ == "__main__":
    main()
