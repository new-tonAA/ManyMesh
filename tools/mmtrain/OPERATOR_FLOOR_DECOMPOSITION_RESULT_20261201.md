# Operator-floor decomposition on Iris Xe FSR1

Status: **the standard full-resolution reference measures the upscaler, not the
LOD.** Under half-resolution 4x MSAA plus Filament FSR1, the operator's own error
against the full-resolution reference is 22x to 406x the LOD-induced error (median
113x, 21 of 21 assets). The operator still carries most of the LOD signal: against
an operator-consistent reference it keeps 68%-91% of the native cross-method
magnitude and 90%-100% of the sign. This is a measurement and protocol result on
a reused development cohort, not a method, novelty, or quality-win claim.

## Question and frozen design

The prior receipt reported an "operator interaction" of +3.989 dB (ManyMesh minus
QEM) and +6.849 dB (minus meshoptimizer) when moving from full-resolution 4x MSAA
to half-resolution FSR1, and that number was read as the operator favouring
ManyMesh. The raw arm means instead collapse: 50.02 / 54.14 / 56.67 dB natively
versus 27.364 / 27.368 / 27.375 dB through FSR1.

The [frozen protocol](OPERATOR_FLOOR_DECOMPOSITION_PROTOCOL_20261201.md) decomposes
the standard error exactly. With `R_full` the full-detail source rendered at output
resolution with 4x MSAA, `F_ref` the same source rendered at half resolution with
4x MSAA plus FSR1, and `F_c` a candidate through the same operator:

```
e_floor = F_ref - R_full          e_lod = F_c - F_ref
e_total = e_floor + e_lod
MSE_total = MSE_floor + MSE_lod + 2*mean(e_floor * e_lod)
```

`MSE_lod` is the operator-consistent residual. The protocol fixed H1 (floor
dominance), H2 (signal preservation), an exact reproduction check against the
bound prior receipt, and the decision branches before any image was scored.

## Capture verification

One session, one pinned binary
(`23276d04...bce620fbc14`, source `19bcb6d9...f5a8414f`), 8 arms on all 21
assets, both frozen distances, 12 views: 336 renderer runs and 4,032 PNGs on
`D3D12 (Intel(R) Iris(R) Xe Graphics)`. Every geometry export hash, camera
manifest, and per-arm camera hash was re-verified; all arms for a given asset and
distance share one camera manifest. The decomposition algebra closes to a maximum
relative residual of 5.7e-16.

Reproduction against the bound prior receipt covered 1,512 view/arm pairs
produced by a different build: **mean absolute PSNR difference 0.00214 dB, maximum
0.215 dB** (`status: pass`). Cross-build rendering is therefore consistent at the
metric level.

## Results

Cohort means over 504 views. `PSNR_floor` is `F_ref` against `R_full`; `PSNR_lod`
is each candidate against `F_ref`; `PSNR_standard` is each candidate against
`R_full`, the number the prior protocol scored. The last column is the cohort-mean
ratio; the per-asset distribution is reported under H1.

| Geometry | PSNR_floor | PSNR_lod | PSNR_standard | MSE_floor / MSE_lod |
|---|---:|---:|---:|---:|
| ManyMesh | 26.779 | 43.402 | 26.769 | 46 |
| QEM | 26.779 | 46.923 | 26.774 | 103 |
| meshoptimizer | 26.779 | 48.269 | 26.782 | 141 |

**H1 (floor dominance) passed.** Per-asset median of `MSE_floor / MSE_lod` is
113.1 (range 22.0 to 406.0); all 21 assets exceed 10, and the equal-source-group
bootstrap mean is 137.2 [100.9, 174.1].

**H2 (signal preservation) passed.** Operator-consistent magnitude relative to
native:

| Pair | Native delta | Standard delta | Consistent delta | Compression | Preservation | Sign agreement |
|---|---:|---:|---:|---:|---:|---:|
| ManyMesh - QEM | -4.230 dB | -0.0001 dB | -3.832 dB | 65x | 0.906 | 20/21 assets |
| ManyMesh - meshopt | -6.757 dB | -0.0243 dB | -5.506 dB | 131x | 0.815 | 21/21 assets |
| QEM - meshopt | -2.527 dB | -0.0241 dB | -1.674 dB | 81x | 0.680 | 19/21 assets |

