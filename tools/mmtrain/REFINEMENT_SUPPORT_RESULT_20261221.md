# Exact refinement support on Monkey, 2026-12-21

**Decision.** At exactly 7,872 faces the [external witness](#a-witness-outside-the-forest)
beats the proved minimum pooled fit SSE of every cut of the frozen forest.
Close selector-only work for this objective and instance. Changing the
available geometry is necessary to match that witness.

## Coverage

The [preregistered toggle rule and proof](REFINEMENT_SUPPORT_PROTOCOL_20261221.md)
give exact sample support on a single-parent forest. The 417-node fixture
has 293 binary expansions. With one choice at leaves and one plus the product
of child counts at each internal node, the product at the three roots gives
4.682e57 possible cuts. This counts syntactic choices, including any with
identical geometry.

| Views | Local XOR incidences | Essential incidences | Varying samples | Varying mask pixels | Max scope | Width local / essential |
|---|---:|---:|---:|---:|---:|---:|
| XY | 101 | 80 | 71 | 63 | 3 | 2 / 2 |
| XY, YZ | 225 | 134 | 112 | 99 | 4 | 4 / 3 |
| XY, YZ, ZX | 327 | 208 | 172 | 154 | 4 | 4 / 3 |

Counts pool the listed views. All three orderings agree on width in
each row. [Direct XY node incidence](CUT_RASTER_SEPARATOR_SCOPE_RESULT_20261221.md)
gave widths 78–80 and a 36-variable clique. The [auxiliary circuit](AUXILIARY_RASTER_CIRCUIT_SCOPE_RESULT_20261221.md)
stopped at width 31. Switching to expansion variables and local XOR alone
accounts for the XY width improvement. Outside masks remove 119 of 327
incidences across three views. A width is specific to its representation.

All 187 toggles among 73 cuts below node 366, with outside leaves fixed,
gave the predicted union of changed bits for each variable. On all 259
whole-forest replays the minimal ancestor closure of the retained bits
recovered each mask. Full leaves matched an independent raster of the
15,744-face source OBJ. The same CPU triangle inclusion rule is used in both.
The real subtree optimum was the coarse node alone at 176 faces, a weak
optimum check. The exhaustive test does not certify the entire forest by
enumeration. The global guarantee follows from the support proof and exact
elimination.

## Minimum raw faces with identical resolved coverage

Start with the root face sum. Charge each expanded node the immediate
children's face sum minus its own. These differences telescope. For each
group of pixels sharing a scope, charge infinity for a popcount mismatch
and zero otherwise. Enforce child implies parent. Minimizing the sum by
binary elimination and backtracking then gives the minimum on this forest.

| Views | Exact faces | Greedy faces | Savings | Saved cut wrong pixels at 7,872 faces | Exact entries visited |
|---|---:|---:|---:|---:|---:|
| XY | 7,008 | 7,038 | 0.426% | 24 | 1,210 |
| XY, YZ | 7,764 | 7,836 | 0.919% | 34 | 1,296 |
| XY, YZ, ZX | 8,404 | 8,532 | 1.500% | 53 | 1,316 |

Every exact and greedy cut also matched all individual sample bits on replay.
All arms preserved the 168 directed boundary edges and had zero duplicate,
degenerate, nonmanifold-edge or paired-edge orientation flags. These checks
exclude neither self-intersections nor disconnected vertex links. No
topology constraints were needed for the reported relaxed winners to pass
these checks. The saved cut is ineligible under the zero-error criterion.
The three-view result closes this zero-error face saving configuration below
5%. In particular, no other selector on this forest can reach the gate at
that same zero-error requirement.

Loading and rasterizing for the scope run took 12.74 s, support propagation
2.50 ms, whole run 14.01 s and peak working set 58,867,712 bytes. The
separate solver replay took 12.17 s and peaked at 74,493,952 bytes using
cached scopes. Three-view factor setup took 8.03 ms, elimination and replay
16.80 ms, and greedy search 140.56 ms for 2,502 trials. These single runs
include different setup work. No end-to-end speedup is established.

## Ordered fragments with repeated shades

The [shaded protocol and proof](REFINEMENT_SHADE_PROTOCOL_20261221.md)
replace the Boolean outside mask with the reachable set of maximum
(depth, shade) keys. This allows repeated colors and intermediate blockers.
On three views the resulting scope calculation gave the following counts.

| Rule | Variable/sample incidences | Varying or flagged samples | Maximum pixel scope | Width by ordering |
|---|---:|---:|---:|---|
| Local key change | 63,496 | 13,565 | 29 | 97 / 90 / 90 |
| Observable key change | 37,687 | 13,465 | 15 | 24 / 25 / 25 |
| Observable shade change | 33,754 | 13,131 | 15 | 23 / 23 / 23 |

A shortcut comparing colors only at the minimum outside key missed one
observable incidence. Preserving the entire winning key is safe and passed
the best-width threshold itself. Shade support reduced the best width by
one more. The theoretical dense table at width 23 has 16,777,216 entries
(128 MiB at eight bytes each). This is a structural estimate.

The conditional exhaustive comparison had 126 observable node/sample
pairs and no discrepancies over 187 toggles. All 259 full replays matched
sample shades. Source and leaf shades agreed. Raster and input preparation
took 41.54 s, support 4.02 s, and all steps including the comparator
orderings 102.91 s with a peak working set of 141,508,608 bytes. This
passes the frozen structural gate for a three-view shaded oracle.

## Fixed-face shaded oracle

The [frozen interaction ablation](REFINEMENT_SHADE_BUDGET_PROTOCOL_20261221.md)
used all three views and exactly 7,872 faces per arm. These are sums of
squared differences of four-sample **sums** in 8-bit gray units. Divide by
16 to obtain SSE of averaged gray values. All four cuts passed the recorded
edge, face and directed boundary checks. All 76 reference cases and the
solver cuts matched table and direct compositing scores.

| Scoring used to select the cut | XY | YZ | ZX | Total | Joint reduction |
|---|---:|---:|---:|---:|---:|
| Saved selector | 1,622,130 | 1,723,737 | 1,883,919 | 5,229,786 | 68.720% |
| Additive, coarse surroundings | 860,369 | 556,446 | 254,678 | 1,671,493 | 2.132% |
| Additive, fine surroundings | 794,854 | 606,010 | 237,200 | 1,638,064 | 0.1345% |
| Joint | 793,660 | 605,001 | 237,200 | 1,635,861 | — |

The oracle used 1,171 distinct scopes and 7,483 compatible patterns.
It had 6,369 rows and 7,776 columns including 293 binary expansion
variables. HiGHS reported optimality and zero gap on all three optimizations.
The fine and joint cuts differ in four selected node IDs (symmetric
difference). The joint objective misses the required 5% gain over both
additive controls. Close this configuration. The large change against
the saved selector alone would overstate the value of modeling interactions.

The budget run consumed 44.31 s and a peak working set of 199,385,088 bytes
with precomputed scopes. Input and raster work took 38.29 s, tables 0.516 s,
both additive coefficient sets together 3.125 s, and the joint solver
1.117 s plus 0.018 s for matrix setup. The two additive solves took 0.302 s
and 0.110 s. These measurements exclude the preceding structural screen and
original hierarchy build. SciPy 1.15.3 warned that NumPy 2.5.4 exceeds its
supported range. The following lower bound addresses numerical optimality
on the compiled integer tables.

## Integer audit of the shaded budget decision

The [certificate generator](certify_refinement_shade_budget.py) uses the
continuous relaxation only to suggest prices and split coordinates. For a
branch, restrict each table to patterns satisfying fixed bits. A missing
unary table for a fixed bit can be added at zero cost with that bit fixed.
Let x be the expansion ideal, d the per-node face deltas, E the budget above
the root cost, y_g a local pattern, and L_g its integer loss. Use the integer
scale S = 1,000,000,000. For any integer prices m and p, a lower bound
on S times the constrained loss is

    m E
    + sum_g min_y [S L_g(y) - p_g . y]
    + min_ideal x [sum_g p_g . x_g - m d . x].

For any feasible cut the two price terms cancel since y_g = x_g and
d . x = E. Taking separate minima can only decrease the expression.
The ideal minimum is a postorder tree pass choosing between zero and the
node coefficient plus child minima. The verifier uses arbitrary precision
integers and rounds the final quotient upward. A binary split covers both
values, so take the smaller child bound. No solver tolerances enter this
inequality. The upper bound uses the saved joint cut with direct per-sample
integer accumulation and exact face count.

The first unsplit calculation gave 1,623,357. A [partial branch run](../../out/refinement-shade-branches-20261221.json)
reached 1,630,330 across 50 leaves in 36.05 s. The nominal 81-call threshold
stopped new splits and finishing pending siblings brought it to 99 LP calls.
Five leaves remained below the witness. The continuation rechecks closed
leaf bounds and refines the five remaining branches. Another 369 LP calls
closed the interval at **1,635,861** in 56.90 s, with a peak working set
of 277,504,000 bytes. The [integer replay](audit_refinement_prices.py)
read all 232 terminal price sets, used maximal completions instead of
minimal ones, charged actual frontier face counts, and obtained exactly
the same minimum and feasible upper bound without invoking SciPy. The
[replay receipt](../../out/refinement-shade-price-audit-20261221.json)
took 32.11 s and peaked at 234,110,976 bytes. It shares the CPU rasterizer
and support scopes. The certificate proves the optimum of this finite
integer objective conditional on that representation. No general claim
about floating point rasterization follows.

## Eight oblique directions

The [frozen follow-up](REFINEMENT_VIEW_TRANSFER_PROTOCOL_20261221.md)
replayed exactly the same index streams without optimization. Each sign
triple denotes a normalized cube diagonal. [Raw data](../../out/refinement-diagonals-20261221.json)
include camera bounds. The run took 20.01 s and peaked at 72,048,640 bytes.

| Direction | Saved | Coarse additive | Fine additive | Joint |
|---|---:|---:|---:|---:|
| −−− | 1,468,046 | 608,904 | 618,567 | 631,640 |
| −−+ | 1,441,821 | 1,262,259 | 1,254,247 | 1,265,995 |
| −+− | 2,085,603 | 571,835 | 584,352 | 601,755 |
| −++ | 2,210,271 | 955,060 | 868,753 | 861,354 |
| +−− | 1,359,582 | 692,116 | 730,075 | 723,286 |
| +−+ | 1,459,971 | 939,180 | 850,421 | 873,175 |
| ++− | 1,616,888 | 370,811 | 386,542 | 386,442 |
| +++ | 1,781,016 | 844,171 | 756,874 | 755,984 |
| Total | 13,423,198 | 6,244,336 | 6,049,831 | 6,099,631 |

Fine-context additive scoring beat the saved selector in all eight directions
with 54.93% lower pooled SSE. This qualifies that control for further
development comparisons. Joint scoring was 0.823% worse than fine additive
in aggregate. These are new directions relative to the fit views on a
familiar asset. The per-view observations do not supply independent asset
replication.

## Matched whole-mesh control

The [frozen external comparison](REFINEMENT_MESHOPT_PROTOCOL_20261221.md)
used meshoptimizer v1.3 LockBorder. Its 7,872-face output preserved the
directed boundary, had no edge or face failures and beat fine additive
scoring on all eight exposed diagonals. The [raw comparison](../../out/refinement-meshopt-20261221.json)
includes the exact control index stream, every view, source hashes and
sampled geometry measures. The process took 19.93 s including 0.164 s for
Node and reached 102,100,992 bytes of Python peak working set excluding the
child process.

| Eight diagonals | Fine additive | meshoptimizer |
|---|---:|---:|
| Integer SSE | 6,049,831 | 1,060,399 |
| Pooled PSNR in dB | 35.0103 | 42.5730 |
| Mean SSIM | 0.988247 | 0.998418 |
| Mean gray LDR-FLIP | 0.021226 | 0.009401 |
| Sample silhouette XOR | 98 | 22 |
| Sampled symmetric mean distance | 0.011800 | 0.011541 |
| Sampled mean absolute normal dot | 0.986774 | 0.989925 |

Close the additive control here. FLIP uses the repository's achromatic
implementation on resolved gray values at 67 ppd. Distance and normals
use nearest sampled points with 20,000 area-weighted draws each way.
These measurements are subject to sampling variability and the stated
SciPy version warning. The integer SSE comparison does not use SciPy.

## A witness outside the forest

The [preregistered fit replay](REFINEMENT_FOREST_LIMIT_PROTOCOL_20261221.md)
compares the identical external index stream to the certified joint
optimum. Both have 7,872 faces and pass the same directed boundary and
edge checks. [Raw results](../../out/refinement-forest-limit-20261221.json)
record the 12.90 s run and 229,703,680-byte peak working set.

| Three fit views | Joint optimum | meshoptimizer |
|---|---:|---:|
| XY SSE | 793,660 | 205,727 |
| YZ SSE | 605,001 | 109,381 |
| ZX SSE | 237,200 | 54,780 |
| Total SSE | 1,635,861 | 369,888 |
| Pooled PSNR in dB | 36.4306 | 42.8873 |
| Mean SSIM | 0.994133 | 0.998783 |
| Mean gray LDR-FLIP | 0.017119 | 0.009901 |
| Sample silhouette XOR | 21 | 2 |
| Sampled symmetric mean distance | 0.011819 | 0.011541 |
| Sampled mean absolute normal dot | 0.986542 | 0.989925 |

Every cut in this specific forest at this exact face count has at least
4.42258 times the external witness's pooled SSE. Equivalently its pooled
PSNR is at least 6.4567 dB lower. Adding legality constraints can only
restrict this cut family further. The lower bound applies solely to the
pooled fit SSE and its monotone transform. All other metrics and the
oblique-view results describe particular cuts. This rules out any improved
selector as a remedy on this instance.

## Changing geometry at fixed root quotas

The [root control](REFINEMENT_ROOT_CONTROL_PROTOCOL_20261221.md) found
zero internal edges shared by the three root regions. Every stored parent
had the same oriented edge boundary chain as its immediate children.
Descendant leaves reproduced the OBJ oriented face multiset. The following
quotas came directly from the certified joint cut.

| Root | Source faces | Fixed quota | Realized faces | Directed boundary edges |
|---|---:|---:|---:|---:|
| 414 | 960 | 172 | 172 | 32 |
| 415 | 960 | 172 | 172 | 32 |
| 416 | 13,824 | 7,528 | 7,528 | 104 |

Independent meshoptimizer simplification inside those roots met all quotas
and edge and face checks. Its XY, YZ and ZX losses were 211,254, 116,707
and 77,075. Total SSE was **405,036**, down 75.24% from the optimal stored
cut. This removes 97.22% of the absolute SSE gap to whole-mesh meshoptimizer.
Pooled PSNR was 42.4931 dB, mean SSIM 0.998650, mean gray FLIP 0.009451
and sample XOR one. Mean sampled distance was 0.011606 and normal agreement
0.989726. The [receipt](../../out/refinement-roots-20261221.json) includes
the indices and records 11.81 s, 0.550 s for Node and 190,730,240 bytes
of Python peak working set.

Thus changing geometry within the roots suffices to beat the stored cut
family even at its optimal quotas. This replacement also removes internal
subdivision constraints and changes the simplifier. Their separate effects
remain unresolved. This static control supplies no mixed-cut runtime.

## Changing only the selected region payloads

The [frontier diagnostic](REFINEMENT_FRONTIER_PROTOCOL_20261221.md)
substituted geometry from the same pinned stock simplifier in each of
the 71 selected regions. All 71 retained their individual face counts
and directed boundaries and passed the local and assembled edge and
face checks. The regions share 1,555 source edges. The whole-mesh witness
omits 894, so locking them precludes that literal geometry.

Even with those interfaces locked, the replacement yielded **676,015**
SSE (316,876, 229,001 and 130,138). That is 58.68% below the best stored
cut and removes 75.82% of the absolute gap to the whole-mesh control.
Pooled PSNR was 40.2685 dB, mean SSIM 0.997797, mean gray FLIP 0.011952,
sample XOR 11, sampled mean distance 0.011671 and normal agreement
0.989016. The [receipt](../../out/refinement-frontier-20261221.json)
records all indices, an 11.78 s run, 0.121 s for Node and a Python peak
working set of 119,529,472 bytes. The root script was subsequently
parameterized for this run, retaining the earlier root receipt.

The current stored payloads leave substantial room even without moving
region boundaries or changing budgets. The remaining difference from the
whole-mesh control is not a lower bound on the cost of seams. The root
control also changes within-root quotas and simplification domains.
Direct-from-source stock replacement is an established control. A future
construction must beat it and address the remaining gap to the whole-mesh
witness. No novel construction has been demonstrated.

## Reproduction and interpretation

Use the archived [Monkey build inputs and command](CUTWISE_VISIBILITY_DP_REAL_GRAPH_SCREEN_20261214.md)
with the [direct receipt](../../out/cut-raster-separator-scope-20261221.json).
This uses the corrected first-use mapping throughout. From the repository
root, these are the recorded invocations in dependency order. The scripts
refuse overwrites. The certificate
step can start from the root when the partial branch file is absent.

```powershell
python -I tools/mmtrain/probe_refinement_support.py
python -I tools/mmtrain/solve_refinement_zero_error.py
python -I tools/mmtrain/probe_refinement_shade.py
python -I tools/mmtrain/solve_refinement_shade_budget.py
python -I tools/mmtrain/certify_refinement_shade_budget.py
python -I tools/mmtrain/audit_refinement_prices.py
python -I tools/mmtrain/replay_refinement_diagonals.py
python -I tools/mmtrain/compare_refinement_meshopt.py
python -I tools/mmtrain/measure_refinement_forest_limit.py
python -I tools/mmtrain/measure_refinement_root_control.py
python -I tools/mmtrain/measure_refinement_root_control.py --frontier
```

The diagonal and forest-limit steps freeze complete prior receipts, including
timing fields. Use the archived budget and meshoptimizer receipts as inputs
to those steps. Independently regenerated receipts have different timings
and will fail those identity checks. Compare geometry and objective values
separately when repeating the upstream computations.

The [coverage scopes](../../out/refinement-support-20261221.json),
[minimum-face cuts](../../out/refinement-zero-error-20261221.json),
[shaded scopes](../../out/refinement-shade-20261221.json),
[budget cuts](../../out/refinement-shade-budget-20261221.json) and
[branch certificate](../../out/refinement-shade-completion-20261221.json)
are local, ignored receipts. They record the inputs, scripts, outputs and
timings. The machine used Windows 11 build 26300, Intel family 6 model 186,
Python 3.12.3 and psutil 7.2.2. Peak working sets are process measurements.

This establishes a restricted oracle on one reused tree forest. Support
minimality concerns subsets of the specified expansion coordinates, before
resolve and budget restriction. The proofs assume fixed node fragment keys
and independent sibling choices. They exclude general shared-parent DAGs,
cut-dependent shading and changes to hierarchy construction. Source coverage,
sample shades and solver scores use the same CPU raster convention.
Full renderer quality and GPU time, comparisons with stock cluster LOD
and CornerSimplifier, independent assets and a defensible novelty boundary
remain unverified. No method or submission gate passes.
