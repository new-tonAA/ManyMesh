# Quality-floor and cost screen against meshoptimizer

This is a post-capture gate applied to the frozen Iris Xe/D3D12 development
receipt. It is not a new method, a phone result, or a SIGGRAPH contribution
claim.

## Frozen gate

The baseline is the whole-mesh `meshopt-msaa4` arm from the compact capture.
A candidate must be at least 5% faster in median GPU-pass time and stay within
all four fixed quality margins:

- PSNR: no worse than **0.10 dB**;
- SSIM: no worse than **0.001**;
- LDR-FLIP: no worse than **0.0001**;
- silhouette XOR: no worse than **0.0001** fraction of pixels.

The development advancement rule requires at least two passing views in at
least two layouts. The three mixed-detail arms are conventional controls, not
new ManyMesh methods.

## Result

None of the mixed-detail candidates passed a paired quality-and-cost view:

| Candidate | Median cost / meshopt | Paired passing views | Decision |
|---|---:|---:|---|
| mix10-msaa4 | 2.724x | 0/9 | Close |
| mix20-msaa4 | 2.467x | 0/9 | Close |
| mix30-msaa4 | 1.879x | 0/9 | Close |

The earlier source-MSAA comparison made some mixed arms look eligible because
they were close to the much slower full-source renderer. That is not the
strong-baseline comparison required by the research gate. Against meshopt,
all three are slower, so their image scores are not a performance win.

The same receipt shows `cluster2-msaa4` can be faster and higher quality than
whole-mesh meshopt in this development scene, but cluster2 is the unmodified
official clustered-LOD control itself. It is retained as evidence that the
baseline is strong, not claimed as a ManyMesh contribution.

## Scope and limitations

- Nine reused views in three overlapping development layouts; no held-out
  confirmation set.
- GPU timestamp is an offscreen pass, not complete frame time, CPU selection,
  loading, presentation, or power.
- Iris Xe/D3D12 desktop only; no mobile or tile-GPU claim.
- The screen evaluates existing controls and does not implement the proposed
  quality-constrained selector.

## Reproduction and hashes

```powershell
python tools/mmtrain/analyze_quality_cost_floor_screen.py `
  --output out/quality-cost-floor-screen-meshopt-20261203.json
```

| Artifact | SHA-256 |
|---|---|
| Analyzer | `6067abfd6d5ec19288c8e211c8afbe1e37d4cdef11ecefb21fe7a48aeb72bab0` |
| Analysis JSON | `ee527164a31859e55a2f1ca8111e1b7b44ff0549c99d8b6cc01d028eda1635e3` |

