# Two exact vertex reuse bounds and an Iris Xe countercheck

**Decision.** The two discrete objectives admit simultaneous optima.
Neither the theory nor the experiment establishes a faster renderer.
At 64 instances, optimizing aligned batches reduced distinct references
by 21.34% for 32-face blocks. Two hardware runs showed 0.07% and 0.24%
lower draw time against meshoptimizer, with both intervals spanning zero.
Close this configuration for the 5% draw target.

## Problem and results

Each face needs its own flat attribute and a unique provoking index
equal to its face number. Rotate triangle indices cyclically without
changing face order. An ordinary corner can refer to any record sharing
its position. These constraints model per-face delivery without fetching
a primitive ID in the fragment shader. They exclude general interpolated
corner attributes.

1. [Nested batch proof](NESTED_PROVOKING_PROTOCOL_20261220.md).
   In a batch with f faces, v distinct positions and face-to-position
   matching rank r, exactly f + v − r distinct referenced records suffice.
   Bottom-up augmenting paths and nearest-containing-batch routing attain
   every such lower bound with one index stream for a laminar family.
2. [Uniform offset proof](SLIDING_PROVOKING_PROTOCOL_20261220.md).
   If the boundary offset is uniform, expected savings are a sum over
   reuse gaps. Contract the mandatory face assignments in a Rado matroid.
   Greedily merge occurrence chains in increasing gap order whenever the
   owners still admit a matching. The same stream minimizes the expected
   count for **every** width. This does not require one stream to minimize
   every overlapping window individually.
3. The [implementation](sliding_provoking.py) maintains the matching
   incrementally. Merging a free component is immediate. For two occupied
   components, search from their owners to free a component by an alternating
   path. A feasible merged matching would leave one of the originals free,
   so failure rules out that merge. Failed searches identify an occupied
   set whose owners have no outside choices. Later merges cannot give these
   owners additional choices, so those components can be marked saturated.
   Greedy has O(F log F) sorting and at most O(F) alternating searches with
   O(F) inspected incidences each, excluding union-find overhead. This
   Python implementation prioritizes independent verification.

Prior work already uses global matching, valence-based rotations,
matroid greedy and vertex-cache-aware face ordering. The linked proofs
state the narrower application being investigated. The present search
does not establish publication priority.

## Measurements

The seven Thingi10K development assets were reused. Both parent families
have the same face count per asset before changing representation.
The controls for 59301, 73858 and 741525 were stock. The 94990 control
had an incidence repair. The 97859, 104559 and 32770 controls had
intersection repairs, as did the ManyMesh parent on 104559. The earlier
84757 exclusion stands. No geometry or material is distributed here.
No held-out data, Android device or production renderer was used.

[Aligned counts](nested_provoking_raw_20261220.json) matched independent
SciPy maximum matching on 20,408 nodes over two input orders, including
roots and partial tails. Across the 14 cache-ordered inputs the nested
algorithm reduced mean 32-face references by 21.34% versus upstream
and 13.04% versus local routing with unchanged owners. Global matching
with first-owner routing was already identical to upstream for this
cohort. The payload remained 36 bytes per face for all provoking
schemes. The [offset receipt](sliding_provoking_raw_20261220.json)
records every retained gap. At width 32 it improved mean uniform-offset
cost by 14.57% over upstream and only 2.50% over the nested stream,
below the 5% incremental gate. There was no separate GPU test of the
offset algorithm.

The [hardware protocol](NESTED_PROVOKING_GPU_20261220.md) used Intel Iris
Xe D3D12 driver 31.0.101.4502, three eyes, 512 square, 4x MSAA, and
one draw with either 1 or 64 instances. G is meshoptimizer v1.1, R
routes its owners locally, N is the nested algorithm, E is fully
expanded, P pulls flat normals by primitive index, D duplicates G.
The table gives aligned distinct references summed over the 32-face
blocks, the percentage reduction of the offset optimum relative to N
under uniform offsets, and the **signed** GPU time change of N relative
to G at 64 instances. Negative time means faster.

| Input | G | R | N | Offset savings % | Time % first run | Time % replay |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 59301-manymesh | 1660 | 1516 | 1321 | 2.28 | -0.01 | +0.06 |
| 59301-control | 1673 | 1514 | 1320 | 2.45 | -0.05 | -0.15 |
| 73858-manymesh | 1290 | 1140 | 986 | 3.12 | +1.12 | +0.33 |
| 73858-control | 1267 | 1142 | 987 | 2.98 | -3.31 | -0.33 |
| 97859-manymesh | 4280 | 3910 | 3409 | 2.31 | -0.87 | +0.94 |
| 97859-control | 4258 | 3890 | 3397 | 2.28 | -3.89 | -0.78 |
| 741525-manymesh | 3012 | 2745 | 2399 | 2.33 | -0.32 | -3.01 |
| 741525-control | 3053 | 2766 | 2413 | 2.46 | +1.81 | -1.41 |
| 104559-manymesh | 6916 | 6190 | 5346 | 2.51 | +3.19 | -1.48 |
| 104559-control | 6951 | 6219 | 5343 | 2.50 | +4.05 | +1.15 |
| 32770-manymesh | 5373 | 4867 | 4267 | 2.53 | -0.52 | -1.43 |
| 32770-control | 5375 | 4853 | 4259 | 2.47 | -2.24 | +1.28 |
| 94990-manymesh | 3896 | 3538 | 3065 | 2.49 | -0.55 | +0.98 |
| 94990-control | 3878 | 3524 | 3055 | 2.34 | +0.58 | +0.55 |

