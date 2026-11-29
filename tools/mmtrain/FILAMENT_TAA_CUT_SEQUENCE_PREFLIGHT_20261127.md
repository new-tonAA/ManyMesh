# Filament TAA and DAG-cut sequence preflight

Updated 2026-11-27. **Functional capture gate passed; no quality or performance claim.**

## Frozen question

Can the existing `mm_bench` harness render a moving-camera sequence with Filament TAA enabled, emit one camera pose and one image per capture, and log a real ManyMesh distance-LOD cut change? The predeclared failure condition was no changing cut, missing/mismatched captures, or invalid renders. This is a harness feasibility check only; it does not test a new method.

## Run

- Source commit: `825fd6c1dfdf90ae937d0dfafe3e9f308d762d3d` (`main`).
- Source file SHA-256: `samples/mm_bench.cpp` = `2ef0c4475641a3f57f6ce8c4b3127aa9e96b9afc602ea8e842e307250e9b294f`.
- Asset: `assets/models/monkey/monkey.obj`, SHA-256 `7b754119aa286ff618b9ac30038c8aa9a093e2820242913728c8b20d8000ca88`.
- Executable SHA-256: `out/cmake-release/samples/mm_bench` = `9b9459ea207100d00451ddbdf899874d27184e22cf110b16041f64b34262cb05`.
- Backend: Vulkan llvmpipe (LLVM 21.1.8, Mesa 26.0.8), CPU software renderer; Filament feature level 3.
- Resolution/camera: 320x180, auto-framed Monkey, 8-degree pan over 12 temporal captures; 0 warmup and 1 measured frame per capture; shadows disabled; TAA enabled; DAG distance LOD enabled at 1.5 px.
- Command:

```sh
cd /root/manymesh-taabuild
out=/root/manymesh-taabuild/out/taa-cut-falsify-20261127
./out/cmake-release/samples/mm_bench \
  --headless --window-size 320x180 --fixed-timestep 0.0166667 \
  --out "$out/frame.png" --auto-frame --views 1 --frames 12 --pan 8 \
  --camera-out "$out/cameras.txt" --warmup 0 --measure 1 --no-shadows \
  --taa --dag --distance-lod --screen-error 1.5 \
  assets/models/monkey/monkey.obj
```

## Result

- **12 camera records and 12 PNGs** were written, all at 320x180. The image files are nonempty PNGs, and visual inspection shows the Monkey in frame.
- The renderer logged **one actual cut change**, at capture 10: drawn triangles changed from 7,270 to 7,360. Captures 0-9 and 11 retained their prior cut.
- The initial DAG cut had 7,270 of 15,744 source triangles (46.18%); reported worst screen error was 1.487 px. The DAG reported zero non-manifold, duplicate, or flipped triangles at that initial cut.
- The functional capture gate therefore passes. This says the camera path, Filament TAA flag, and ManyMesh cut update can coexist in the harness.

The logged CPU/GPU timing values (32.044 ms and 9.081 ms medians) are **not performance results**: this backend is CPU llvmpipe, the run includes asset/DAG setup, and no hardware timing control was run. No reference sequence, no-TAA/MSAA/SMAA/upscaler comparison, CGVQM, LPIPS/FLIP comparison, history-acceptance fraction, or user study was measured. One cut transition is only a feasibility signal, not enough temporal evidence for an algorithmic conclusion.

## Reproduction artifacts

The raw run is retained in the D-drive WSL distro at `/root/manymesh-taabuild/out/taa-cut-falsify-20261127/` (`run.log`, `cameras.txt`, and 12 PNGs). The machine-readable source/runtime/output hashes are in [the receipt](FILAMENT_TAA_CUT_SEQUENCE_PREFLIGHT_20261127.json).

## Decision

Advance only to a small paired baseline capture that includes a full-detail reference and an identical no-TAA/ordinary-TAA comparison. Freeze a path that yields multiple real cut transitions first. Keep all quality and timing results explicitly unavailable until scored on identical hardware renders; do not treat software Vulkan timings as a desktop-GPU or mobile result. This preflight does not establish novelty or a SIGGRAPH contribution.
