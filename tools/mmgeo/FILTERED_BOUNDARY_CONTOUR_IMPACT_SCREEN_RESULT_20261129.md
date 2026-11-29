# Filtered-boundary contour-impact sample screen

Status: **failed the frozen proxy-fidelity gate.** Geometry-guided candidate
sampling produced varied errors in only one of three fixed views. The selected
proxy candidate had zero measured silhouette error, but so did the ordinary
CornerSimplifier-priority choice. This is not evidence of a method or quality
gain; close this proxy configuration on this asset.

## Frozen inputs and audit

The test used the reused Poly Haven `crystalline_iceplant` source with 13,094
triangles and an initial capture of 21,314 CornerSimplifier candidates. The
geometry-only selector grouped candidates by original simplifier-priority
quartile and selected four per quartile with the largest summed projected
movement where affected faces touch a front/back or open-boundary contour in
three fixed views. It did not read image scores. The selection was frozen
before scoring. See the [protocol](FILTERED_BOUNDARY_CONTOUR_IMPACT_SCREEN_PROTOCOL_20261129.md).

Fourteen of the 16 selected candidates passed the pre-image geometry gate.
Each eligible collapse removed exactly two faces, preserved the directed
boundary, passed duplicate/nonmanifold/orientation/degenerate checks, and had
minimum signed normal ratio >= 0.20. The other two candidates were excluded
by this predeclared gate and were not replaced.

The geometry audit and the image scorer both used the original 16 selected
IDs. Quality ranking filtered to the same 14 eligible candidates on every
view. Raster settings were 128x128 orthographic silhouette, 3x supersampling,
Gaussian sigma 0.9, and angles 0.2, 1.7, and 3.4 radians. The primary proxy was
the frozen 16-frequency filtered-silhouette spectrum; 8/32/64 frequencies
were diagnostics only.

## Result

| View angle | Eligible candidates | Unique exact filtered SSE | Proxy Spearman rho | Proxy regret vs. sampled oracle | Priority regret | Gate |
| ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 0.2 | 14 | 1 | Undefined (constant target) | 0% | 0% | Fail: no ranking signal |
| 1.7 | 14 | 1 | Undefined (constant target) | 0% | 0% | Fail: no ranking signal |
| 3.4 | 14 | 3 | 1.000 | 0% | 0% | Rank/regret pass |

The frozen candidate sample therefore has exact SSE range `[0, 0]` at 0.2 and
1.7 radians, and `[0, 0.0008567990]` at 3.4 radians. In all three views, the
16-frequency proxy and exact oracle selected candidate **9099**. The original
priority choice was candidate **9999**. Both choices had exact SSE 0.
This result passes the zero-regret and no-worse-than-priority checks but fails
the required rho >= 0.60 in every view because two target rankings are
undefined. It does not pass the conjunction.

The prior uniform-priority-quartile screen also had constant exact errors in
two views. Geometry-only contour-impact stratification did not resolve that
lack of signal, so do not add more candidate-selection variants on this mesh
and these views. This closes the 16-frequency proxy's current real-mesh
feasibility route. It does not invalidate the synthetic residual arithmetic;
it shows that the tested proxy has not demonstrated a useful ranking on this
authored mesh.

## Cost and limitations

- Geometry selection took 8.7 seconds in the Windows Python process; the
  geometry-only topology audit took 4.1 seconds. These are single-run wall
  times, not a speed comparison.
- Across all 16 scored candidates, candidate interval extraction took 7.68,
  14.42, and 14.64 seconds per view. Exact filtered raster evaluation took
  0.65, 1.08, and 1.10 seconds; the 16-frequency feature step took 0.095,
  0.203, and 0.203 seconds. These exclude source capture and are not an
  end-to-end simplifier timing result.
- This is one reused development asset and three correlated orthographic
  views. The score is an opaque silhouette proxy, not full-color PSNR, SSIM,
  LDR-FLIP, perceptual preference, or actual Filament output. There is no
  matched-face QEM/meshoptimizer sequence comparison, hardware-GPU timing, or
  mobile result.
- The scorer emitted a SciPy/NumPy compatibility warning in the Windows
  Python environment. The frozen analyzer was rerun from the authorized WSL
  metrics environment (NumPy 2.5.5, SciPy 1.18.1); all three rho/regret rows
  and the fail decision were identical. The constant-target warning is
  expected for the two views with zero SSE variation.

## Provenance and reproduction

- Frozen protocol SHA-256:
  `0f5170b5709ab04303e40206193ff394f2db39b9938b06451ce1d75dab6303e0`.
- Candidate capture SHA-256:
  `d149b241f52093fc118c3728f0da32b6349f688a577e01f51355cfa269dbab04`.
- Source OBJ SHA-256:
  `c9dbd3d248ae5a4f0b62c056f05f4cccfc0c792f344f1f00cb8b9a0d2efdcd49`.
- Selector script SHA-256:
  `e985a6a024bfcee212810109a14eca52f6edf94a980b581872fd950d46c0d9e9`.
- Sample receipt SHA-256:
  `dc6feb1cd38a2e08b6a08ebe786e5866ec7bc78fc7b0fcaa652acf98cb7ecb7c`.
- Geometry audit script SHA-256:
  `6dd3d9589da54c2b76cc8b83e10079c6b75fc8c36f882f9e86a9fd0969f228be`.
- Geometry audit receipt SHA-256:
  `6a4f7e021378732dd917b0e895f5f3fe80ef11ec6bef72ba57256980117a22d8`.
- Scoring script SHA-256:
  `cbf88d7009f50ea23ba26cd09858c28ce540a915b2b5fce2ca840c58dfa366c6`.
- Analyzer SHA-256:
  `d76c999063c41c7ae1114956dc66c49274cea4cc78aefd3b77553f12f1a86c27`.
- Raw score receipt SHA-256:
  `27aa49c8cdd9e46d6b0a7e4fb9f79cbfe64b958cedc0b466489c95cf9b20b3b5`.
- Gate analysis receipt SHA-256:
  `80db9198ef677ace67d0c95136bd5cfcd650b22f31e2874b6ac7cf6344b51a85`.

The raw receipts are in the ignored local directory
`out/filtered-boundary-real-pool-preflight-20261129/`:
`contour-impact-sample.json`, `contour-impact-geometry.json`,
`contour-impact-scores.json`, and `contour-impact-analysis.json`.