[Initial run](nested_gpu_raw_20261220.json) and [standalone replay](nested_gpu_repeat_raw_20261220.json)
each include 32,256 timed frames. The replay followed removal of local
input-path dependencies. Both runs retained the same measurement
conditions and the same meshes. Within every parent, grid and view, all
six PNG hashes matched. All PNG hashes and the 84 unique LDR-FLIP
scores also matched across runs. Asset-paired intervals below use
200,000 bootstrap draws after averaging the two parent ratios. The two
runs remain separate. Intervals describe asset variability within a run.

| Grid | Run | N vs G % [95%] | N vs R % | N vs E % | N vs P % | D vs G % |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| 1×1 | Initial | +0.366 [−1.279, +1.951] | −0.135 | +0.594 | −4.932 | +0.016 |
| 1×1 | Replay | +1.579 [+0.960, +2.018] | +0.864 | −0.421 | −5.530 | −0.107 |
| 8×8 | Initial | −0.071 [−1.264, +1.353] | +0.735 | −8.811 | −0.987 | −0.305 |
| 8×8 | Replay | −0.235 [−0.968, +0.291] | −0.399 | −9.323 | −1.147 | +0.136 |

Mean PSNR, Gaussian SSIM, FLIP and silhouette XOR against the original
full source were 36.724 dB, 0.988039, 0.008958 and 0.001190 at one
instance, and 39.994 dB, 0.997006, 0.008166 and 0.000700 at 64. All
method deltas were zero. Both draw trials passed the duplicate-buffer
noise check and failed the repeated savings test. Distinct references
per hypothetical block are not measured shader invocations.

The original discrete screen took 11.48 s including audits. On the
14 cache-ordered meshes the extra Python nested pass took 1.001 s
total, local routing 0.326 s and the offset pass 0.457 s. The compiled
upstream generator took 0.00061 s in WSL excluding serialization. The
prototypes consume its assignments as seeds. These different-language
wall times are not a throughput comparison. CPU verification and data
preparation, upload and capture took 5.44 / 0.61 / 76.49 s in the first
run and 1.84 / 0.18 / 40.50 s in the replay. GPU timings exclude those
offline costs. Peak process memory and full-frame timing are unmeasured.

## Reproduce the checks without assets

Run from the repository root with Python 3.12, NumPy 2.2.6 and SciPy
1.15.3. The two core algorithms use the Python standard library.
The tests enumerate 1,920 small nested nodes and 66,240 arbitrary routing
streams, plus 2,939 randomized rank thresholds. The verifier recomputes
all saved block and gap summaries, timing gate decisions, medians and
paired intervals. Without the original files it checks saved image
hash equality and ranks, not the original pixels or mesh incidences.

```sh
python -m unittest discover -s tools/mmtrain -p "test_*provoking.py"
python tools/mmtrain/verify_provoking_receipts.py
```

## Full replay with local inputs

Use fresh destinations. The SHA-256 registry in the offset receipt
has one source and two parent PLYs per asset. Place each under
`out/provoking-v11/<sha256>.ply` or supply a local `locations.json`
mapping hashes to repository-relative paths. The original PLYs, raw
images and built binaries are required locally for a full reproduction
and are excluded from this intermediate research release.

Use the unmodified [v1.1 upstream files](https://github.com/zeux/meshoptimizer/tree/v1.1/src)
meshoptimizer.h, allocator.cpp, vcacheoptimizer.cpp, indexgenerator.cpp
and the repository's LICENSE.md in that same directory. Hashes are
recorded in the aligned receipt. Compile in ManyMesh-Ubuntu-D with
Ubuntu g++ 15.2.0-16ubuntu1. The Linux driver checks the original
binary hash. Other compiler builds are unverified.

```sh
cd out/provoking-v11
g++ -O3 -DNDEBUG -fPIC -shared -std=c++17 allocator.cpp vcacheoptimizer.cpp indexgenerator.cpp -o libmeshopt.so
cd ../..
python3 tools/mmtrain/provoking_inputs.py out/provoking-v11
python3 tools/mmtrain/upstream_provoking.py out/provoking-v11
```

The input conversion can also run on the host. The downstream scripts
verify the index arrays independently of variable upstream timings.
Use wgpu 0.33.0, Pillow 12.1.1 and scikit-image 0.25.2 for capture and
scoring. The GPU runner requires the recorded adapter and driver.

```sh
python tools/mmtrain/screen_nested_provoking.py out/provoking-v11 out/aligned.json
python tools/mmtrain/screen_sliding_provoking.py out/provoking-v11 out/offset.json
python tools/mmtrain/bench_nested_provoking.py out/provoking-v11 out/nested-replay
```

Both reported measurements used the same Linux FLIP 1.7 helper
identified by digest in each draw receipt. With that binary in the
capture folder, run the following in WSL from the repository root.

```sh
OMP_NUM_THREADS=4 out/nested-replay/flip_mean out/nested-replay/pairs.tsv > out/nested-replay/flip.tsv
```

For a separate replay without this binary, the optional Linux
[Python scorer](score_provoking_flip.py) accepts the capture folder and
requires flip-evaluator 1.7. This fallback was not run on this machine.
Use exactly one scorer. Then run the archiver on the host.

```sh
python tools/mmtrain/archive_nested_provoking.py out/provoking-v11 out/nested-replay out/replay.json
```

Released input lookup and reporting code was separated from older local
research modules after the first run. The original timing and script
hashes are preserved as historical metadata. Both discrete screens were
rerun and their results matched after excluding clocks and wrapper hashes.
The second draw receipt pins the released GPU runner and protocol.
The four compact receipts use LF in Git. Historical archive digests
refer to the capture host's single trailing CRLF. The replay helper
restores that terminator in memory when checking those digests.
