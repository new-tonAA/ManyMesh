# Mesh/raster cooperation: fragment-transaction experiment

Date: 2026-11-14. Research hypothesis, not a novelty claim or SIGGRAPH readiness evidence.

## Implemented mechanism

`transactional_raster.py` implements per-tile fragment lists with stable triangle IDs and ALL
sampled depth layers. An edit removes fragments from affected faces and rasterizes replacement
faces; only queried tiles are resolved. It supports actual commit, immediate undo, and version
checks rejecting stale/foreign proposals. Retained transactions use copy-on-write tile arrays.
This is a sampled depth/coverage mechanism, not full material shading or continuous visibility.

Seven tests pass, including hidden-layer recovery through 20 layers, equal depth, movement across
tiles, stale/foreign transactions, multi-edit sequences and random sequential edits/undo checked
against a separately implemented complete rasterizer. Undo is only permitted for the most recent
commit, not arbitrary history replay. Full multi-level mesh topology state is NOT managed here.

## Stronger baseline

`benchmark_fragment_transactions.py` compares against a spatially indexed patch redraw. An index
returns all unchanged occluders intersecting the patch; affected/new faces are explicitly included.
Both methods use identical geometry, sample grid, filter and patch. Four timed repetitions use
alternating execution order after warm-up. Reference/full-frame validation is outside timings.
Camera changes rebuild both index/cache; no free cross-frame cache reuse is assumed.

Candidate geometry is from existing Corner capture and the previously fixed real-asset trajectory.
The Python stateful code is an executable research mechanism, not a production C++ implementation.

## Ten-candidate batches: failed amortization

Six camera frames per asset, ten candidates each. 180 comparisons passed with maximum image
residual discrepancy 1.43e-16; real-candidate commit/undo checks also passed.

| Asset | Median query speedup | Setup-inclusive batch speedup | Median cache setup | Persistent arrays |
|---|---:|---:|---:|---:|
| Torus | 3.93x | 0.87x | 82.84 ms | 1.77 MiB |
| Monkey | 37.44x | 0.69x | 863.89 ms | 1.54 MiB |
| Pirate | 14.75x | 0.97x | 285.61 ms | 1.36 MiB |

At ten candidates, ALL assets are slower after setup. The estimated break-even is 12.2, 13.7,
10.4 candidates respectively. This is an estimate from these candidates, not a measured universal
threshold. A separate 48-distinct-candidate batch experiment is required to test it.

Memory numbers exclude Python dictionary/set/object overhead, raster temporaries, source geometry
and histories retained by the caller. Depth complexity is unbounded; never claim hard memory bounds.
Timing is Python CPU, not GPU, mobile or whole-frame rendering. Commit/undo times are separately
recorded, not included in query batch figures.

## Forty-eight distinct candidates per frame (preliminary cost accounting)

The larger batch ran 288 real candidates per asset over the same six cameras. All sampled outputs
and commit/undo checks agreed with indexed redraw (largest residual discrepancy 3.99e-16).
Initial setup-inclusive batch ratios were 2.36x / 3.05x / 4.91x for Torus / Monkey / Pirate.
However, review found first full-cache resolve time was not included. These figures are preliminary,
not final end-to-end results. The implementation now records initial resolve, and distinguishes an
already-available reference image from from-scratch rendering. Corrected runs are pending.

## Corrected initialization accounting

`out/fragment-transactions-cost-audit/summary.json` includes initial full-cache resolve. For 48
candidates/frame, existing-reference batch speed ratios are **2.20x / 3.05x / 4.84x** (Torus /
Monkey / Pirate). From scratch, including the baseline's original image render, ratios are
2.52x / 3.70x / 5.40x. Corrected break-even counts are about 13.5 / 14.6 / 8.2. These remain
Python batch evaluation measurements, not renderer or simplifier frame speedups.

## Actual mesh operations, not only candidate evaluation

`simplify_with_fragment_cache.py` executes six collapses per view, maintains cumulative image
residuals, and writes edited OBJ meshes. Candidates whose original one-ring support touches a
previously edited one-ring are invalidated. This conservative rule preserves initial local
candidate assumptions, but is not a general legality update system or global self-intersection
proof. Every commit sequence is checked against independently rasterized actual output geometry.

All 18 asset/view pairs reached equal budgets (12 fewer triangles than source). Cumulative image
selection beat original Corner ordering within the SAME limited candidate pool in all 18 cases.
Summed coverage+depth SSE (Corner ordering -> cumulative):

