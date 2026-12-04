# Fair-normal global-chain preflight (2026-12-05)

## Decision

**Closed as a quality-preserving cost candidate (0/3 cost passes).** The prior
global-chain screen used an input with missing source normals and therefore
reported a nearly constant 27 dB image. This corrected preflight reruns the
same global simplification path on the frozen `source_fair.ply` inputs with
`attribute-qem=1`, `corner-seam=1`, and the strict topology/attribute gate.
The corrected chain is image-competitive where it reaches a legal cut, but it
does not reach the requested coarse budgets on bronze, and its measured GPU
advantage is below the preregistered 5% cost gate.

## Frozen protocol

- Inputs: the existing fair-normal development PLYs for Chinese cabinet,
  Chinese armchair, and bronze ray; no new asset or view was selected after
  observing results.
- Candidate: `mmgeo --mode chain --levels 8 --ratio 0.8 --attribute-qem 1
  --corner-seam 1 --quality-gate 1 --dump-format ply`.
- Controls: exact-face meshoptimizer v1.3 simplification from the same fair
  source, with source normals copied at surviving vertices.
- Hardware: Intel Iris Xe, D3D12, 256x256, 4x MSAA, three fixed eyes, 16
  frames, three timing batches. The harness reports an offscreen GPU pass and
  submit-and-wait diagnostic, not a complete frame.
- Gate: an eligible pair must have the requested same face count, valid strict
  topology/boundaries, non-inferior PSNR/SSIM/LDR-FLIP/silhouette, and at least
  5% lower GPU-pass time. No pair here is a held-out confirmation result.

## Results

| asset | legal chain output | quality against meshoptimizer | p50 GPU (chain / control) | decision |
|---|---:|---|---:|---|
| Chinese cabinet | 13,566 faces (source 15,668) | chain is pixel-identical to source in the 256x256 harness; control 56.0470 dB, 0.998696 SSIM, 0.000384 FLIP | 0.185755 / 0.186250 ms (-0.27%) | no 5% cost pass |
| Chinese armchair | 2,389 faces (source 2,675) | 52.9481 vs 52.9462 dB; 0.99983459 vs 0.99983456 SSIM; 0.00080479 vs 0.00080422 FLIP; equal silhouette | 0.132057 / 0.132760 ms (-0.53%) | quality mixed, no cost pass |
| Bronze ray | no simplified level accepted | no eligible same-face pair | n/a | budget/eligibility failure |

The cabinet chain's exact source image is reported as infinite PSNR by the
harness because every sampled pixel matched the source; this is not a claim of
infinite generalization quality. Its submit-and-wait diagnostic was 5.7853 ms
versus 5.7073 ms for meshoptimizer, so it was not a complete-cost win either.

The armchair chain's tiny PSNR advantage is accompanied by a slightly worse
FLIP and a sub-percent GPU difference. It is below both the practical metric
margin and the 5% cost gate. Bronze stopped at the source level under the same
strict gate, so relaxing the comparison to a smaller unsafe chain would be an
eligibility failure, not a quality result.

## Reproduction

```text
mmgeo source_fair.ply --mode chain --levels 8 --ratio 0.8 \
  --attribute-qem 1 --corner-seam 1 --quality-gate 1 \
  --dump-format ply --write-dag 0 --write-json 1 --dump-obj 1
```

The raw Iris Xe receipts are retained in:

- `out/chinese-cabinet-global-chain-fair-20261205/hardware.json`
- `out/armchair-global-chain-fair-20261205/hardware.json`

## Limits and next decision

This corrects the missing-normal confound; it does not establish a new
SIGGRAPH method, complete-frame improvement, phone result, or held-out gain.
The global-chain branch remains closed. A future attempt would need a different
hierarchy objective or representation that preserves the legal cut frontier
and produces a measured multi-asset cost reduction, not another error-cap or
normal-policy sweep.
