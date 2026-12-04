# Static sidecar local transfer trace (2026-12-14)

## Decision question

The static sidecar screen established byte savings, but not request overhead.
This trace asks whether the existing MMB cut needs materially more HTTP work
than one complete static sidecar GET. It is a loopback protocol baseline, not a
mobile or WAN performance claim.

## Frozen protocol

- Server: the repository's `tools/mmtrain/range_server.py`, bound to
  `127.0.0.1` inside `ManyMesh-Ubuntu-D`; no external network.
- MMB path: one range for the serialized metadata prefix plus every selected
  64 KiB node page from the existing graph cut. This is the data needed before
  the selected node records can be decoded; it does not pretend that an
  unrequested page is free.
- Sidecar path: one complete HTTP GET of the existing selected PLY.
- Ten sequential repetitions per asset, fresh `urllib` request per range, with
  status, body length, and Range response checked. Times are wall-clock
  request sums, not GPU frame time.

## Results

| Cut | MMB requests | MMB bytes | MMB p50 / p95 ms | Sidecar requests | Sidecar bytes | Sidecar p50 / p95 ms | Byte reduction vs fetched MMB |
|---|---:|---:|---:|---:|---:|---:|---:|
| Bronze ray | 3 | 82,360 | 40.89 / 66.53 | 1 | 34,842 | 12.52 / 13.84 | 57.70% |
| Chinese armchair | 3 | 142,056 | 30.51 / 37.30 | 1 | 53,414 | 9.68 / 15.27 | 62.40% |
| Chinese cabinet | 11 | 685,240 | 146.80 / 204.06 | 1 | 218,404 | 13.04 / 17.76 | 68.13% |

The sidecar p50 wall-time reduction on this loopback setup was 69.39%,
68.26%, and 91.11% respectively. The cabinet's fetched MMB bytes are below
the full 774,476-byte blob because only its metadata prefix and selected pages
are requested; the earlier 71.80% figure compares against the full blob.

## Interpretation and limits

This confirms a useful static-load trade: once a cut is known, one sidecar GET
avoids the MMB page fan-out and transfers fewer bytes. It does **not** establish
a phone, WAN, TLS, radio, cache, power, or startup result. Fresh localhost
connections exaggerate request setup and do not model HTTP/2 or a game's
connection reuse. The sidecar also drops progressive refinement and the trace
does not decode normals/UV/materials. Keep this as engineering evidence, not a
SIGGRAPH algorithm or a public-format change.

## Reproduction

```sh
python3 tools/mmtrain/range_server.py --directory /mnt/e/ManyMesh --port 8766 \
  >/tmp/manymesh-transfer-server.log 2>&1 & server=$!
/root/ManyMesh-build/pytorch3d-cpu-venv/bin/python \
  tools/mmtrain/bench_static_sidecar_transfer.py \
  --root /mnt/e/ManyMesh --base-url http://127.0.0.1:8766 \
  --case bronze=out/bronze-compaction-screen-20261211/lod_graph.mmb:out/bronze-compaction-screen-20261211/lod_graph.json:out/bronze-compaction-screen-20261211/selected_fair.ply \
  --case armchair=out/armchair-compaction-screen-20261211/lod_graph.mmb:out/armchair-compaction-screen-20261211/lod_graph.json:out/armchair-compaction-screen-20261211/selected_fair.ply \
  --case cabinet=out/chinese-cabinet-frontier-20261212/lod_graph.mmb:out/chinese-cabinet-frontier-20261212/lod_graph.json:out/chinese-cabinet-frontier-20261212/selected.ply \
  --repetitions 10 --output out/static-sidecar-local-transfer-20261214.json
kill "$server"
```

The transfer script SHA-256 is
`30c033599363274fe028d5b06624cff27e1935b715d13de22b7073a78f8aa23a` and the
JSON receipt SHA-256 is
`f7e12d0f84c812c0542bf120fe6ac94d21d47361664190fee4da78fd249e3cdd`.
