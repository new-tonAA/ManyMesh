# Attribute-preserving FSR1 directional estimator gate

Status: frozen before candidate probe capture. This is a development feasibility
test, not an image-quality comparison, confirmation study, mobile result, or
novelty claim. It replaces the earlier Poly Haven capture set because the old
candidate writer dropped UV, normal, and material records.

## Bound prerequisites

- Geometry receipt:
  `filament_fsr1_attribute_preserving_preflight_20261128_V2.json`, SHA-256
  `4ea2e52aaa2606210d5874d72c8fdde55d7c03b203efb219bc76a309d291cbda`.
  Status is `attribute_preserving_geometry_pass`; all five arms have 32
  serialized signed pairs. Positions are serialized to the original OBJ while
  UV/material records are retained and face normals are recomputed. Locks,
  face indices, finite positions, displacement caps, and oriented normal floors
  were checked after serializing and re-reading each OBJ. Use each direction's
  `adjusted_epsilon`; do not substitute the original epsilon from its NPZ.
- Fresh source/base capture receipt:
  `filament_fsr1_attribute_preserving_base_capture_20261129.json`, SHA-256
  `c957cf45f57d73b9b867459c5dc87c26356e51441fab2269aa7eb04fa74fdfab`.
  Status is `fresh_base_parity_pass`; all five arms pass CPU FSR1 versus
  captured Filament FSR1 parity. Source-reference frames and all base inputs
  and outputs were freshly captured with the same renderer and camera rings.
- Renderer: WSL `ManyMesh-Ubuntu-D`, `mm_bench` SHA-256
  `955adc3f4aebe0c2c9765725dc06d44f9ee50bf0304d5554270103809a41ce31`, Vulkan,
  4x MSAA, fixed timestep `0.0166667`, no shadows. This machine's current path
  runs under Vulkan llvmpipe; it is CPU software-renderer evidence.

The five arms are Thingi10K item 84736 MMLG and meshoptimizer at 5,290 faces,
and Poly Haven `crystalline_iceplant` MMLG, meshoptimizer, and boundary-locked
QEM at 6,546 faces. The reference is the separately captured original full
source mesh for each asset, not the DAG's full-detail cut. These are reused
development assets, not independent asset confirmation.

## Captures and metrics

For each of 5 arms × 32 directions × 2 signs, capture the exact frozen
attribute-preserving OBJ at 320x180 with 4x MSAA, then capture the same mesh
through Filament FSR1 EASU/RCAS at 640x360. Each invocation renders the pinned
12-view camera ring. The source-reference images and base images are read from
the new fresh paired capture receipt above. Only views 0–7 may be opened or
scored. Views 8–11 are not used for any statistics.

At each direction midpoint, evaluate the CPU FSR1 loss gradient against the
fresh full-source reference and project it onto the centered low-resolution
input secant. Compare that prediction to the finite difference of the actual
Filament FSR1 output loss. Average the eight training-view derivatives within
each direction. Require every arm independently to meet all three gates:

- Spearman rho >= 0.50 over 32 directions.
- 2,000-resample direction bootstrap 95% lower bound > 0, using seed
  `20261215`.
- Direction sign agreement >= 70%.

Do not build or inspect optimizer updates unless all five arms pass. A pass only
means that this CPU FSR1 gradient is a usable directional estimator for the
frozen geometry under these training views. It does not establish that an
optimizer improves held-out image quality or beats simplification baselines.

## Runner and outputs

Runner: `capture_fsr1_attribute_preserving_direction_gate.py`. It writes
candidate captures to
`out/fsr1-attribute-preserving-captures-20261129/direction_v1/` and a receipt
to `filament_fsr1_attribute_preserving_direction_gate_20261129.json`. The
receipt binds this protocol, geometry and fresh-base receipts, exact variant
hashes, renderer binary, camera manifests, commands, and captured frame hashes.
Partial captures are resumable only when the bound inputs and existing frame
hashes match.
