# Attribute-complete static sidecar upgrade (2026-12-14)

## Decision question

The first cabinet sidecar screen used a position-only PLY. That byte count was
not sufficient evidence for a lit-render asset: normals and UVs were absent.
This check re-exports the same `graph.selectedNodes` cut through the existing
MMB/OBJ exporter, then compares its geometry with the old sidecar before
measuring the complete attribute payload.

## Frozen protocol

- Asset: the existing Chinese cabinet development cut, 7,834 triangles and
  4,472 vertices.
- Export: `tools/mmgeo/export_selected_cut_ply.py` with the saved graph, MMB,
  and pinned Poly Haven OBJ. The exporter writes position, normal, UV,
  material, and submesh records.
- Geometry comparison: `tools/mmtrain/audit_sidecar_attribute_upgrade.py`
  canonicalizes triangle positions after rounding to `1e-6`; vertex and face
  numbering may differ. A byte-for-byte file comparison is not used.
- Quality/codec: the existing `bench_sparse_sidecar_codecs.py` screen, eight
  CPU views at 192x192 and two samples per pixel. Its codec rows remain
  position/index diagnostics and are not full lit-render replacements.
- Source-relative quality: `tools/mmtrain/bench_static_sidecar_source_quality.py`
  renders the original imported source and complete sidecar on the same eight
  fixed CPU views, using the same 192x192, two-sample protocol.
- Transfer: the existing `bench_static_sidecar_transfer.py`, ten sequential
  fresh HTTP/1.1 loopback requests against the repository Range fixture.

## Results

| Cabinet sidecar | Bytes | Attributes | Geometry check | Reduction vs full MMB |
|---|---:|---|---|---:|
| Legacy selected PLY | 218,404 | position only | reference | 71.80% |
| Re-exported complete PLY | 307,932 | position + normal + UV + material/submesh | 7,834/7,834 faces match at `1e-6` | 60.24% |

The complete sidecar is therefore 55.06% smaller than the 685,240 bytes
actually fetched by the selected MMB pages, rather than the 68.13% reduction
reported by the position-only artifact. The complete export preserves the
selected cut's geometry; its self-comparison in the codec screen is SSIM
1.0, LDR-FLIP 0, and silhouette XOR 0 by construction. Those are equality
checks against the selected cut, not quality claims against the original
high-resolution source.

Against the original 15,668-face imported source, the 7,834-face complete
sidecar scored 44.13 dB mean PSNR, 0.995140 mean SSIM, 0.001422 mean LDR-FLIP,
and `1.02e-5` mean silhouette XOR over eight views. Worst-view PSNR was
39.46 dB, worst SSIM 0.985427, and worst LDR-FLIP 0.002624. This is a useful
source-relative quality baseline, but it is a CPU grayscale diagnostic and
does not establish superiority to meshoptimizer at the same face count.

The same receipt generates a pinned meshoptimizer cut at exactly 7,834 faces.
It scores 52.63 dB mean PSNR, 0.999145 mean SSIM, and 0.000514 mean LDR-FLIP
(worst-view PSNR 48.70 dB, worst FLIP 0.000924). The sidecar cut is therefore
8.50 dB lower and 0.000908 higher in mean FLIP. This is a negative result for
quality improvement, not a failure of the byte measurement: the sidecar keeps
the selected ManyMesh geometry and only changes its asset-load representation.
Both cuts pass the topology audit and preserve the source's 1,112 directed
boundary edges.

## Local transfer trace

| Path | Requests | Bytes | p50 / p95 wall ms |
|---|---:|---:|---:|
| Selected MMB pages | 11 | 685,240 | 52.45 / 68.23 |
| Complete sidecar GET | 1 | 307,932 | 5.65 / 20.56 |

On this WSL loopback setup the complete sidecar was 89.24% lower at p50 and
69.86% lower at p95. This is not a phone, WAN, TLS, radio, power, startup, or
GPU-frame measurement. It also drops progressive refinement. Keep it as an
attribute-complete asset-load baseline, not a public-format change or a
SIGGRAPH algorithm.

## Reproduction

```sh
/root/ManyMesh-build/pytorch3d-cpu-venv/bin/python \
  tools/mmgeo/export_selected_cut_ply.py \
  --graph out/chinese-cabinet-frontier-20261212/lod_graph.json \
  --mmb out/chinese-cabinet-frontier-20261212/lod_graph.mmb \
  --source-obj out/polyhaven-fresh-asset-pool-20261125/assets/chinese_cabinet/geometry.obj \
  --output /tmp/cabinet-selected-complete.ply
/root/ManyMesh-build/pytorch3d-cpu-venv/bin/python \
  tools/mmtrain/audit_sidecar_attribute_upgrade.py \
  --legacy out/chinese-cabinet-frontier-20261212/selected.ply \
  --complete /tmp/cabinet-selected-complete.ply \
  --output /tmp/cabinet-sidecar-attribute-audit.json
/root/ManyMesh-build/pytorch3d-cpu-venv/bin/python \
  tools/mmtrain/bench_static_sidecar_source_quality.py \
  --source out/chinese-cabinet-frontier-20261212/source_imported.ply \
  --candidate /tmp/cabinet-selected-complete.ply \
  --output /tmp/cabinet-sidecar-source-quality.json
```

The exported complete PLY SHA-256 is
`67642186468bf7a1c2d59aa18faf0f13b4ac5af2708f48ec5dad147c4f53496a`.
The attribute-audit script SHA-256 is
`42fde301e372f212f9c8a7b2fd977f22647ece65b6476498d3e51aecbbb0226d`.
The codec
receipt SHA-256 is `b41001e2c9d53cc0b604c31d01fc21bee02ad3ad8720824d9210fb509e086074`;
the transfer receipt SHA-256 is
`b1a056fadd7429eec6e310c2013465c128a9b79291ffdb48b9aa73ae2ad063ee`.
The source-quality script SHA-256 is
`50cd8ec87115519030ed92ac4a0e3374516fe1fd27807d9427fa1a179949c45f`, and
its receipt SHA-256 is
`75b444412e750d19b67eeae6f83b43c40dab3dd5da6ce7f751f2bd22768ff8ae`.
