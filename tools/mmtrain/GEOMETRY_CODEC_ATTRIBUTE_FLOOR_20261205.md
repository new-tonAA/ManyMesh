# Geometry codec attribute-byte floor (2026-12-05)

The existing Draco/meshoptimizer screens encode positions and indices only.
This audit adds the bytes that a lit-render payload cannot omit: float32
normals and UVs per vertex, plus uint32 material and submesh IDs per face. It
does **not** encode or decode those fields; the numbers are a conservative
accounting floor, not a complete codec result.

## Result

The 20-bit Draco geometry payload remains substantially smaller than the raw
attribute-complete PLY, but the missing attributes are material: they add
16,856 B, 26,336 B, and 152,112 B for bronze, armchair, and cabinet.

| Cut | Vertices / faces | Draco geometry bytes | Raw attribute bytes | Attribute-complete lower bound | Raw PLY bytes | Lower bound reduction |
|---|---:|---:|---:|---:|---:|---:|
| Bronze ray | 474 / 922 | 3,328 | 16,856 | 20,184 | 34,842 | 42.1% |
| Chinese armchair | 782 / 1,337 | 5,427 | 26,336 | 31,763 | 53,414 | 40.5% |
| Chinese cabinet | 4,472 / 7,834 | 25,079 | 152,112 | 177,191 | 307,932 | 42.5% |

The lower bound is not a performance claim: it excludes codec headers,
attribute quantization, remapping, GPU decode, upload, materials beyond the
IDs counted here, and complete-frame timing. Geometry-only LDR-FLIP remains the
quality metric in the source receipt. A production-quality comparison must
encode the attributes explicitly and render the decoded result with the same
lighting and topology checks.

## Reproduction

```powershell
python tools/mmtrain/audit_codec_attribute_floor.py `
  --receipt out/static-sparse-sidecar-codec-screen-20261214.json `
  --case bronze=out/bronze-compaction-screen-20261211/selected_fair.ply `
  --case armchair=out/armchair-compaction-screen-20261211/selected_fair.ply `
  --case cabinet=out/chinese-cabinet-frontier-20261212/selected_complete.ply `
  --output out/static-sparse-sidecar-codec-screen-20261214-attribute-floor.json
```

| Artifact | SHA-256 |
|---|---|
| Audit script | `7411C9152D3BE011B9BBB8D23ED6811412E608675CF3194798897EA9D41C883B` |
| Input codec receipt | `172C1F2984DC1AE0A2E4770FA148CC1478708C0060DC95D4BC8355D4AF3E8ED5` |
| Attribute-floor receipt | `4AB3C5EC5CEB155A29D835B09F684E592E5C62C6811B5E351C95F64C38523FE2` |

This closes the interpretation gap around the earlier geometry-only codec
numbers but does not create a new algorithm or reopen the SIGGRAPH gate.
