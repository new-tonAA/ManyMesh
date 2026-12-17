import json
from pathlib import Path
import hashlib
import numpy as np

root = Path('out/wild-mesh-baseline-20261217')
asset_root = Path('out/polyhaven-fresh-asset-pool-20261125')
current_root = Path('out/current-source-actual-face-20261217')
report = json.loads((root / 'report.json').read_text(encoding='utf-8'))
assets = [a['asset'] for a in report['assets'] if a['eligibility']['eligible']]
if len(assets) != 8:
    raise RuntimeError(f'expected 8 frozen eligible assets, got {len(assets)}')
out_root = root / 'gpu-inputs'
out_root.mkdir(exist_ok=True)
manifest = []
for asset in assets:
    source_path = asset_root / 'assets' / asset / 'geometry.obj'
    reference_path = asset_root / 'matched' / asset / 'controls' / 'reference.obj'
    def read_obj(path):
        positions, faces = [], []
        for line in path.read_text(encoding='utf-8').splitlines():
            fields = line.split()
            if not fields: continue
            if fields[0] == 'v': positions.append([float(x) for x in fields[1:4]])
            elif fields[0] == 'f':
                ids = [int(x.split('/', 1)[0]) for x in fields[1:]]
                ids = [i - 1 if i > 0 else len(positions) + i for i in ids]
                for k in range(1, len(ids) - 1): faces.append([ids[0], ids[k], ids[k + 1]])
        return np.asarray(positions, dtype=np.float64), np.asarray(faces, dtype=np.uint32)
    source_positions, _ = read_obj(source_path)
    reference_positions, reference_faces = read_obj(reference_path)
    design = np.column_stack((source_positions, np.ones(len(source_positions))))
    transform, _, _, _ = np.linalg.lstsq(design, reference_positions, rcond=None)
    residual = np.linalg.norm(design @ transform - reference_positions, axis=1)
    singular = np.linalg.svd(transform[:3, :], compute_uv=False)
    if residual.max() > 1e-6 * max(np.linalg.norm(np.ptp(reference_positions, axis=0)), 1e-30):
        raise RuntimeError(f'{asset}: source-to-reference transform residual too large')
    if np.ptp(singular) / np.mean(singular) > 1e-6:
        raise RuntimeError(f'{asset}: source transform is not uniform scale')
    wild = json.loads((root / 'outputs' / f'{asset}.json').read_text(encoding='utf-8'))
    arrays = {
        'source': (reference_positions, reference_faces),
        'meshoptimizer': None, 'wild_mesh': None, 'current': None,
    }
    arrays['wild_mesh'] = (np.asarray(wild['outputPositions'], dtype=np.float64) @ transform[:3, :] + transform[3, :],
                           np.asarray(wild['outputFaces'], dtype=np.uint32))
    for label in ('meshoptimizer', 'current'):
        archive = np.load(current_root / asset / f'{label}.npz', allow_pickle=False)
        arrays[label] = (archive['positions'].astype(np.float64), archive['faces'].astype(np.uint32))
    target_faces = len(arrays['meshoptimizer'][1])
    if any(len(arrays[label][1]) != target_faces for label in ('wild_mesh', 'current')):
        raise RuntimeError(f'{asset}: simplified face counts do not match')
    for label, (positions64, faces) in arrays.items():
        if len(faces) and int(faces.max()) >= len(positions64):
            raise RuntimeError(f'{asset}/{label}: invalid index')
        positions = positions64.astype(np.float32)
        normals = np.zeros_like(positions, dtype=np.float64)
        tri = positions[faces]
        face_normals = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        for corner in range(3): np.add.at(normals, faces[:, corner], face_normals)
        lengths = np.linalg.norm(normals, axis=1)
        valid = lengths > 1e-20
        normals[valid] /= lengths[valid, None]
        normals[~valid] = (0, 1, 0)
        vertices = np.column_stack((positions, normals.astype(np.float32))).astype('<f4')
        binary_faces = np.empty(len(faces), dtype=np.dtype([('count', 'u1'), ('index', '<u4', (3,))]))
        binary_faces['count'] = 3
        binary_faces['index'] = faces
        path = out_root / f'{asset}-{label}.ply'
        header = (f'ply\nformat binary_little_endian 1.0\nelement vertex {len(positions)}\n'
                  'property float x\nproperty float y\nproperty float z\n'
                  'property float nx\nproperty float ny\nproperty float nz\n'
                  f'element face {len(faces)}\nproperty list uchar uint vertex_indices\nend_header\n').encode('ascii')
        path.write_bytes(header + vertices.tobytes() + binary_faces.tobytes())
        manifest.append({'asset': asset, 'method': label, 'faces': len(faces),
                         'vertices': len(positions), 'source_to_reference_max_residual': float(residual.max()),
                         'ply': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
(root / 'gpu_inputs_manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
print(json.dumps({'assets': assets, 'ply_files': len(manifest), 'output': str(out_root)}, indent=2))
