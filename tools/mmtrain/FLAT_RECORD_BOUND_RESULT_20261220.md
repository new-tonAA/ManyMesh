# How much can exact normal sharing save?

**All fourteen minimum record counts are certified.** Relaxing the
unique face index requirement while retaining the exact float32 normal
saves **9.139%** of the original N records on average. The best cheap
control on each parent was greedy with reverse deletion, tied with
the other controls on 32770-manymesh. The exact optimum saved only
**0.756%** more records relative to that control. Both means miss the
[screen](FLAT_RECORD_BOUND_PROTOCOL_20261220.md) thresholds of 10% and
5%. Close this representation for the stated gates. No GPU test of
this modification was triggered.

## Integer proof

Use one row per face and one per position. A record at position v with
normal label l covers v and every incident face with that exact label.
Each satisfies the flat attribute contract by cyclic rotation to v.
An ordinary corner can reference any record at its own position.
The [equivalence proof](FLAT_RECORD_BOUND_PROTOCOL_20261220.md) reduces
record count to minimum set cover. We fix the three float32 bit patterns
including signed zeros and retain welded position IDs. These are stricter
than equal light under one direction. The result does not cover normals
reconstructed by another shader, toleranced encoding or quantization.

For a lower certificate take nonnegative integer row weights w and an
integer denominator d. For every possible record verify that the sum
of weights it covers is at most d. Thus a cover costs at least
ceil(sum(w)/d). The continuous relaxation supplies candidate weights
which are rounded to a scale of 2^24 and normalized by the maximum
column sum. All subsequent bound calculations use integers.

**Additional check after the screen.** Joining the positive-weight rows
of each column partitions those rows into connected components. Any
column charging positive weight touches just one component. Hence each
component requires its own integral number of records. Sum the separate
ceilings. This works even when zero-weight rows link the components
in the original cover problem. In the sole unresolved input, 94990-control,
the global weight was 2919.5. There were 2915 unit contributions and
three separate components of weight 1.5. Their lower bound is
2915 + 3 × 2 = 2921, exactly the feasible cover size. This post-hoc
proof closes the one-record gap without changing either gate decision.

## Results

G and N here are counts **after merging** identical position and label
pairs for the upstream and nested assignments. The original count
before merging is F on every input. Greedy selects a column of maximum
remaining gain, breaking ties by position and then lexicographic unsigned
normal bits. It removes redundant choices in reverse order. LB is the
initial global integer bound. Opt is both the independently verified
component bound and feasible count. Bytes include 12 per triangle
and 24 per selected record. No lookup tables are needed at runtime.

| Parent | F | G | N | Greedy | LB | Opt | Bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 59301-manymesh | 1310 | 1213 | 1217 | 1024 | 1007 | 1007 | 39888 |
| 59301-control | 1310 | 1236 | 1218 | 1053 | 1033 | 1033 | 40512 |
| 73858-manymesh | 978 | 911 | 924 | 808 | 797 | 797 | 30864 |
| 73858-control | 978 | 913 | 926 | 811 | 802 | 802 | 30984 |
| 97859-manymesh | 3384 | 3280 | 3285 | 2838 | 2777 | 2777 | 107256 |
| 97859-control | 3384 | 3332 | 3327 | 3107 | 3059 | 3059 | 114024 |
| 741525-manymesh | 2388 | 2372 | 2367 | 2309 | 2306 | 2306 | 84000 |
| 741525-control | 2388 | 2372 | 2370 | 2299 | 2293 | 2293 | 83688 |
| 104559-manymesh | 5292 | 5281 | 5268 | 5197 | 5191 | 5191 | 188088 |
| 104559-control | 5292 | 5270 | 5274 | 5201 | 5199 | 5199 | 188280 |
| 32770-manymesh | 4236 | 4236 | 4236 | 4236 | 4236 | 4236 | 152496 |
| 32770-control | 4236 | 4236 | 4236 | 4236 | 4235 | 4235 | 152472 |
| 94990-manymesh | 3040 | 2998 | 2996 | 2904 | 2900 | 2900 | 106080 |
| 94990-control | 3040 | 3012 | 3011 | 2926 | 2920 | 2921 | 106584 |

Pairing the two parent ratios per asset and resampling seven asset
means 200,000 times with seed 20261220 gives 95% percentile intervals
of 3.495–15.363% versus F and 0.243–1.333% versus greedy. Complete
payload savings relative to the original N were 6.092% (2.330–10.242%).
The gate concerns this cohort's means. It does not exclude larger
savings on highly planar meshes. This is a discrete bound on the
same development set, with 84757 still excluded. Geometry, topology,
and boundaries are fixed by construction. Pixel equality under hardware
rotation and actual time remain unverified for this representation.
The [previous counters](PROVOKING_COUNTER_RESULT_20261220.md) apply only
to the original methods.

The initial Python screen took 8.985 s across fourteen parents after
loading the input streams. The archived replay took 9.809 s, including
0.619 s for greedy, 7.220 s for the LP and 0.973 s for integer search.
The remainder includes computing labels,
incidence and controls. These are offline prototype measurements.
Peak memory and an optimized implementation were not measured.

## Reproduction

Use Python 3.12.3, NumPy 2.2.6 and SciPy 1.15.3. The
[tests](test_flat_records.py) enumerate owner assignments for 128 small
examples and check separate rounding, zero-weight connections, overload
and invalid covers. For the cohort use the [prior replay inputs](PROVOKING_BATCH_RESULT_20261220.md)
and [compact certificates](flat_record_certificates_20261220.json).
The compact file retains primal choices, integer weights, input and
script digests, counts, timings and solver status. It omits the meshes
and incidence arrays. SHA-256 with LF is
`5932ba165f84b43bc029e4eb01d3040436577ad2268ebb1b99e5453154fc6c7e`.
Before replay a link to an unpublished local note in the protocol was
replaced by its date. Only the protocol digest and clocks changed
between the two certificate files.

```sh
python -m unittest discover -s tools/mmtrain -p "test_flat_records.py"
python tools/mmtrain/verify_flat_records.py out/provoking-v11 tools/mmtrain/flat_record_certificates_20261220.json
python tools/mmtrain/bound_flat_records.py out/provoking-v11 out/flat-replay.json
python tools/mmtrain/verify_flat_records.py out/provoking-v11 out/flat-replay.json --compact out/flat-compact.json
```

The [checker](verify_flat_records.py) rebuilds incidence from the pinned
inputs, checks all covers and weights, recomputes the greedy control
by scanning instead of using a heap and verifies bounds without solving
an LP. The [generator](bound_flat_records.py) uses HiGHS through SciPy.
Other solver versions may return different optimal covers or dual
certificates. The archived certificates remain checkable separately.
