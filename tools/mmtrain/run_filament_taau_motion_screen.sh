#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 1 || "$1" != out/* ]]; then
    echo "usage: $0 out/<empty-output-directory>" >&2
    exit 2
fi

REPO=/mnt/e/ManyMesh
OUT="$REPO/$1"
ASSET="$REPO/out/order-fix-bronze-check-20261206"
BENCH=/root/ManyMesh-build/samples/mm_bench
EXPECTED_SOURCE=950b79c3bcb9b4c0c3c70e41720c483e004b4b7660e0172bb9452e45444d0593
DEVICE='D3D12 (Intel(R) Iris(R) Xe Graphics)'

[[ -x "$BENCH" ]] || { echo "missing built mm_bench: $BENCH" >&2; exit 3; }
[[ "$(sha256sum "$REPO/samples/mm_bench.cpp" | cut -d' ' -f1)" == "$EXPECTED_SOURCE" ]] || {
    echo "mm_bench.cpp source hash does not match this screen" >&2; exit 3;
}
[[ "$(sha256sum "$ASSET/source.ply" | cut -d' ' -f1)" == ac547f100f124ebd366766f80525690daaa4f7bd472f3ffd372ffa2b5b8a612ca ]]
[[ "$(sha256sum "$ASSET/meshopt_922_fair.ply" | cut -d' ' -f1)" == 1f30a2978d01d4d787c7a53bfad306988c4bada6be8c332d45c1fa016efe7a94 ]]
[[ "$(sha256sum "$ASSET/manymesh_new_fair.ply" | cut -d' ' -f1)" == 47bac73229c19f0f9f15281ca841250d1927fd113e698f860ab89d5dd8785e79 ]]
if [[ -e "$OUT" ]] && [[ -n "$(find "$OUT" -mindepth 1 -maxdepth 1 -print -quit)" ]]; then
    echo "refusing to overwrite non-empty output directory: $OUT" >&2
    exit 2
fi

mkdir -p "$OUT"
{
    printf 'mm_bench_sha256 '
    sha256sum "$BENCH" | cut -d' ' -f1
    printf 'mm_bench_source_sha256 '
    sha256sum "$REPO/samples/mm_bench.cpp" | cut -d' ' -f1
    printf 'source_asset_sha256 '
    sha256sum "$ASSET/source.ply" | cut -d' ' -f1
    printf 'meshoptimizer_asset_sha256 '
    sha256sum "$ASSET/meshopt_922_fair.ply" | cut -d' ' -f1
    printf 'manymesh_asset_sha256 '
    sha256sum "$ASSET/manymesh_new_fair.ply" | cut -d' ' -f1
} >"$OUT/provenance.txt"
ARMS=(source-msaa4 meshopt-msaa4 manymesh-msaa4 source-taau075 meshopt-taau075 manymesh-taau075)
for ARM in "${ARMS[@]}"; do
    case "$ARM" in
        source-*) MESH="$ASSET/source.ply" ;;
        meshopt-*) MESH="$ASSET/meshopt_922_fair.ply" ;;
        manymesh-*) MESH="$ASSET/manymesh_new_fair.ply" ;;
    esac
    ARM_DIR="$OUT/$ARM"
    mkdir -p "$ARM_DIR"
    CMD=("$BENCH" --headless --api=opengl --feature-level=1
        --window-size 640x360 --fixed-timestep 0.0166667
        --out "$ARM_DIR/frame.png" --eye 1.3,0.55,2.8 --target 0,0,0
        --warmup 2 --measure 1 --views 1 --frames 48 --pan 4 --translate 0.05
        --camera-out "$ARM_DIR/cameras.txt" --no-shadows --linear-output)
    if [[ "$ARM" == *-msaa4 ]]; then CMD+=(--msaa 4); else CMD+=(--taa --taa-render-scale 0.75); fi
    CMD+=("$MESH")
    GALLIUM_DRIVER=d3d12 LD_PRELOAD=/usr/lib/wsl/lib/libd3d12core.so \
        "${CMD[@]}" >"$ARM_DIR/run.log" 2>&1
    grep -Fq "$DEVICE" "$ARM_DIR/run.log" || {
        echo "expected Iris Xe was not selected for $ARM" >&2; exit 4;
    }
    printf '%s: ' "$ARM"
    grep -E 'GPU   median|frame time over' "$ARM_DIR/run.log" | tail -n 2
done

EXPECTED_CAMERAS=$(sha256sum "$OUT/source-msaa4/cameras.txt" | cut -d' ' -f1)
for ARM in "${ARMS[@]}"; do
    [[ "$(sha256sum "$OUT/$ARM/cameras.txt" | cut -d' ' -f1)" == "$EXPECTED_CAMERAS" ]] || {
        echo "camera list mismatch for $ARM" >&2; exit 5;
    }
    [[ "$(find "$OUT/$ARM" -maxdepth 1 -name 'frame_v00_j*.png' | wc -l)" -eq 48 ]] || {
        echo "expected 48 captures for $ARM" >&2; exit 5;
    }
done
echo "camera manifest SHA-256: $EXPECTED_CAMERAS"