Compression is the ratio of mean absolute deltas (native over standard);
preservation is `|consistent mean| / |native mean|`. Sign agreement counts assets
whose 24-view mean delta keeps the native sign.

The cross term is small but systematically negative: its share of
`MSE_floor + MSE_lod` is -0.0271 [-0.0392, -0.0182]. Because the floor is two
orders of magnitude larger than the LOD term, this means the LOD error is
anti-aligned with the operator floor and partly cancels it; for ManyMesh the cross
term is about -0.9x `MSE_lod`. The consequence is perverse: in 251, 243, and 278
of 504 views (ManyMesh, QEM, meshoptimizer) a 50%-face simplified mesh scores a
*higher* standard PSNR than the full-detail source itself.

### The standard metric does not preserve the ranking

Aggregating each asset's 24 views and ordering the three simplifiers:

- standard post-FSR metric: identical 3-way order in **5 of 21 assets**, pairwise
  sign agreement **50.8%** (chance);
- operator-consistent metric: identical order in **18 of 21 assets**, pairwise
  sign agreement **95.2%**.

LDR-FLIP shows the same inversion. Cohort mean standard FLIP is 0.02428 / 0.02439
/ 0.02438 for ManyMesh / QEM / meshoptimizer (operator floor 0.02440), making
ManyMesh appear *best*; natively ManyMesh is worst at 0.001335 versus 0.001009 and
0.000798, and the operator-consistent values 0.003538 / 0.002601 / 0.002314
restore that order. FLIP is not algebraically decomposable and is reported
descriptively only.

### Per-view detectability

Post-hoc, from the same capture ([derived receipt](operator_floor_decomposition_20261201_DERIVED.json)):

| Pair | Metric | Median per-view SNR | Median views for 80% power | Per-view sign agreement |
|---|---|---:|---:|---:|
| ManyMesh - QEM | native | 3.83 | 0.5 | 0.97 |
| | standard | 0.44 | 41 | 0.62 |
| | consistent | 2.93 | 0.9 | 0.94 |
| ManyMesh - meshopt | native | 6.01 | 0.2 | 1.00 |
| | standard | 0.45 | 39 | 0.68 |
| | consistent | 4.00 | 0.5 | 0.99 |
| QEM - meshopt | native | 2.55 | 1.2 | 0.91 |
| | standard | 0.09 | 905 | 0.58 |
| | consistent | 1.56 | 3.2 | 0.84 |

At the individual-view granularity used by per-view and per-image optimizers, the
standard post-FSR difference between two geometries is below its own across-view
scatter by a factor of 2 to 11, and its sign is at or near chance.

## Interpretation

Three statements are now supported for this renderer, upscaler, view set, and
cohort.

1. **The reported operator interaction is an arithmetic restatement of the native
   ranking.** On the bound prior receipt, `corr(interaction, -native delta)` is
   1.0000 and 0.9999, and the reconstruction residual never exceeds that pair's
   largest single FSR delta (0.056 dB vs QEM, 0.081 dB vs meshoptimizer, against
   mean absolute FSR deltas of 0.023 and 0.025 dB). The operator did not favour
   ManyMesh; it removed the *penalty* by removing nearly all sensitivity.
2. **The operator is not destroying LOD information.** Against its own reference it
   retains 68%-91% of the native magnitude and 90%-100% of the sign. The earlier
   per-pixel decorrelation result is therefore about *where* error lands, not about
   the operator erasing LOD differences. This closes the reading that the operator
   attenuates LOD signal beyond use.
3. **The standard full-resolution reference is the wrong target.** It compares a
   reconstructed image with a non-reconstructed one. Across the 63 asset and
   simplifier pairs, the ratio of summed floor MSE to summed total MSE
   ranges from 97.87% to 101.16% (median 99.99%). The negative cross term
   can make the ratio exceed 100%. The ranking matches the native order in
   five of 21 assets. Report the full-resolution-reference score as end-to-end
   output fidelity and the operator-consistent score as a separate measure of
   LOD fidelity.

This also reframes the closed optimizer line. Those studies trained and scored
against the standard total, whose LOD term is a small, negatively-signed
component of a much larger floor. Descending that total is compatible with
worsening true LOD fidelity, which is what the held-out regressions showed. The
failure is consistent with a mis-specified objective rather than with a proven
inability of hierarchy-aware fitting.