- Torus: 0.0278098 -> 0.000257328.
- Monkey: 0.00145081 -> 1.88904e-7.
- Pirate: 0.00156268 -> 1.30323e-9.

These dramatic ratios are against nearly zero errors at tiny reductions; they are NOT perceptual
quality improvements of the same magnitude. Both policies operate a capture-derived restricted
pool, not the full production Corner algorithm. They both use cache machinery for output checking;
the recorded Corner timing is therefore not production Corner throughput. Cumulative-policy
median time is about 0.61 / 1.24 / 0.71 seconds. No realtime, high-reduction, material or temporal
stability result follows. This experiment establishes a working strong image-driven baseline,
not a novel method. Artifacts: `out/fragment-batch-simplify/`.

## Twenty-four-collapse follow-up (2026-12-15)

The same frozen six-view candidate pools were replayed with `--steps 24` to determine whether the
six-collapse signal persists beyond a tiny prefix. At each frame the output OBJ was independently
rerasterized by the script and checked against the incremental fragment cache; the maximum residual
disagreement was `4.84e-16`. The equal-budget comparison is eligible on all six Monkey and Pirate
frames, but on **zero of six Torus frames**: the conservative support-conflict rule exhausted
different numbers of candidates in the two policies (15–20), so Torus is reported as a
budget-eligibility failure and excluded from quality ranking.

| Asset | Equal-budget frames | Faces per output | Mean filtered coverage + depth SSE, Corner → cumulative | Cumulative / Corner | Total measured CPU seconds, Corner / cumulative |
|---|---:|---:|---:|---:|---:|
| Monkey | 6/6 | 15,696 (source 15,744) | 0.0174939 → 0.00000935771 | 0.000535 | 6.919 / 15.353 |
| Pirate | 6/6 | 4,962 (source 5,010) | 0.455896 → 0.0833900 | 0.183 | 3.143 / 10.171 |
| Torus | 0/6 | 1,112–1,122, unequal by policy | Not ranked | — | 1.262 / 5.923 |

This is a **single-view-per-output, geometry-only proxy**: 128² output, 3× sampled raster,
Gaussian filtering (`sigma=0.9`), and summed coverage/depth squared error. The geometry is separately
optimized for each camera frame; it is not one mesh that passes a six-view test. It reports no
color PSNR, SSIM, LDR-FLIP, LPIPS, held-out view, or perceptual judgment. A same-view meshoptimizer comparison is recorded below.
The apparent loss reductions therefore show only that exact cumulative image-space scoring can
outperform Corner's ordering inside this restricted pool on these fixed views. They do not establish
general image quality or a new method. Cumulative selection costs about 2.22× Corner time on Monkey
and 3.24× on Pirate in this one, non-interleaved Python run; timing is exploratory and not a
production throughput comparison.

Reproduction commands:

```powershell
python -I tools/mmgeo/simplify_with_fragment_cache.py out/fragment-transactions-cost-audit/monkey.json out/filter-real-candidates/monkey.json --steps 24 --out out/image-loss-depth-24/monkey.json
python -I tools/mmgeo/simplify_with_fragment_cache.py out/fragment-transactions-cost-audit/pirate.json out/filter-real-candidates/pirate.json --steps 24 --out out/image-loss-depth-24/pirate.json
python -I tools/mmgeo/simplify_with_fragment_cache.py out/fragment-transactions-cost-audit/torus.json out/filter-real-candidates/torus.json --steps 24 --out out/image-loss-depth-24/torus.json
```

The script SHA-256 is `5d518c0b8ece873a14b8bb5f55e8a94dae92f2d59b195955c91eaec89f7754a7`.
Input report/capture SHA-256 pairs are Monkey (`dabe05a7a0080e69e948470eca2cc0dad59ff8c841f5e6b48d224a1086073a62`,
`a4e80d9cdb7ed979faa66002f80be8ab7428d1ae56ee245f2d8170ef4a012a88`), Pirate
(`9db6c19bd81421cb6f0f554fc543e447665bcf37972a39a247932c1b2efc4e25`,
`e63ec2f6749ccceb168cc2135467e643715e10afc838c3e1b9e3a91fa7681d28d`), and Torus
(`36b5cc07196eb53d6885d42fa58b9eae6844174d12e329fcfef4f15abfed3c76`,
`091a30aba8a3d09db01de91bfc537b7d73a42550d6b350c3f976d9e723644c31`). The
machine-readable output hashes are Monkey `f583e25d403fbde6f1a952ae9afe58df34f1f2d5200f598c234fc4383e7ad31b`,
Pirate `0a1828d21daf0054995109828c2bbed7121433d6375354a34607ac0612d38ff2`, and Torus
`ce996ed8b7c3d02ee6acf38ffae21d3b4c7caec6ea08ff85f7f4e729c6944300`.

