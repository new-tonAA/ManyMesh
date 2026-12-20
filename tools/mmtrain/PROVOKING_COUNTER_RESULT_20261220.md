# Where the aligned reuse estimate loses its predictive value

The [counter trial](PROVOKING_COUNTER_PROTOCOL_20261220.md) and its
[repeat](PROVOKING_COUNTER_REPEAT_20261220.md) close the 10.67% invocation
target on these fourteen development inputs. The asset-paired reduction
was **5.797%** with a 95% interval of 4.804–6.793% using the modal counts.
The nested method reduced 64-instance draw time by **0.483%** with
an interval from 1.398% faster to 0.420% slower. It misses the 5% gate.
This is a separate Vulkan test. The two previous
[D3D12 trials](PROVOKING_BATCH_RESULT_20261220.md) have no hardware counters.

## Calibration

The original 1,008 instrumented draws passed every unique-corner,
clipper-input and positive-fragment control. G and its duplicate D agreed
on 84/84 single-instance comparisons and 77/84 at 64 instances. **Strict
calibration failed at 64.** The repeat added 10,080 draws with 1/840
and 30/840 duplicate discrepancies respectively. All other calibration
controls held. We retain every observation and do not know the cause.

Of the 5,040 repeat counts per grid, 3 single-instance samples and 75
64-instance samples differed from their cell modes, all above by at
most 8 and 23 calls respectively. Each mode occurred at least 59/60
and 54/60 times respectively. Duplicate modes agreed. All 84 cell pairs
scaled by exactly 64. The original mean at 64 gave 5.7972% savings.
Taking the most favorable numerator and denominator per input over
both trials gave 5.8018%, and the least favorable gave 5.7948%.
Thus the separate typical-count test passes its stability rules. Exact
per-draw determinism remains contradicted.

## Why a different assignment has little room

Each face needs its own first index under the original unique-ID contract.
Consequently the stream references at least F records per instance.
In an execution model with at least one invocation per referenced index,
F is also a lower bound on vertex invocations. This conditional statement
does not assume that all drivers execute every referenced vertex.

Across the fourteen single instances G used 43,885 modal invocations
and N used 41,262 for 41,256 faces. Ten N streams were at F and four
were within two calls. Even reaching F everywhere would improve on
N by only 0.0124% on average, or 5.8085% over G. This bounds potential
call reduction under that model. It does not bound time or other
representations. P drops unique first indices but pays for primitive ID
and normal lookup in the fragment path. Its lower VS counts came with
substantially higher draw cost here.

Modal counts per instance follow. E was 3F everywhere. Time columns
show signed N/G changes in percent. A negative change is faster.

| Parent | F | G | R | N | P | Time 1 | Time 64 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 59301-manymesh | 1310 | 1417 | 1359 | 1310 | 739 | +1.25 | +0.10 |
| 59301-control | 1310 | 1420 | 1352 | 1310 | 737 | +3.62 | +1.20 |
| 73858-manymesh | 978 | 1007 | 985 | 978 | 470 | +2.41 | +0.27 |
| 73858-control | 978 | 1025 | 991 | 978 | 487 | +2.06 | -1.15 |
| 97859-manymesh | 3384 | 3584 | 3469 | 3384 | 1845 | +0.43 | -3.63 |
| 97859-control | 3384 | 3573 | 3451 | 3384 | 1839 | +0.25 | -1.31 |
| 741525-manymesh | 2388 | 2508 | 2443 | 2388 | 1279 | +0.08 | +1.21 |
| 741525-control | 2388 | 2530 | 2451 | 2390 | 1297 | +1.19 | -0.77 |
| 104559-manymesh | 5292 | 5706 | 5484 | 5294 | 2907 | +0.34 | -2.51 |
| 104559-control | 5292 | 5719 | 5465 | 5293 | 2895 | +0.22 | -0.45 |
| 32770-manymesh | 4236 | 4461 | 4326 | 4236 | 2305 | +0.84 | -2.56 |
| 32770-control | 4236 | 4419 | 4315 | 4236 | 2268 | -0.30 | +0.11 |
| 94990-manymesh | 3040 | 3253 | 3134 | 3040 | 1690 | -0.39 | +1.51 |
| 94990-control | 3040 | 3263 | 3129 | 3041 | 1679 | +0.32 | +1.21 |

## Predictions and draw times

Mean absolute percentage errors across G, R and N against modal calls
are identical for both grids. Each model predicted the correct direction
in all fourteen N/G comparisons. The first two rows count faces per
batch. The last two count cache entries. FIFO-128 is the closest of
these models on these inputs. This comparison does not establish a
hardware replacement policy or predictive accuracy on unseen inputs.

