#!/usr/bin/env python3
"""Audit and aggregate the frozen Wild Mesh Iris Xe GPU recheck."""
import hashlib
import json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / 'out/wild-mesh-baseline-20261217'
CAPTURE = RUN / 'gpu'
ASSETS = (
    'carved_wooden_elephant', 'ceramic_vase_01', 'ceramic_vase_02',
    'ceramic_vase_03', 'cross_pein_hammer', 'crowbar_01', 'sweet_potato',
    'wooden_cutting_board',
)
EXPECTED_LABELS = ('source', 'meshoptimizer', 'wild_mesh', 'current_manymesh')
METRICS = ('mean_psnr_db', 'mean_ssim', 'mean_ldr_flip', 'mean_silhouette_xor_fraction')


def sha256(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def bootstrap_mean_ci(values, seed=20261217, draws=20000, geometric=False):
    x = np.asarray(values, dtype=np.float64)
    if geometric:
        x = np.log(x)
    rng = np.random.default_rng(seed)
    indices = rng.integers(0, len(x), size=(draws, len(x)))
    means = x[indices].mean(axis=1)
    if geometric:
        means = np.exp(means)
    return [float(v) for v in np.quantile(means, [0.025, 0.975])]


def json_safe(value):
    if isinstance(value, dict):
        return {key: json_safe(item) for key, item in value.items()}
    if isinstance(value, list):
        return [json_safe(item) for item in value]
    if isinstance(value, (float, np.floating)) and not np.isfinite(value):
        return 'Infinity' if value > 0 else ('-Infinity' if value < 0 else 'NaN')
    return value

def main():
    manifest_path = RUN / 'gpu_inputs_manifest.json'
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    manifest_by_key = {(r['asset'], r['method']): r for r in manifest}
    rows = []
    reports = []
    for asset in ASSETS:
        path = CAPTURE / f'{asset}_source_ref.json'
        report = json.loads(path.read_text(encoding='utf-8'))
        if report.get('status') != 'hardware_multiview_quality_floor_calibration':
            raise ValueError(f'{asset}: incomplete capture')
        if len(report.get('eyes', [])) != 3:
            raise ValueError(f'{asset}: unexpected view count')
        summaries = {r['label']: r for r in report['summaries']}
        if tuple(summaries) != EXPECTED_LABELS:
            raise ValueError(f'{asset}: unexpected arm order {tuple(summaries)}')
        faces = {summaries[name]['faces'] for name in EXPECTED_LABELS}
        if len(faces) != 2 or any(summaries[name]['faces'] != summaries['meshoptimizer']['faces']
                                  for name in ('wild_mesh', 'current_manymesh')):
            raise ValueError(f'{asset}: simplified face budgets differ')
        for method in EXPECTED_LABELS:
            manifest_method = 'current' if method == 'current_manymesh' else method
            input_path = ROOT / manifest_by_key[(asset, manifest_method)]['ply']
            if sha256(input_path) != manifest_by_key[(asset, manifest_method)]['sha256']:
                raise ValueError(f'{asset}/{method}: PLY hash changed')
            if summaries[method]['mesh_sha256'] != manifest_by_key[(asset, manifest_method)]['sha256']:
                raise ValueError(f'{asset}/{method}: captured mesh hash mismatch')
        wild = summaries['wild_mesh']
        meshopt = summaries['meshoptimizer']
        row = {
            'asset': asset,
            'faces': int(wild['faces']),
            'wild_mesh_gpu_p50_ms': float(wild['p50_gpu_ms']),
            'meshoptimizer_gpu_p50_ms': float(meshopt['p50_gpu_ms']),
            'wild_over_meshoptimizer_gpu_ratio': float(wild['p50_gpu_ms'] / meshopt['p50_gpu_ms']),
            'wild_minus_meshoptimizer': {
                'psnr_db': float(wild['mean_psnr_db'] - meshopt['mean_psnr_db']),
                'ssim': float(wild['mean_ssim'] - meshopt['mean_ssim']),
                'ldr_flip': float(wild['mean_ldr_flip'] - meshopt['mean_ldr_flip']),
                'silhouette_xor_fraction': float(wild['mean_silhouette_xor_fraction'] - meshopt['mean_silhouette_xor_fraction']),
            },
        }
        rows.append(row)
        reports.append({'asset': asset, 'capture_sha256': sha256(path), 'capture': report})

    deltas = {key: [r['wild_minus_meshoptimizer'][key] for r in rows]
              for key in ('psnr_db', 'ssim', 'ldr_flip', 'silhouette_xor_fraction')}
    ratios = [r['wild_over_meshoptimizer_gpu_ratio'] for r in rows]
    aggregate = {
        'assets': len(rows),
        'gpu_ratio_geometric_mean': float(np.exp(np.mean(np.log(ratios)))),
        'gpu_ratio_geometric_mean_asset_bootstrap_95pct_ci': bootstrap_mean_ci(ratios, geometric=True),
        'assets_at_least_5pct_faster': int(sum(x <= 0.95 for x in ratios)),
        'assets_faster': int(sum(x < 1.0 for x in ratios)),
        'paired_mean_deltas': {
            metric: {
                'mean': float(np.mean(values)),
                'asset_bootstrap_95pct_ci': bootstrap_mean_ci(values),
                'wins': int(sum(v > 0 if metric in ('psnr_db', 'ssim') else v < 0 for v in values)),
            } for metric, values in deltas.items()
        },
        'frozen_gate': {
            'gpu_ratio_geometric_mean_max': 0.95,
            'assets_at_least_5pct_faster_min': 6,
            'minimum_quality_deltas': {'psnr_db': -0.10, 'ssim': -0.001,
                                       'ldr_flip': -0.0001, 'silhouette_xor_fraction': -0.0001},
        },
    }
    gate = (aggregate['gpu_ratio_geometric_mean'] <= 0.95
            and aggregate['assets_at_least_5pct_faster'] >= 6
            and aggregate['paired_mean_deltas']['psnr_db']['mean'] >= -0.10
            and aggregate['paired_mean_deltas']['ssim']['mean'] >= -0.001
            and aggregate['paired_mean_deltas']['ldr_flip']['mean'] <= 0.0001
            and aggregate['paired_mean_deltas']['silhouette_xor_fraction']['mean'] <= 0.0001)
    output = {
        'status': 'complete',
        'protocol_sha256': sha256(ROOT / 'tools/mmtrain/WILD_MESH_GPU_RECHECK_PROTOCOL_20261217.md'),
        'aggregator_sha256': sha256(Path(__file__)),
        'input_manifest_sha256': sha256(manifest_path),
        'driver': reports[0]['capture']['adapter'],
        'capture_settings': {'size': reports[0]['capture']['size'], 'eyes': reports[0]['capture']['eyes'],
                             'frames': reports[0]['capture']['frames'], 'batches': reports[0]['capture']['batches'],
                             'msaa': 4},
        'metric_definition': 'Each simplified candidate is compared to the same normalized full-source render per asset/view; reported paired deltas are Wild Mesh minus meshoptimizer after averaging its three views within each asset.',
        'aggregate': aggregate,
        'decision': 'pass' if gate else 'fail',
        'per_asset': rows,
        'raw_captures': reports,
        'known_environment_warning': 'The workstation Python emitted a SciPy warning that detected NumPy 2.5.4 is outside the declared <2.5 range; PSNR, FLIP, silhouette and GPU timing do not depend on SciPy SSIM. SSIM is reported as a diagnostic and should be recomputed in a pinned compatible environment before relying on that metric.',
    }
    out = ROOT / 'tools/mmtrain/wild_mesh_gpu_recheck_20261217.json'
    out.write_text(json.dumps(json_safe(output), indent=2, allow_nan=False) + '\n', encoding='utf-8')
    print(json.dumps({'decision': output['decision'], 'aggregate': aggregate,
                      'output': str(out), 'bytes': out.stat().st_size}, indent=2))

if __name__ == '__main__':
    main()