## Evidence and source

- `out/fragment-transactions/{torus,monkey,pirate,summary}.json`
- `tools/mmgeo/test_transactional_raster.py`
- `tools/mmgeo/benchmark_fragment_transactions.py`
- `tools/mmgeo/summarize_transactions.py`

Input report and implementation hashes are recorded; setup and raster correctness are verified in
all frames. No visual difference is expected when the sampled outputs agree. Faster evaluation
alone does not prove better mesh quality or new algorithmic contribution.

## Novelty gate

Multi-layer fragment buffers, incremental redraw and image-driven simplification already exist.
Targeted independent full-text review of Lindstrom–Turk 2000 §4.2.3 found an explicit description
of object buffers retaining all depth layers to undo old triangles, reveal occluded surfaces and
render replacement triangles. Their actual implementation instead uses hardware local redraw
with row/column triangle-ID buckets. Thus BOTH mechanisms compared here are already discussed by
that work. Object buffers are attributed there to Atherton 1981; that earlier full text was not
verified in this session. Do not confuse object buffers with Mark–Proudfoot F-buffers.

**Decision: reject fragment transactions as the proposed independent SIGGRAPH contribution.**
Keep this implementation only as a strong executable baseline. Version checks, tile organization
and ordinary transactional bookkeeping do not rescue novelty. No production default was changed.

Sources: [Lindstrom–Turk 2000](https://faculty.cc.gatech.edu/~turk/my_papers/image_simp_tog2000.pdf),
[Atherton publication entry](https://doi.org/10.1145/800224.806816).

## Exact-face meshoptimizer head-to-head (2026-12-15)

The three policies were rerendered against the same original capture, camera, raster, and filtered
coverage/depth SSE. The meshoptimizer WASM helper was given projected source positions and the
same face target as the two 24-collapse outputs. All six frames per asset reached the exact target
face count. This remains only a geometry proxy at the six optimization views; it is not color
quality, held-out generalization, or a throughput comparison.

| Asset | Target faces | Corner mean SSE | Cumulative mean SSE | meshoptimizer mean SSE |
|---|---:|---:|---:|---:|
| Monkey | 15,696 | 0.0174939 | 0.00000935771 | 0.0 |
| Pirate | 4,962 | 0.455896 | 0.0833900 | 0.000295994 |

At this near-source retention (99.7% for Monkey, 99.0% for Pirate), meshoptimizer matches the
raster reference exactly on every Monkey view and within 0.00178 SSE on Pirate's worst view. It is
better than cumulative image scoring on every matched view in both assets. The earlier result
therefore does **not** beat a strong same-budget baseline; it only beats Corner's fixed priority
ordering inside a restricted candidate pool. This negative result closes that small-pool signal as
evidence for the proposed method. The shallow reduction also does not answer whether image-loss
fitting helps at substantially lower retention.

Machine-readable per-frame values are archived at
`tools/mmgeo/benchmark_data/meshopt-head-to-head-2026-12-15.json`. Recompute the final comparison with
`python -I tools/mmgeo/compare_image_loss_meshopt.py --out out/image-loss-depth-24/meshopt-head-to-head.json`.
The driver calls the pinned Node helper and raster protocol listed above. Its SHA-256 is
`a9876f626da778977a781e9a205fa1209151ca0c335ccc89e4e33ec855f9b184`; the regenerated JSON
SHA-256 is `f1bc1cccb6c80884e1e57e8753f4588d3b3e71448dfe446b5925b7fdda0b3e6d`. Source
capture/report hashes are listed above.

Reproduction requires the matching local `out/` artifacts: the two source reports and captures,
plus the 24-collapse `monkey-<frame>-{corner,cumulative}.obj` and
`pirate-<frame>-{corner,cumulative}.obj` outputs. These generated files are excluded from Git;
their source report/capture hashes are recorded above, but the OBJ output hashes are not yet
archived. The checked-in JSON preserves every comparison value, but a clean checkout cannot
recompute this experiment without those generated inputs. Do not treat this as a fully packaged
benchmark dataset.
