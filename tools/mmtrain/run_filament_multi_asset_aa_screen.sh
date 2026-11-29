#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 3 ]]; then
    echo "usage: $0 <repository-root> <mm_bench-binary> <fresh-output-root>" >&2
    exit 2
fi

repo_root=$(realpath "$1")
bench=$(realpath "$2")
output_root=$(realpath -m "$3")
assets=(camera cloth material_sphere monkey rounded_cube shapes sphere torus)
modes=(native taa msaa4)

for asset in "${assets[@]}"; do
    for arm in source_native source_taa source_msaa4 cut_native cut_taa cut_msaa4; do
        if [[ -e "$output_root/$asset/$arm" ]]; then
            echo "refusing to overwrite existing run: $output_root/$asset/$arm" >&2
            exit 2
        fi
    done
done

mkdir -p "$output_root"
for asset in "${assets[@]}"; do
    mesh="$repo_root/assets/models/$asset/$asset.obj"
    [[ -f "$mesh" ]] || { echo "missing asset: $mesh" >&2; exit 1; }
    echo "ASSET $asset"
    for mode in "${modes[@]}"; do
        for kind in source cut; do
            arm="${kind}_${mode}"
            run_dir="$output_root/$asset/$arm"
            mkdir -p "$run_dir"
            args=(--headless --window-size 320x180 --fixed-timestep 0.0166667
                  --out "$run_dir/frame.png" --auto-frame --views 1 --frames 32
                  --pan 24 --camera-out "$run_dir/cameras.txt" --warmup 0
                  --measure 1 --no-shadows --dag --distance-lod --screen-error 1.5)
            case "$mode" in
                taa) args+=(--taa) ;;
                msaa4) args+=(--msaa 4) ;;
            esac
            if [[ "$kind" == source ]]; then
                args+=(--original)
            fi
            printf 'RUN %s/%s\n' "$asset" "$arm"
            (
                cd "$repo_root"
                "$bench" "${args[@]}" "$mesh"
            ) >"$run_dir/run.log" 2>&1
            for frame in $(seq -w 0 31); do
                [[ -f "$run_dir/frame_v00_j${frame}.png" ]] || {
                    echo "missing capture: $run_dir/frame_v00_j${frame}.png" >&2
                    exit 1
                }
            done
            echo "DONE $asset/$arm"
        done
    done
done

echo "OUTPUT_ROOT=$output_root"