## Decision

The frozen decision rule for H1 and H2 passing was: close the
"operator-destroys-signal" reading, keep the metric-composition result, and
re-target the research question toward base cut quality rather than operator-aware
fitting. That is the recorded decision.

The reason is arithmetic. ManyMesh's unoptimized cut is 4.23 dB behind QEM and
6.76 dB behind meshoptimizer at exact face count natively, and the operator
preserves most of that gap (3.83 and 5.51 dB consistent). No operator-aware
objective can plausibly recover a 5-7 dB base deficit; the deficit is in the cut.
The next open question is therefore whether the cluster-boundary-locked cut can be
brought to parity or better at equal faces, not whether its LOD error can be
re-weighted through the upscaler.

### Follow-up gate BC-1

The [executed BC-1 protocol](BASE_CUT_BC1_PROTOCOL_20261202.md) adds a paired
same-solver global control, and the [result](BASE_CUT_BC1_RESULT_20261202.md)
reports the measured static seam penalty. The design below records the
original gate proposal.

The 4.23 dB gap survives an operator-consistent reference, and both the ManyMesh
cut and the QEM control already preserve the source boundary, so boundary
preservation alone cannot explain it. The remaining structural candidate is the
cluster partition: every collapse is confined to a cluster, and group boundaries
are locked at each DAG level, which constrains both which edges may collapse and
where new vertices may sit.

Frozen design for BC-1, to be run before any new optimizer:

- **Population and budget:** the same 21 development assets at the same exact
  per-asset face counts, native 4x-MSAA reference, 24 views per asset, scored
  with the existing PSNR/SSIM/LDR-FLIP pipeline.
- **Arms:** (a) current ManyMesh DAG cut; (b) global border-preserving QEM
  (existing control); (c) global QEM with every cluster-boundary vertex and
  boundary edge locked, i.e. the same internal seams hard-constrained; (d) if the
  pipeline exposes it, the same simplifier restricted to the DAG cut's placement
  candidate set.
- **Decision rule:** if (c) closes at least half the (a)-(b) gap (>= 2.1 dB), the
  partition constraint is the dominant cause and the next work is seam-free
  grouping or boundary-cost-aware partitioning. If (c) is within 0.5 dB of (b),
  the cause is the cut's error metric or vertex placement and the DAG is not the
  bottleneck. Anything between is reported as partial and neither branch opens.
- **Rejection and reporting:** equal face count, watertightness, and boundary
  sets are verified per arm before scoring. If the locked control cannot be built
  without leaving cracks or exceeding the face budget, report the arm as
  infeasible and do not substitute a source-relative diagnostic.
- **Limits:** development assets only; no confirmation data; desktop image
  quality only.

This gate is stated here so the next iteration cannot silently re-enter fitting
without first answering where the 4.23 dB lives.

## Limits

One hardware path (Iris Xe D3D12 through WSLg), one upscaler (FSR1 EASU+RCAS
without temporal accumulation), one renderer, fixed views, 640x360, 21 reused
development assets with 16 source groups. The manifest's original `split` string
is stale; this cohort is development data and has already been used, so these are
not independent confirmation and no count here should be read as held-out
evidence. FSR1 without TAA history is the configuration Filament exposes for
upscaling-only dynamic resolution; a temporal path would change both the floor and
the LOD transfer, and is untested. `MSE_lod` is an attribution instrument, not a
deployment metric: a deployed half-resolution pipeline still pays the full
operator floor. Nothing here measures perception, mobile behaviour, temporal
stability, GPU cost, or a quality win for any geometry, and no confirmation asset
was scored.

## Artifacts

- Frozen definition: [protocol](OPERATOR_FLOOR_DECOMPOSITION_PROTOCOL_20261201.md)
- Runner (hashes pinned): [capture and score](run_operator_floor_decomposition_20261201.py)
- Post-analysis: [derived statistics](analyze_operator_floor_decomposition_20261201.py)
- Full per-view receipt: [JSON](operator_floor_decomposition_20261201.json)
- Derived detectability receipt: [JSON](operator_floor_decomposition_20261201_DERIVED.json)
- Bound prior score receipt: [JSON](filament_fsr1_iris_xe_20261129.json)
- Raw capture tree (git-ignored): `out/operator-floor-decomposition-20261201/`