| Model | 8 | 16 | 32 | 64 | 128 | 256 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Aligned | 44.555 | 21.080 | 11.480 | 6.143 | 3.040 | 1.072 |
| Uniform offset | 54.593 | 30.673 | 17.027 | 9.174 | 4.677 | 2.016 |
| FIFO | 36.706 | 9.936 | 3.899 | 1.278 | 0.037 | 0.819 |
| LRU | 27.033 | 7.210 | 3.136 | 0.967 | 0.110 | 0.892 |

N saved 2.443% modal calls versus local routing R (1.844–2.983%).
Draw results below use 32,256 separately timed frames. The four sweep
orders, warmup, per-sweep medians and 200,000 seven-asset resamples
follow the [original design](NESTED_PROVOKING_GPU_20261220.md).
The two parents are averaged within each asset after computing ratios.
Both split duplicate effects are below 2% in magnitude on each grid.

| Instances | Comparison | First % | Second % | Pooled % | 95% interval % |
| --- | --- | ---: | ---: | ---: | --- |
| 1 | N/G | +2.37 | -0.46 | +0.88 | +0.25 to +1.59 |
| 1 | N/R | +0.66 | -0.08 | +0.26 | -0.14 to +0.73 |
| 1 | N/E | -1.00 | +0.11 | -0.45 | -1.09 to +0.08 |
| 1 | N/P | -7.74 | -6.96 | -7.37 | -12.56 to -2.41 |
| 1 | D/G | +1.29 | -0.39 | +0.42 | -0.10 to +1.14 |
| 64 | N/G | -1.25 | +0.35 | -0.48 | -1.40 to +0.42 |
| 64 | N/R | -0.22 | +0.54 | +0.15 | -0.66 to +0.93 |
| 64 | N/E | -6.39 | -6.34 | -6.37 | -14.19 to -1.29 |
| 64 | N/P | -43.94 | -43.53 | -43.75 | -47.54 to -39.37 |
| 64 | D/G | -0.65 | +0.16 | -0.27 | -1.13 to +0.44 |

## Scope and replay

The [archive](provoking_counters_raw_20261220.json) contains all times,
queries, model estimates, per-view metrics, hashes and upload sizes.
Every arm matched E byte for byte on all 84 views. Against the full
source, mean PSNR, SSIM, FLIP and silhouette XOR were 36.724 dB,
0.988039, 0.008958 and 0.001190 at one instance, and 39.994 dB,
0.997006, 0.008166 and 0.000700 at 64. Positions, topology and
boundaries are unchanged from the seven eligible parent pairs, including
the earlier repairs. 84757 remains excluded. Inherited mean sampled
distance was 0.001881 of the diagonal, mean per-input p95 was 0.003627,
and mean absolute normal dot was 0.956915. This tests representation
on development meshes only. There is no mobile or held-out evidence.

G, D, R and N each used 36 bytes per face. E used 84. P used 24 per
face plus 12 per position. Across 28 joint preparations and uploads,
host times were 1.897 s and 0.043 s. Captures took 42.396 s including
0.735 s in the query sections. Repeat runtime was 10.724 s. Query
storage and CPU scoring are diagnostic only. No new runtime passes
or buffers were added to the timed renderer. No peak-memory claim.

Use the [input registry and versions](PROVOKING_BATCH_RESULT_20261220.md)
on the same Iris Xe host with Python 3.12.3, wgpu 0.33.0 and Vulkan
vendor 32902, device 42912. Vulkan reports only “Intel driver” through
this adapter. The archive check runs without meshes. Full recapture
needs a fresh folder and the Linux FLIP 1.7 helper pinned by the archive.

```sh
python tools/mmtrain/verify_provoking_counters.py
python tools/mmtrain/bench_provoking_counters.py out/provoking-v11 out/provoking-counter-20261220
python tools/mmtrain/repeat_provoking_counters.py out/provoking-v11 out/provoking-counter-20261220/repeat.json
# In ManyMesh-Ubuntu-D at /mnt/e/ManyMesh
OMP_NUM_THREADS=4 out/embedded-flips-20261219/flip_mean out/provoking-counter-20261220/pairs.tsv > out/provoking-counter-20261220/flip.tsv
# Back on the capture host
python tools/mmtrain/archive_provoking_counters.py out/provoking-v11 out/provoking-counter-20261220 out/counters-replay.json
```

Without the original binary, replace the WSL command with
`python3 tools/mmtrain/score_provoking_flip.py out/provoking-counter-20261220`
in Linux with flip-evaluator 1.7. This optional path was not exercised.
The archived run was rescored from the original frames after adding this
option. Only the archiver script hash changed.

The verifier independently checks the recorded counters, grouped ratios,
intervals and prediction errors. Recomputing index traces and scoring
saved images requires the original assets and captures.
