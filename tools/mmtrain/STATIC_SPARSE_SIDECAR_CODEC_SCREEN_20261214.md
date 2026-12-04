# Static sparse-sidecar codec screen (2026-12-14)

## Decision question

If a camera or asset policy already chooses one legal cut, can ManyMesh send a
compact static sidecar instead of the full progressive MMB blob while keeping
the selected geometry unchanged? This is a performance baseline for asset-load
bytes. It deliberately drops the hierarchy, does not change `.mmb`, and is not
claimed as a new SIGGRAPH algorithm.

## Frozen protocol

- Inputs are the existing selected cuts from the bronze-ray, Chinese armchair,
  and Chinese cabinet compaction/frontier screens. Their triangle indices and
  positions are not regenerated.
- The raw sidecar row is the complete selected PLY byte stream. Bronze and
  armchair retain position, normal, UV, material, and submesh records; the
  cabinet frontier artifact is position-only, so it is reported separately.
- The MMB comparator is the complete existing `lod_graph.mmb`, including its
  hierarchy metadata and node records.
- Meshopt and Draco rows encode positions and indices at 8, 11, 14, and 20
  position bits. Their decoded geometry is rendered against the exact selected
  cut with eight CPU views at 192x192 and 2 samples per pixel. These codec rows
  do not encode the sidecar's normal/UV/material attributes and are therefore
  not a full lit-render replacement.

## Raw exact-sidecar result

| Cut | MMB bytes | Raw sidecar bytes | Byte reduction | Vertices / faces | Attributes |
|---|---:|---:|---:|---:|---|
| Bronze ray | 82,360 | 34,842 | 57.70% | 474 / 922 | position + normal + UV |
| Chinese armchair | 142,056 | 53,414 | 62.40% | 782 / 1,337 | position + normal + UV |
| Chinese cabinet | 774,476 | 218,404 | 71.80% | 4,472 / 7,834 | position only |

The raw sidecar is a bijective serialization of the chosen cut, so its
geometry is identical to that cut. The byte reduction is real for a static
asset-load representation, but it is not a progressive-stream result: the
sidecar cannot refine to another cut without another file or the original MMB.

## Codec diagnostic against the exact cut

The strongest valid position-only rows were:

| Cut | Codec | Bits | Bytes | Decode p50 / p95 (ms) | PSNR vs exact cut | SSIM | LDR-FLIP | Topology |
|---|---|---:|---:|---:|---:|---:|---:|---|
| Bronze ray | Draco | 20 | 3,328 | 0.102 / 0.126 | exact to measured precision | 1.000000 | 0.000000 | valid |
| Chinese armchair | Draco | 20 | 5,427 | 0.166 / 0.211 | 80.18 dB | 0.999999 | 0.0000067 | valid |
| Chinese cabinet | Draco | 20 | 25,079 | 0.854 / 1.278 | 71.01 dB | 0.999994 | 0.0000062 | valid |

The 14-bit Draco rows were also topology-valid (2,270, 3,679, and 15,839 B)
with LDR-FLIP between `0.000060` and `0.000705` against the exact selected
cut. Their decode p50 values were 0.090, 0.144, and 0.796 ms respectively.
These are WSL desktop CPU timings, not phone startup measurements. Eight- and
11-bit rows with invalid topology are retained in the JSON receipt but are not
quality claims. Draco/meshopt compression is established prior art and the
codec rows omit the exact attribute payload, so this screen does not establish
novelty or a production format recommendation.

## Decision and limits

Keep a static sparse sidecar as an engineering option when a known cut is more
valuable than progressive refinement: it removes 57.7--71.8% of raw bytes with
no geometric change. Do not merge it into the public format yet. The raw MMB
stream pilot already showed that Draco/meshopt are much stronger static-byte
baselines; this screen confirms the same direction on the three existing cuts,
but it has no network transfer timing, phone measurement, power result, or
held-out quality evidence. The sidecar line is therefore **performance
engineering, not the SIGGRAPH contribution**. A future format experiment must
encode attributes explicitly, measure real Range/startup time, and compare
against version-pinned Draco/meshopt at equal decoded quality.

## Reproduction

```sh
/root/ManyMesh-build/pytorch3d-cpu-venv/bin/python \
  tools/mmtrain/bench_sparse_sidecar_codecs.py \
  --case bronze=out/bronze-compaction-screen-20261211/selected_fair.ply:out/bronze-compaction-screen-20261211/lod_graph.mmb \
  --case armchair=out/armchair-compaction-screen-20261211/selected_fair.ply:out/armchair-compaction-screen-20261211/lod_graph.mmb \
  --case cabinet=out/chinese-cabinet-frontier-20261212/selected.ply:out/chinese-cabinet-frontier-20261212/lod_graph.mmb \
  --output out/static-sparse-sidecar-codec-screen-20261214.json
```

The command was run in `ManyMesh-Ubuntu-D` without installing dependencies.
The script SHA-256 is
`42fd15bc73835d48f4dacd7df94af665fbda5683d0f3621e2062652dd250ff90` and the
three-case JSON receipt SHA-256 is
`172c1f2984dc1ae0a2e4770fa148cc1478708c0060dc95d4bc8355d4af3e8ed5`.
The receipt records all input hashes, codec payload hashes, per-view metrics,
and invalid topology rows.
