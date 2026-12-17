import json
import subprocess
import sys
from pathlib import Path
root = Path('out/wild-mesh-baseline-20261217')
assets = [a['asset'] for a in json.loads((root/'report.json').read_text())['assets'] if a['eligibility']['eligible']]
for index, asset in enumerate(assets, 1):
    output = root/'gpu'/f'{asset}_source_ref.json'
    if output.is_file():
        prior = json.loads(output.read_text())
        if (prior.get('status') == 'hardware_multiview_quality_floor_calibration'
                and [row.get('label') for row in prior.get('summaries', [])] == ['source', 'meshoptimizer', 'wild_mesh', 'current_manymesh']
                and len(prior.get('eyes', [])) == 3):
            print(f'{index}/{len(assets)} {asset}: already captured', flush=True)
            continue
    base = root/'gpu-inputs'/asset
    command = [sys.executable, 'tools/mmgeo/bench_multiview_quality_floor_gpu.py',
               '--candidate', f'source={base}-source.ply',
               '--candidate', f'meshoptimizer={base}-meshoptimizer.ply',
               '--candidate', f'wild_mesh={base}-wild_mesh.ply',
               '--candidate', f'current_manymesh={base}-current.ply',
               '--output', str(output), '--asset', asset, '--frames', '16', '--batches', '3']
    result = subprocess.run(command, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    log = root/'gpu'/f'{asset}.log'
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text(result.stdout, encoding='utf-8')
    if result.returncode:
        print(f'{index}/{len(assets)} {asset}: FAILED rc={result.returncode}; log={log}', flush=True)
        print(result.stdout[-3000:])
        raise SystemExit(result.returncode)
    report = json.loads(output.read_text())
    sums = {row['label']: row for row in report['summaries']}
    wild, meshopt = sums['wild_mesh'], sums['meshoptimizer']
    print(f"{index}/{len(assets)} {asset}: wild/meshopt GPU={wild['p50_gpu_ms']/meshopt['p50_gpu_ms']:.4f}; "
          f"PSNR delta={wild['mean_psnr_db']-meshopt['mean_psnr_db']:.4f} dB; "
          f"FLIP delta={wild['mean_ldr_flip']-meshopt['mean_ldr_flip']:.6f}", flush=True)
