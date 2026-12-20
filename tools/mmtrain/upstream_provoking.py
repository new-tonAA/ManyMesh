"""Call the untouched v1.1 Linux library on compacted index inputs."""
import argparse
import ctypes as c
import hashlib
import json
from pathlib import Path
import platform
import time


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(lib, faces):
    n = len(faces)
    v = max(map(max, faces))+1
    buf = c.c_uint*(3*n)
    raw = buf(*(x for f in faces for x in f))
    cache = buf()
    start = time.perf_counter()
    lib.meshopt_optimizeVertexCache(cache, raw, len(raw), v)
    out = dict(reorder_s=time.perf_counter()-start)
    for key, data in (("input", raw), ("cache", cache)):
        idx, remap = buf(), (c.c_uint*(v+n))()
        start = time.perf_counter()
        size = lib.meshopt_generateProvokingIndexBuffer(idx, remap, data, len(data), v)
        out[key] = dict(time_s=time.perf_counter()-start, faces=list(data), index=list(idx),
                        remap=remap[:size])
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    args = p.parse_args()
    folder = args.folder.resolve()
    libpath = folder/"libmeshopt.so"
    if digest(libpath) != "b2f1c56a43cf53519015b981b97db490771d27fde1cd676260abc7e9dc315a2b":
        raise ValueError("unexpected library")
    lib = c.CDLL(str(libpath))
    u = c.POINTER(c.c_uint)
    lib.meshopt_optimizeVertexCache.argtypes = [u, u, c.c_size_t, c.c_size_t]
    lib.meshopt_optimizeVertexCache.restype = None
    lib.meshopt_generateProvokingIndexBuffer.argtypes = [u, u, u, c.c_size_t, c.c_size_t]
    lib.meshopt_generateProvokingIndexBuffer.restype = c.c_size_t
    data = json.loads((folder/"inputs.json").read_text())
    result = dict(meshes={name: run(lib, f) for name, f in data.items()},
                  hashes={p.name: digest(p) for p in [Path(__file__), libpath, folder/"inputs.json",
                         folder/"meshoptimizer.h", folder/"LICENSE.md", *folder.glob("*.cpp")]},
                  python=platform.python_version())
    with (folder/"upstream.json").open("x") as out:
        json.dump(result, out, separators=(",", ":"))


if __name__ == "__main__":
    main()
