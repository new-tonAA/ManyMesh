# ManyMesh experiment gates

**Footprint distance policy and third-asset gate (2026-12-24).** Across torus,
Monkey and rounded_cube, far/near face ratios are 0.50/0.125/0.339 at
subpixel threshold footprints; median `A_px/F_min` varies by asset
`1.12/0.113/2.87 px^2`, and rounded_cube near budgets are non-monotone because
of discrete ladders and 1-spp rendering. Use a calibrated reference budget
scaled by projected area, not a universal `tau`. High-res torus tiny SR
`+1.99/+3.21 dB` over bicubic/FSR1 on source and `+2.18/+3.33 dB` at 288 faces,
still `1.36 dB` below native; cross-asset Monkey SR is negative. See the
[policy](tools/mmtrain/FOOTPRINT_ADAPTIVE_DISTANCE_SR_POLICY_20261224.md) and
[rounded_cube result](tools/mmtrain/FOOTPRINT_ADAPTIVE_DISTANCE_SR_ROUNDED_CUBE_RESULT_20261224.md).

**Higher-resolution torus tiny SR gate (2026-12-24).** At `32x32 -> 64x64` on
exposed torus (16 views, 12/4 split), the 3,060-param 2x network beats bicubic
by `+1.99 dB` and FSR1 CPU transcription by `+3.21 dB` on source; at 288 faces
`+2.18` / `+3.33 dB` (still `1.36 dB` below native `31.064 dB`), at 72 faces
`+0.19` / `+0.82 dB`. CPU inference `0.82 ms` (32->64) and `8.86 ms` (360p, 4
threads); training `12.77 s`. Single exposed fixture and CPU proxy only;
material/multi-asset/hardware evidence pending. See the
[result](tools/mmtrain/FOOTPRINT_ADAPTIVE_DISTANCE_SR_HIGHRES_RESULT_20261224.md).

**Footprint distance LOD + tiny SR second-asset gate (2026-12-24).** On
exposed Monkey (meshopt LockBorder at 7872..492 faces, smooth CPU 32x32
proxy), frame scales 0.25/0.5/0.75/1.0 give projected area 27.5/111.4/249.4/
443.9 px^2 and min budgets 492/984/1968/3936 at threshold footprints
0.056/0.113/0.127/0.113 px^2. Monkey-trained 3,060-param 2x SR: `+0.835 dB`
source, `+0.775 dB` at 3,936 faces, 7.5 s CPU training, 9.71 ms/360p (4 CPU
threads); torus-trained cross-asset is `-0.40..-0.82 dB` and 16x16 SR is far
below native. Footprint gate passes; SR requires multi-asset training and
higher internal resolution. See the
[Monkey result](tools/mmtrain/FOOTPRINT_ADAPTIVE_DISTANCE_SR_MONKEY_RESULT_20261224.md).

**Footprint-adaptive distance LOD + tiny SR gate (2026-12-24).** On exposed
torus (CPU smooth proxy, fixed 48x48 output), far frame scale 0.25 meets the
frozen `PSNR >= 30 dB` / relative XOR `<= 5%` floors at 288 QEM faces
(footprint 0.19 px^2) versus 576 faces at near scale 1.0 (ratio 0.50). A
locally trained 3,060-parameter 2x residual PixelShuffle network improves
held-out-view bicubic by `+0.40..+1.85 dB` and runs in 8.79 ms (4 threads) per
320x180->640x360 frame; pure source 2x SR `+1.339 dB`. `footprintOk/srOk/jointOk`
pass at this prototype scope; a second asset, material/texture rendering,
meshopt comparison, and hardware/mobile timing remain required. See the
[candidate card](tools/mmtrain/FOOTPRINT_ADAPTIVE_DISTANCE_SR_CANDIDATE_CARD_20261224.md)
and [result](tools/mmtrain/FOOTPRINT_ADAPTIVE_DISTANCE_SR_RESULT_20261224.md).

**Surface-constrained exchange repair closure (2026-12-24).** Torus 0-12 view
0 (936 faces): 11 exchange groups, 31 free vertices; L-BFGS-B 4 iterations /
5,265 evaluations / 108 s moved continuous distance `0.000856 -> 0.001088`
(stock 0.000550) and normal `0.997257 -> 0.997641` (stock 0.999563), while
image SSE improved `133,539 -> 130,367`. Closed this local free-vertex repair
configuration; no rim/fine vertex or subset tuning. See the
[result](tools/mmtrain/SURFACE_CONSTRAINED_EXCHANGE_REPAIR_RESULT_20261224.md).

**Raster-quad-cost simplification gate (2026-12-24).** Formula verification
passed (2D max error `0.0189`, 3D Monte Carlo `0.0030` vs SE `0.0041`), but on
exposed torus 1,152 -> 768 RQC (`lambda 0.25`) gave only `3.30%` projected-quad
reduction vs QEM (`4.65%` vs meshopt) with `-1.751 dB` PSNR and XOR/normal
regressions; tangential relaxation gave `3.47%` quad reduction with `-10.410 dB`
PSNR. The frozen `>=5%` quad / `-0.25 dB` PSNR gate fails; closed without
tuning. See the
[candidate card](tools/mmtrain/RASTER_QUAD_COST_SIMPLIFICATION_CANDIDATE_CARD_20261224.md)
and [result](tools/mmtrain/RASTER_QUAD_COST_SIMPLIFICATION_RESULT_20261224.md).

**Equal-budget zero-sum cycle exchange gate (2026-12-24).** On exposed torus
1,152 to 768 faces, 12 deterministic position-only meshopt v1.3 permutations
were distinct (345-415 changed faces), but only 2/12 pairs passed the
sector-normalized `valid_group` rim and peak<=128 decomposition (2 groups
sector-rescued; 10/12 pairs stayed ineligible).
The 40 smallest of 11 zero-saving groups and 306 zero-sum pairs were all legal
at exact 768 faces, but only 2 were continuous-surface non-inferior. Static
8-view pooled SSE was `+0.033%` / `-0.009%` (the latter regressing 3 views up to
`+1.43%`), and the per-view oracle was only `-0.23%` (4/8 views). Gate
`passAll=false`; closed without tuning. See the
[candidate card](tools/mmtrain/EQUAL_BUDGET_CYCLE_EXCHANGE_CANDIDATE_CARD_20261224.md)
and [result](tools/mmtrain/EQUAL_BUDGET_CYCLE_EXCHANGE_RESULT_20261224.md).

**Mechanism search delta after the 12-24 closures (2026-12-24).** New 2026
sources (VoroDuce, Intrinsic Meshing, Structural MAT, microgeometry voxel LoD)
do not reopen a candidate. The duplicate preflight closes the considered
seam-lock-minimizing construction, Jacobian/surface-projected patch
re-placement, and CVT/anisotropic remeshing as standalone mechanisms;
certified Hausdorff bounds remain occupied by PQ-Free HD and Fan et al.
Remaining admissible targets are geometry-feasible exchange patch generation
and crack-free cuts without source-position locking. No implementation or
evaluation was run. See the
[mechanism search delta](docs/manymesh/MECHANISM_SEARCH_DELTA_20261224.md).

**Refinable Seam Spline Complex high-resolution torus gate (2026-12-24).**
Structural seam algebra and two-patch topology passed; on an analytic 48×48
torus at exact 3,072 faces, seam level `24` gained only `+0.176 dB` and
regressed normal consistency versus locked seam `48` (`33.75 dB`), while level
`12` lost `1.61 dB`; global QEM was `34.13 dB`. The RSSC quality direction is
closed without tuning. See the
[high-res result](tools/mmtrain/REFINABLE_SEAM_SPLINE_COMPLEX_HIGH_RES_TORUS_RESULT_20261224.md)
and [real-torus result](tools/mmtrain/REFINABLE_SEAM_SPLINE_COMPLEX_REAL_TORUS_RESULT_20261224.md).

**Area-Preserving Quadric Simplification (2026-12-24).** Exact local
area-preserving SQP/KKT placement on exposed closed torus 1,152 to 768 faces
matched source area to `2.20e-10` relative error and improved silhouette XOR,
but lost `0.140 dB` PSNR, increased MSE by `3.27%`, and regressed surface/normal
metrics. Closed without post-hoc tuning. See the
[result](tools/mmtrain/AREA_PRESERVING_QUADRIC_SIMPLIFICATION_RESULT_20261224.md).

**Volume-Preserving Quadric Simplification (2026-12-24).** Exact local
signed-volume-constrained QEM on exposed closed torus 1,152 to 768 faces
preserved volume to `1.89e-16` relative error and gave `+0.042 dB` PSNR / `0.96%`
MSE improvement and better silhouette XOR, but missed the `+0.5 dB` / `10%`
quality gate and slightly regressed normal consistency and tail distance.
Closed without post-hoc tuning. See the
[result](tools/mmtrain/VOLUME_PRESERVING_QUADRIC_SIMPLIFICATION_RESULT_20261224.md).

**Osculating Patch Simplification (2026-12-24).** Second-order quadratic-patch
residual energy and Gauss-Newton placement on exposed torus 1,152 to 768 faces
passed exact-budget, topology/orientation/fold, and time gates but lost
7.06 dB PSNR versus QEM, increased image MSE by 407.8%, and regressed
silhouette/surface metrics. Closed without post-hoc tuning. See the
[result](tools/mmtrain/OSCULATING_PATCH_SIMPLIFICATION_RESULT_20261224.md).

**Normal-Cycle Local Simplification (2026-12-24).** Full face-edge-vertex
normal-cycle atom energy on exposed torus 1,152 to 768 faces passed topology,
orientation/fold, exact-budget, and 120 s gates but lost 2.16 dB PSNR versus
QEM, increased image MSE by 64.3%, and regressed silhouette/surface metrics.
Closed without post-hoc tuning. See the
[result](tools/mmtrain/NORMAL_CYCLE_LOCAL_SIMPLIFICATION_RESULT_20261224.md).

**Normal-Cycle Assignment Placement (2026-12-24).** Fixed-topology two-
iteration nearest-assignment plus quadratic placement on exposed torus 1,152
to 768 faces lost 5.01 dB PSNR versus QEM, increased image MSE by 217.1%,
and regressed silhouette/surface metrics despite passing topology and fold
guards. Closed without post-hoc tuning. See the
[result](tools/mmtrain/NORMAL_CYCLE_ASSIGNMENT_PLACEMENT_RESULT_20261224.md).

**Cut-Factorized Quadric LOD screen (2026-12-24).** On the exposed Monkey
7,872-face cut, the per-node boundary Schur complement reproduced the direct
global sparse quadratic solution to `<= 1.46e-15` relative position error,
but no tested regularization met the frozen fold, normal, and seam-vs-interior
gate simultaneously. CF-QL fixed-correspondence proxy closed. See the
[result](tools/mmtrain/CUT_FACTORIZED_QUADRIC_LOD_RESULT_20261224.md).

**View-Sphere Image-L2 Exchange gate (2026-12-24).** The 32-direction
view-sphere patch-image cost passed the frozen rank gate (mean Spearman
0.4255; beats D/XYZ on 5/5 budgets) but its exact-budget selection passed only
1/5 full quality budgets, failing small sampled-surface/normal/silhouette
checks. Metric later closed by second-asset replication; selection not advanced. See the
[result](tools/mmtrain/VIEW_SPHERE_IMAGE_L2_EXCHANGE_RESULT_20261224.md).

**VSIE second-asset replication (2026-12-24).** On exposed torus and
rounded_cube stages, VSIE beat both D and N on 3/5 stages (mean Spearman
0.4387; rounded_cube 6-7 = -0.3934), failing the fixed 4/5 criterion. General
VSIE metric lead closed without tuning. See the
[result](tools/mmtrain/VIEW_SPHERE_IMAGE_L2_EXCHANGE_RESULT_20261224.md).

**VSIE local-priority prototype (2026-12-24).** On exposed torus 1,152 to
768 faces, VSIE local collapse priority lost to `ProgressiveQEM` on PSNR
(-0.99 dB), MSE increase (25.5%), silhouette XOR, and surface metrics, and
ran about 226x slower. Closed without tuning. See the
[result](tools/mmtrain/VSIE_LOCAL_SIMPLIFICATION_RESULT_20261224.md).

**Source-Aware VSIE local prototype (2026-12-24).** On exposed torus 1,152
to 768 faces, source-referenced VSIE local priority lost 19.53 dB PSNR versus
QEM, increased image MSE about 89.8x, and regressed silhouette/surface metrics.
Closed without tuning. See the
[result](tools/mmtrain/SOURCE_AWARE_VSIE_LOCAL_RESULT_20261224.md).

**Normal-Cycle OT Placement (2026-12-24).** Fixed-topology three-iteration
Sinkhorn/centroid placement on exposed torus 1,152 to 768 faces lost 20.34 dB
PSNR versus QEM, folded 75 faces, and regressed silhouette/surface metrics.
Closed without post-hoc regularization tuning. See the
[result](tools/mmtrain/NORMAL_CYCLE_OT_PLACEMENT_RESULT_20261224.md).

**Normal-Cycle Varifold Transport rank gate (2026-12-24).** On the frozen
Monkey endpoint trace (1,709 exchange groups), face-atom position-normal
kernel discrepancy had mean Spearman `0.3421` (gate `> 0.35`) and beat
`D` on 3/5 budgets (gate `>= 4/5`). Closed as a metric candidate without
post-hoc tuning. See the
[result](tools/mmtrain/NORMAL_CYCLE_VARIFOLD_TRANSPORT_RESULT_20261224.md).

**Stock-verified exchange development test (2026-12-23).** Using stock as an
offline surface reference raises even-ladder sampled passes from 7 to 9 across
the eight exposed fresh assets (Ottoman_01 and SchoolChair_01 to 2/7) but
leaves 0/7 assets passing the five-of-seven threshold. Variant closed on this
cohort. See the
[result](tools/mmtrain/ENDPOINT_FRESH_STOCK_VERIFIED_RESULT_20261223.md).

**Pre-registered fresh CC0 cohort result (2026-12-23).** Twelve fresh
PolyHaven CC0 models selected by frozen metadata rule; 8 weld-audit passing;
0/8 pass the asset gate (max GreenChair_01 3/7 sampled and continuous; oracle
even-level ceiling matched), versus 4/8 required for clearance. Static
exchange-knapsack candidate fails the pre-registered transfer gate on this
cohort. See the
[result](tools/mmtrain/FRESH_COHORT_RESULT_20261223.md).

**Endpoint exchange-knapsack close-out (2026-12-22).** Consolidated status,
positive development results (rounded_cube 7/7 sampled on the exposed even
ladder with source-only span rule), closed hypotheses, metric-binding
disagreement, and the pre-registered gate on a fresh licensed cohort (even
ladder, max-sampled-normal span rule, sampled binding metric, >=4/5 budgets,
baselines and complete costs) that would clear or close the candidate.
Candidate not cleared. See the
[close-out](tools/mmtrain/ENDPOINT_CLOSEOUT_20261222.md).

**Repo-fixture bracket scan and span rules (2026-12-22).** On rounded_cube the
even-level seven-budget ladder with the source-only max-sampled-normal span
rule passes the sampled gate 7/7 (continuous 2/7); the same rule recovers the
oracle span count on 4/5 assets but the even ladder passes only 1/7, 2/7, 2/7
and 0/7 on croissant, sweet_potato, crowbar_01 and torus. Exposed-fixture
result, not transfer. Candidate not cleared. See the
[result](tools/mmtrain/ENDPOINT_REPO_BRACKET_FEATURES_RESULT_20261222.md).

**Exchange-lattice theory note (2026-12-22).** Rim-parity lemma, cycle-space
characterization of boundary-preserving changes, sector-normalized legality
and commuting exchange, exact-savings knapsack, and relation to the seam-lock
Euler identity, with verification record. No method gate is claimed. See the
[theory note](tools/mmtrain/ENDPOINT_EXCHANGE_THEORY_20261222.md).

**Larger welded assets and positive-only groups (2026-12-22).** On larger
welded PolyHaven models (8k-59k faces), chinese_cabinet 2-4 passes both gates,
ceramic_vase_02 2-4 continuous only, WoodenChair_01 (2 stages) fails normals,
namaqualand_boulder_04 (59,066 faces, 4 stages, 1,457-2,423 groups) passes no
gate; ceramic_vase_03 and strawberry_chocolate_cake have no eligible stages.
Candidate not cleared. See the
[result](tools/mmtrain/ENDPOINT_LARGER_WELDED_COHORT_RESULT_20261222.md).

**Raster resolution sensitivity (2026-12-22).** At 96x96 on croissant and
sweet_potato, view wins rise (32->36, 28->32 of 40) but sampled gate passes
stay 1/5 each and continuous passes 1/5 and 2/5 (48x48: 2/5 and 2/5); stages
trade places. Resolution is not the dominant failure cause. Candidate not
cleared. See the
[result](tools/mmtrain/ENDPOINT_WELDED_RESOLUTION_RESULT_20261222.md).

**Source-only span selection on three welded assets (2026-12-22).** Oracle
sampled-gate ceilings across span-2/4 configs are 6/15, 2/15 and 3/15 targets;
minimum-continuous-distance span selection recovers 5/6, 2/2 and 2/3 (9/11
total), slightly above span-2-only (8/11), but passing targets are sparse and
depend on stock-relative image outcomes, so no source-only ladder reaches
4/5 budgets. Candidate not cleared. See the
[result](tools/mmtrain/ENDPOINT_BRACKET_FEATURES_RESULT_20261222.md).

**Oracle stage/bracket ceiling on croissant (2026-12-22).** All 28 span-2/4
snapshot pairs (17-level grid) are exchange-eligible; the frozen selector
passes sampled-gate at 6 distinct targets and continuous-gate in 14/28 configs,
while the fixed Monkey path passes 1/5. The oracle ceiling exceeds 4/5; a
source-only stage/bracket selection rule is the open task. Candidate not
cleared. See the
[result](tools/mmtrain/ENDPOINT_BRACKET_CEILING_RESULT_20261222.md).

**Baseline-anchored directional rebalancing (2026-12-22).** Anchoring the
knapsack hinge to stock's per-direction rendered SSE on 12 selection
directions worsens scoring results versus the frozen mean rule on three welded
assets (wins 88 -> 74, sampled gate 3 -> 2, continuous gate 6 -> 2).
Candidate not cleared. See the
[result](tools/mmtrain/ENDPOINT_ANCHOR_SELECTION_RESULT_20261222.md).

**Linear prediction audit and portfolio re-ranking (2026-12-22).** Additive
deltas overestimate actual rendered SSE change by 1.30-1.64x pooled while
correlating 0.71-0.97 across directions; exact 12-direction re-ranking over
20-31 candidate subsets per stage does not materially change gate outcomes
(sampled 2 vs 2, continuous 4 vs 5 on 10 budgets). Candidate not cleared. See
the
[result](tools/mmtrain/ENDPOINT_LINEAR_PREDICTION_RERANK_RESULT_20261222.md).

**Larger welded organic assets (2026-12-22).** yellow_onion adds 2 eligible
budgets both failing; long_life_food has zero eligible stages (invalid
snapshots and sector failures). Updated 21-asset welded cohort: 76/95 eligible
budgets, 608 cells, 368 strict SSE wins, 8 sampled / 17 continuous / 6 both
gate passes, no asset reaches 4/5. Candidate not cleared. See the
[result](tools/mmtrain/ENDPOINT_WELDED_LARGER_ORGANIC_RESULT_20261222.md).

**Direction reweighting scan (2026-12-22).** On croissant, sweet_potato and
crowbar_01 (15 budgets) min-max-style reweighting of the 12 selection
directions reduces strict view wins (88 -> 71/70 of 120) and budget-gate passes
(3/6 -> 2/2, 1/2); the isotropic mean rule remains better. Candidate not
cleared. See the
[result](tools/mmtrain/ENDPOINT_WELDED_VIEW_BALANCE_RESULT_20261222.md).

**Sector-normalized exchange eligibility update (2026-12-22).** Using the
Monkey protocol's sector-normalized rim equality instead of the strict disk
test rescues 10 of 80 stage slots across 16 welded assets; with 9 rescued
stages scored, the 19-asset cohort reaches 74/95 eligible budgets and 8
sampled, 17 continuous, 6 both budget-gate passes of 74 (max 2 per asset;
none reach 4/5). Candidate not cleared. See the
[result](tools/mmtrain/ENDPOINT_WELDED_COHORT_V2_RESULT_20261222.md).

**Expanded welded-cohort protocol gate (2026-12-22).** Across 19 welded
PolyHaven assets, only 65/95 stage slots are exchange-eligible; 520 view cells
give 317 strict SSE wins but only 6/65 budget passes under the binding sampled
surface statistic, 15/65 continuous and 5/65 both; no asset reaches 4/5.
Exchange eligibility (peaks >128, non-disk patches) and surface checks are the
main limits. Candidate not cleared. See the
[result](tools/mmtrain/ENDPOINT_WELDED_COHORT_PROTOCOL_RESULT_20261222.md).

**Exchange-knapsack synthesis and proposed gate (2026-12-22).** Consolidated
mechanism, multi-asset evidence (Monkey static 5/5 sampled; Lucy top stages
7/8 and 6/8 views under both surface definitions; torus/rounded_cube partial;
welded PolyHaven 2/15 sampled budget gate; feasibility and bracket-width
limits), prior-art boundary, runtime account and a proposed pre-registered
gate on three independently licensed assets with frozen selector and declared
binding surface statistic. Candidate not cleared. See the
[synthesis](tools/mmtrain/ENDPOINT_EXCHANGE_SYNTHESIS_20261222.md).

**Bracketing half-width scan on torus (2026-12-22).** Across five targets and
Delta in {18, 36, 72} (14 valid configurations), only target 828 with Delta 72
passes the budget gate under both sampled and continuous surface definitions
(pooled SSE -35.3%, 8/8 wins); all Delta 18 configurations fail and the other
13 fail on wins/pooled SSE. Bracket width and target choice strongly affect
transfer; the pass is a post-hoc configuration, not a rule. See the
[result](tools/mmtrain/ENDPOINT_BRACKET_WIDTH_RESULT_20261222.md).

**Protocol budget-gate split-metric evaluation (2026-12-22).** On the three
welded PolyHaven assets the frozen selector passes the original budget gate on
2/15 budgets under the binding sampled-surface statistic and 6/15 under the
continuous-surface diagnostic (2/15 both); no asset reaches 4/5. Per-view all
checks: 18/120 sampled, 33/120 continuous, 14/120 both. No candidate cleared.
See the
[result](tools/mmtrain/ENDPOINT_WELDED_PROTOCOL_GATE_RESULT_20261222.md).

**Normal-penalty weight scan (2026-12-22).** On the three welded PolyHaven
assets, lambda_N in {0.01, 0.03, 0.1, 0.3} gives all-check totals 14, 14, 7, 9
of 120 cells; surface distance passes fall from 56 to 40 and normal from 72 to
64 at larger weights while strict SSE wins rise slightly. Surface failures are
not simple under-regularization; the frozen 0.01 is at or near best. See the
[result](tools/mmtrain/ENDPOINT_WELDED_WEIGHTS_RESULT_20261222.md).

**Welded PolyHaven asset probe (2026-12-22).** On croissant, sweet_potato and
carved_wooden_elephant (position-welded), the frozen static rule gives 86/120
strict SSE wins, 72/120 at <=95% SSE and 14/120 all-check cells; ceramic_vase_01
has no eligible exchange stage. Transfer is partial and asset/stage dependent.
No candidate cleared. See the
[result](tools/mmtrain/ENDPOINT_WELDED_POLYHAVEN_RESULT_20261222.md).

**Independent Lucy stage transfer (2026-12-22).** The frozen static rule
(ico12 + N 0.01) on Stanford Lucy (33,446 faces) with 5 pillows repaired and
non-reducing parts merged gives 27/40 strict SSE wins, 23/40 at <=95% SSE and
14/40 all-check cells across five valid stages; the two highest-budget stages
(31,358 and 29,270 faces) pass all six checks on 7/8 and 6/8 views under both
surface definitions, while lower targets fall to 1, 0, 0. Partial transfer;
no candidate cleared. See the
[result](tools/mmtrain/ENDPOINT_LUCY_RESULT_20261222.md).

**Dense Fibonacci-direction transfer probe (2026-12-22).** With 48
Fibonacci-sphere directions (excluding within 2 degrees of scoring diagonals),
frozen 0.01 normal penalty and Monkey-pattern stages, 64 eligible cells give
47 strict SSE wins, 44 at <=95% SSE, 48 distance, 40 normal and 14 all-check
cells; torus surface passes improve but image wins remain weak on torus 4-8
(1/8) and rounded_cube 4-8 fails continuous distance. Transfer remains partial;
no candidate cleared. See the
[result](tools/mmtrain/ENDPOINT_STATIC_FIBONACCI_TRANSFER_RESULT_20261222.md).

**Monkey-pattern stage transfer probe (2026-12-22).** With stage widths matched
to the Monkey construction (indices 0-2-4-8-11-15), the frozen static ico12 +
N(0.01) rule gives 48/64 strict SSE wins, 45/64 at <=95% SSE and 16/64
all-check cells on torus and rounded_cube; rounded_cube 4-8 and 8-11 pass 7/8
all-check views each, other stages 0-2/8, and two rounded_cube stages are
exchange-ineligible. Partial transfer only; no candidate cleared. See the
[result](tools/mmtrain/ENDPOINT_STATIC_MULTIVIEW_TRANSFER_PATTERN_RESULT_20261222.md).

**Second-asset surface feasibility sampling (2026-12-22).** Random exact-savings
subset sampling (250 per stage) gives joint continuous-surface feasibility of
0/250 (torus 0-12), 1/250 (torus 12-16, rounded_cube 6-7), 10/250
(rounded_cube 0-6) and 15/250 (rounded_cube 7-16); only rounded_cube 6-7 had a
sampled feasible subset with image gain. The static rule's transfer failure is
dominated by lattice surface feasibility relative to stock. No candidate
cleared. See the
[feasibility result](tools/mmtrain/ENDPOINT_SECOND_ASSET_FEASIBILITY_RESULT_20261222.md).

**Exchange-knapsack candidate card (2026-12-22).** Records the mechanism,
guarantees, prior-art boundary, baselines and falsification gate for the
exchange-knapsack approach. The static ico12 + N(0.01) rule passes the original
sampled-surface gate 5/5 on Monkey (continuous 3/5) and fails transfer on
torus/rounded_cube; the candidate is not cleared. The original sampled-cloud
tests remain binding per the surface protocol, with the continuous diagnostic
a post-hoc caution. See the
[card](tools/mmtrain/EXCHANGE_KNAPSACK_CANDIDATE_CARD_20261222.md).

**Frozen static multi-view transfer probe (2026-12-22).** Applying the Monkey
ico12 + N(0.01) static rule unchanged to torus and rounded_cube gives 21/40
strict SSE wins, 18/40 at <=95% SSE and 0/40 all-check cells (distance 8,
normal 16). The Monkey 5/5 sampled-gate pass is fixture-specific; no general
claim follows without a transferable selector. See the
[transfer result](tools/mmtrain/ENDPOINT_STATIC_MULTIVIEW_TRANSFER_RESULT_20261222.md).

**Static multi-view endpoint selection (2026-12-22).** Scoring independent
exchanges by rendered error averaged over 12 fixed icosahedral directions
(non-scoring) plus a small stage-relative normal penalty gives 5/5 budgets
passing the original sampled-surface gate on Monkey (-10.3% to -77.7% pooled
SSE, 6-8 wins, exact faces) and 3/5 under the continuous-surface diagnostic
(continuous normal fails narrowly at 15,252 and 9,348 faces). Weights were
inspected on the fixture; prior art is close and no held-out or hardware
evidence exists. No candidate is cleared. See the
[result](tools/mmtrain/ENDPOINT_STATIC_MULTIVIEW_SELECTION_RESULT_20261222.md).

**Static regularized exchange selection (2026-12-31).** The view-independent
cost `D/Dmin + beta*(N/Nmin)` (beta 0-0.08) passes at best 3/5 budgets under
continuous surface checks and at most 1/5 under sampled checks; 12,792 faces
fails SSE/wins for every beta. Close this fixed-beta static form; no candidate
cleared. See the
[result](tools/mmtrain/ENDPOINT_STATIC_REGULARIZED_RESULT_20261231.md).

**View-dependent exchange selection prior-art review (2026-12-31).** Source
review confirms Hoppe 1997 (screen-space geometric error, frame-rate
regulation) and Lindstrom-Turk 2000 (static greedy collapse with RMS luminance
over 20 fixed views); Lambert et al. 2018 remains access-blocked. Only the
exact-budget knapsack over a commuting exchange decomposition is provisionally
distinct; the coarse-stage probe limits the practical gain to the 50-100% face
regime. No method claim is admissible without a bounded-cost hardware
evaluator, a view-dependent progressive-mesh baseline and held-out assets. See
the [review](docs/manymesh/VIEW_DEPENDENT_EXCHANGE_SELECTION_PRIOR_ART_REVIEW_20261231.md).

**Coarse-budget Monkey endpoint stages (2026-12-31).** Pillow repair (dropping
the two reversed-orientation duplicate faces present in 43/132 meshoptimizer
snapshots) yields a valid 7,872-3,942-face Monkey grid (132/132 audited,
131/131 consecutive transitions eligible). Six clean coarse stages (48 cells)
still show strict SSE wins in 41/48 (linear) and 37/48 (relative penalty), but
mean changes are only -1% to -3.5% per stage and the <=95% SSE check passes
7/48 and 4/48 cells; all checks 19/48 and 20/48. The large upper-half-grid
headroom does not transfer to coarse LOD budgets. Exploratory only. See the
[result](tools/mmtrain/ENDPOINT_COARSE_STAGE_RESULT_20261231.md).

**Lower-budget exchange-lattice feasibility (2026-12-31).** The exchange
decomposition reaches 25% faces on torus and rounded_cube (17 valid snapshots,
16/16 eligible transitions each) but on Monkey stops at 7,362 faces:
snapshots at 7,332-5,952 faces contain duplicate faces (one valid snapshot at
6,132 inside the band) and all bridges across have three non-disk patches. No
image evaluation was run at these new levels; reaching coarse LOD budgets
needs a different simplification path or exchange construction. Superseded
later this date by pillow repair (coarse-budget entry above). See the
[result](tools/mmtrain/ENDPOINT_LOWER_BUDGET_RESULT_20261231.md).

**Relative-scaled geometric penalty for endpoint selection (2026-12-31).**
Stage-relative penalties `lin/max|lin| + 5*(D/Dmin) + 0.5*(N/Nmin)` give 32/40
all-check cells on Monkey (SSE 40/40, normal 40/40, distance 34/40, mean SSE
-44.4%), matching the max-normalized penalty in scale-free form. On torus and
rounded_cube they give 0/40 all checks (distance 6/40, normal 20/40) and a
+270.6% SSE regression at rounded_cube 0-6. Exploratory; no candidate cleared.
See the [result](tools/mmtrain/ENDPOINT_RELATIVE_PENALTY_RESULT_20261231.md).

**Relative geometric-cost cap for endpoint selection (2026-12-31).** With
`G = Dsum/Dmin + Nsum/Nmin` and exact `G_min` per stage, a cap
`G <= (1+eps) G_min` is feasible in 40/40 Monkey cells for eps 0.05-0.4 with
38-40/40 strict SSE wins, but passes continuous normal 39-40/40 and continuous
distance only 16-17/40. `G_min` is 2.39-2.86, so individual D and N minima are
not jointly attainable. On torus and rounded_cube the minimum-D subset passes
continuous distance in 2/5 and normal in 2/5 stages (both only on rounded_cube
7-16). Exploratory only; no candidate cleared. See the
[result](tools/mmtrain/ENDPOINT_RELATIVE_CAP_RESULT_20261231.md).

**Geometry-regularized view-dependent selection (2026-12-31).** An exploratory
normalized D/N penalty grid on Monkey reached 33/40 all-check cells at D=0.5,
N=0.25 (continuous surface checks: distance 37, normal 35; SSE 39/40; mean SSE
-44.9%), with 8/8 all-check views at three budgets. On torus and rounded_cube
the fixed rule does not transfer: continuous checks fail in most stages even
for geometry-only subsets, and rounded_cube 0-6 keeps only 5/8 SSE wins. Weights
were selected after inspecting Monkey; this is development evidence only, not a
pre-registered gate or candidate. See the
[result](tools/mmtrain/ENDPOINT_REGULARIZED_SELECTION_RESULT_20261231.md).

**View-dependent continuous-surface diagnostic (2026-12-30).** Deterministic
continuous-triangle quadrature gives 12/40 distance passes and 6/40 normal
passes (0/40 both) for the 2026-12-28 in-view selections against stock, versus
17/40 and 21/40 sampled; signs disagree in roughly half the cells. The surface
regressions are real in aggregate, so a constrained selection mechanism is
still required. Post-hoc diagnostic only. See the
[result](tools/mmtrain/ENDPOINT_VIEW_DEPENDENT_SURFACE_20261230.md).

**Endpoint second-asset probe (2026-12-30).** On torus and rounded_cube the
17-snapshot grid gave valid commuting-exchange stage decompositions (five
pairs; max side <=128; zero reversed reuse). In-view exact-budget selection won
strict SSE in 39/40 cells (37/40 at <=95%), but sampled distance/normal passed
in 16/14 cells and all six checks in 6/40. The decomposition and image signal
are not Monkey-specific; constraint handling, deployable evaluation, prior-art
review and held-out assets remain open. No candidate is cleared. See the
[protocol](tools/mmtrain/ENDPOINT_SECOND_ASSET_PROTOCOL_20261230.md) and
[result](tools/mmtrain/ENDPOINT_SECOND_ASSET_RESULT_20261230.md).

**Endpoint runtime selection cost account (2026-12-29).** Per-view stage
selection needs the fine snapshot plus added patch faces (1.09–1.24× a fine
rasterization) and a source reference pass (1×), total 2.09–2.77× at selection
resolution, plus a 0.002–0.003 s Python knapsack; it reproduces the archived
selections exactly. This is a CPU account, not GPU timing or a deployment; the
source-resolution reference requirement for error weighting is recorded as an
open cost. See the [cost account](tools/mmtrain/ENDPOINT_RUNTIME_SELECTION_COST_20261229.md).

**Constrained view-dependent endpoint selection (2026-12-29).** An exploratory
grid over normalized N/D linear penalties (lambda 0.02-0.2) kept 40/40 image
wins but passed sampled distance/normal checks in only 15-24 cells and all six
checks in 9-12 of 40 (D at 9,348 faces: 8/8). Close this fixed linear-penalty
form; the constrained subset-selection problem remains open only for a
different mechanism. No candidate is cleared. See the
[result](tools/mmtrain/ENDPOINT_CONSTRAINED_SELECTION_RESULT_20261229.md).

**View-dependent rendered-error LOD prior-art gate (2026-12-29).** View-dependent
selective refinement (Hoppe 1997), image-driven simplification (Lindstrom and
Turk 2000), rendering-error simplification metrics (Zhou et al. 2002) and
direction-evaluable view-dependent patch metrics (Lambert et al. 2018) cover
the components of the 2026-12-28 proxy. The provisional distinction is limited
to exact-budget knapsack selection over an offline commuting-exchange
decomposition. No view-dependent method claim is admissible without a distinct
operation or guarantee, a bounded-cost evaluator that needs no scoring views,
and a view-dependent progressive-mesh hardware baseline. See the
[prior-art delta](docs/manymesh/VIEW_DEPENDENT_IMAGE_ERROR_LOD_PRIOR_ART_DELTA_20261229.md).

**Endpoint view-dependent selection proxy (2026-12-28).** Computing exact
per-operation additive SSE terms in each scoring view and solving the exact
savings knapsack beat same-face stock in 40/40 (budget, view) cells on SSE,
SSIM, FLIP and XOR; all meshes were exact-face and boundary-eligible. Sampled
surface distance/normal checks passed in only 17/40 and 21/40 cells (all checks
9/40). Per-operation terms changed substantially under 1–5° direction rotation
(Spearman 0.19–0.87, up to +143.5% SSE regression), so coarse direction tables
are closed as a deployment path. This is an oracle proxy, not a deployable
method; the next gate requires bounded-cost per-view evaluation that does not
use scoring views, constraint-preserving selection, and source-level prior-art
review against view-dependent refinement and image-driven simplification. See
the [protocol](tools/mmtrain/ENDPOINT_VIEW_DEPENDENT_SELECTION_PROTOCOL_20261228.md)
and [result](tools/mmtrain/ENDPOINT_VIEW_DEPENDENT_SELECTION_RESULT_20261228.md).

**Seam-lock structure preflight (2026-12-27).** The exact node identity
`F = 2I + 2V_b - B - 2 chi` and the inequality `F >= B - 2` (minimum slack 26)
were verified on all 417 Monkey hierarchy nodes, so stored face counts are not
set by the face-boundary floor. The frozen 79-node 7,872-face cut has 1,740
internal seam edges, 1,668 shared-edge vertices, 1,821 locked vertices and a
45.28% lock fraction (124 leaves: 2,253 seams, 28.71%). This is a structural
derivation and audit on one instance, not a method candidate or a quality
result; any construction that reduces the locked fraction at fixed faces still
needs its own pre-registered quality and cost gate. See the
[protocol](tools/mmtrain/SEAM_LOCK_ISOPERIMETRY_PROTOCOL_20261227.md) and
[result](tools/mmtrain/SEAM_LOCK_ISOPERIMETRY_RESULT_20261227.md).

**Certified Hausdorff simplification prior-art gate (2026-12-27).** SIGGRAPH
2026 TOG papers already cover exact GPU Hausdorff distance and
Hausdorff-bounded QEM simplification (PQ-Free HD, DOI 10.1145/3811324;
certified GPU Hausdorff distance, TOG 45(4) Article 47). The Alfrink/Roßmann
clustered QEM error paper is confirmed in ACM TOPC 13(3-4), DOI 10.1145/3821431,
with full text still unfetched. No error-bound or certified-guarantee claim is
open without a distinct operation; these works are baselines. See the
[prior-art delta](docs/manymesh/CERTIFIED_HAUSDORFF_SIMPLIFICATION_PRIOR_ART_DELTA_20261227.md).

**Endpoint geometric selection gate (2026-12-26).** Five pre-registered
view-independent selectors on the five frozen budgets of the Monkey endpoint
trace were scored against the same-face stock snapshots. The best, symmetric
surface distance, passes the full frozen gate at only 1/5 budgets (9,348 faces,
−12.8% pooled SSE, 6/8 strict wins); normal disagreement, area change, combined
and uniform pass 0/5. D improves pooled SSE at 4/5 budgets but regresses
sampled distance or normal agreement there. Diagnostic per-operation Spearman
correlation with the diagonal additive SSE term falls from 0.39 to 0.06 across
budgets. A post-hoc split-half audit shows that even two disjoint 4-view halves
of the scoring directions rank operations at only median Spearman 0.20–0.38.
Close view-independent geometric selection on this trace; a successor needs a
contextual pose-aware or statistical estimate of per-exchange rendered error.
See the [protocol](tools/mmtrain/ENDPOINT_GEOMETRIC_SELECTION_PROTOCOL_20261226.md),
[result](tools/mmtrain/ENDPOINT_GEOMETRIC_SELECTION_RESULT_20261226.md), and
[reliability audit](tools/mmtrain/audit_endpoint_view_transfer_ceiling.py).

**Endpoint exchange gate (2026-12-21).** The six-stage Monkey stream
reaches all 3,937 parity-compatible face counts. Close XYZ additive
selection at zero of five complete passes. Given the scoring views,
exact joint selection beats additive selection by at least 5% SSE at
only one of five budgets. Keep the [oracle and representation](tools/mmtrain/ENDPOINT_REFINEMENT_RESULT_20261221.md)
as development controls. Any new selection mechanism needs a distinct
prior-art case, predictive performance on unseen views and safeguards
for sampled geometry before independent confirmation.

**Exact forest limit (2026-12-21).** At 7,872 faces the proved minimum
three-view shaded SSE on the frozen Monkey forest is 4.42258 times that
of the eligible meshoptimizer v1.3 whole-mesh witness. The optimal joint
cut gained only 0.1345% over fine-context additive scoring. Zero-error
silhouette selection saved 1.50% of faces relative to greedy. Both missed
5%. Close these configurations and require a change to the available
geometry to address this gap. Compare future construction with direct
stock substitution at the same 71 regional quotas and boundaries
(676,015 SSE), the three-root control (405,036), and the whole-mesh
witness (369,888). See [results and scope](tools/mmtrain/REFINEMENT_SUPPORT_RESULT_20261221.md).

**Auxiliary raster-circuit feasibility (2026-12-21):** the same Monkey
coverage model was encoded with local selection copies and per-sample OR
chains. Minimum-degree elimination reached a 32-variable bag (32 GiB),
triggering the frozen 8 GiB stop gate; remaining orderings were not run. Close
this encoding. It is standard factorization of the already-closed raster
selection mechanism, not a new candidate. See the [result and receipt]
(tools/mmtrain/AUXILIARY_RASTER_CIRCUIT_SCOPE_RESULT_20261221.md).

**Cut-raster separator feasibility (2026-12-21):** adding the frozen exact
48x48 four-sample pixel scopes to the 417-node Monkey parent-child graph
produced heuristic induced widths 78–80. A 36-variable pixel scope induces
a `K_36`, so every ordering has width at least 35 and a 512 GiB optimistic
binary table. Close this separator representation; no factor prototype is
authorized by this screen. See the
[protocol, result, and receipt]
(tools/mmtrain/CUT_RASTER_SEPARATOR_SCOPE_RESULT_20261221.md).

**Shared-ID private-reuse floor (2026-12-21):** a corrected overlap-aware
bundle bound passed 55,440 exhaustive tiny prefix/completion checks, but its
root floor equaled the compulsory distinct-visible-ID floor in all 1,536 real
fit views. The P-prefix form was monotone and stayed below the same floor, so
it pruned nothing and is closed. The v2 screen used a faulty set subtraction
and is superseded. Do not continue this bound family or restart fixed-partition
search from it. See the [corrected result and v3 receipt]
(tools/mmtrain/RESET_BUNDLE_PRIVATE_REUSE_FLOOR_RESULT_20261223.md). The next
research step is a source-led, mechanism-distinct algorithm candidate.

**Shared-order deletion bound (2026-12-21):** coupling fit views through a
common full-stream bundle order and bounding the LRU effect of deleted
two-range segments passed 576 tiny route checks. Its 9-bundle exact-oracle
bound did not prune a legal leaf; the 47-bundle assignment-relaxed bound
reached 81.3–81.4% of P but stayed below the P incumbent. Treat this as a
checked lower bound, not a cleared candidate, and do not launch another
47-bundle search from this result. See the
[derivation and scale screen](tools/mmtrain/RESET_BUNDLE_SHARED_ORDER_DELETION_BOUND_RESULT_20261221.md)
and [reproduction probe](tools/mmtrain/probe_reset_bundle_shared_order_deletion_bound.py).

**Visible-hull bundle floor (2026-12-21):** the per-bundle mandatory face-span
floor passed 864 tiny checks but was below the compulsory-ID floor on every
one of 768 real views. Close this refinement. See the
[result and probe](tools/mmtrain/RESET_BUNDLE_HULL_FLOOR_RESULT_20261221.md).

**Exact LRU-state quotient audit (2026-12-21).** Distinct full recency states
are distinguishable by a finite suffix: after inserting enough fresh IDs,
one can evict an item in one ordering but retain it in another. The constructive
proof passed 4,592,914 unordered-pair checks for capacities 1–4. This rules out
a generic exact quotient of arbitrary LRU orders. It does not rule out merging
actual reset bundles with identical terminal states and downstream costs; no
such equivalence audit has been run. See the
[proof and verifier](tools/mmtrain/LRU_STATE_DISTINGUISHABILITY_RESULT_20261221.md).

The follow-up exact reset-bundle audit found zero duplicate terminal LRU
states and zero interchangeable pairs across 366 bundles in the frozen
14-variant cohort. It checked identical ordered index traces, per-face fit and
exposed-test visibility, and all directed transition signatures. Close exact
duplicate bundle merging under that sufficient rule; no abstract quotient or
approximation bound has been tested. See the
[protocol and result](tools/mmtrain/RESET_BUNDLE_EXACT_EQUIVALENCE_RESULT_20261221.md).

**Joint draw/cache route state preflight (2026-12-24).** For any route prefix,
its minimum two-range submitted-face count is no greater than that of any
completion. This gives a safe exact per-view fit-cap prune. Carried LRU misses
are not monotone under insertion (capacity two: `[a,b,c,a,d]` has five misses,
while `[a,b,a,c,a,d]` has four), so prefix miss counts cannot serve as a safe
branch-and-bound lower bound. The remaining route score depends on whole-route
view endpoints and cache continuity across the omitted gap. This formalizes
the exact state needed but does not establish useful pruning or a novel
solver; standard branch-and-bound / larger Held-Karp is not cleared. See the
[mathematical preflight](tools/mmtrain/JOINT_DRAW_CACHE_ROUTE_MATHEMATICAL_PREFLIGHT_20261224.md).
The exact DFS implementation then matched both independent nine-bundle
route-count and optimum receipts, but on each 47-bundle 104559 case it hit the
frozen 5,000,000-prefix ceiling with no complete route reached (3.48M and
2.95M prefixes rejected by the cap). No scale-case score was produced. Close
this plain prefix-pruning search; the route objective remains open only for a
solver with a stronger exact lower bound or proven state compression. See the
[protocol and result](tools/mmtrain/RESET_BUNDLE_PREFIX_CAP_PRUNE_RESULT_20261224.md).
The follow-up added the sum of per-view distinct visible vertex IDs as a
compulsory cold-miss lower bound. It preserved the exact nine-bundle routes,
but pruned zero prefixes on all cases; both 47-bundle searches again hit the
limit with no complete routes. The incumbent remained P and exposed misses
were +16.92% against A and +0.36% against Z. Close this bound and this fixed
partition search path. A next theory pass needs an admissible lower bound that
captures remaining transition costs, or a proved state quotient preserving
both face caps and carried-cache score; validate against exact small instances
before another scale run. See the
[compulsory-miss result](tools/mmtrain/RESET_BUNDLE_COMPULSORY_MISS_BOUND_RESULT_20261224.md).
The two-range mandatory-core bound now passes 1,440 exhaustive toy
prefix/completion checks. On the two exact 73858 P routes its complete-prefix
bound is within 0.0172% and 0.00475% of P's fit misses. This makes it worth
studying a composable update, but does not establish pruning on competing
routes or viable search cost. Preserve the prior-art caveat and require exact
9-bundle search parity before any new 47-bundle run. See the
[bound derivation and strength result](tools/mmtrain/RESET_BUNDLE_MANDATORY_CORE_BOUND_RESULT_20261224.md).

The reset-bundle transition relaxation passed its separate exhaustive tiny
check and matched the direct bound at every prefix of four P routes. Incremental
evaluation cut the 47-bundle route traversal to about 2.2 seconds, but Python
branch-and-bound did not reach its first progress report and was manually
interrupted. No exact-search result exists. Continue only with a batched or
compiled nine-bundle parity run before reconsidering the 47-bundle screen; see
the [transition result](tools/mmtrain/RESET_BUNDLE_TRANSITION_LOWER_BOUND_RESULT_20261224.md).

The exact-adjacency refinement passed 29,376 tiny completion checks and raised
the 47-bundle P-prefix bound from 88.4% to 92.3–92.6% of P's score. It still
pruned zero of the ten fit-legal nine-bundle oracle leaves. Do not treat this as
a method result; the next research step must open a distinct algorithm
mechanism, while this bound remains a checked solver aid. See the [exact-arc
result](tools/mmtrain/RESET_BUNDLE_EXACT_ARC_BOUND_RESULT_20261225.md).

**Mandatory two-root forest bound (2026-12-25):** a metric-conditional
minimum-spanning-forest relaxation passed 18,480 tiny prefix/completion checks
and rejected the known nonmetric LRU counterexample. On all 1,536 frozen
real fit views, however, its raw forest term stayed below the already-known
compulsory visible-index floor. It pruned zero of the ten exact 73858 leaves;
its early-prefix gains over the prefix-local arc bound came from that existing
global floor, not from forest connectivity. Close this bound configuration.
Any route successor must contribute beyond the global compulsory floor before
another search. See the [protocol and result](tools/mmtrain/RESET_BUNDLE_TWO_ROOT_FOREST_RESULT_20261225.md).

A K=2 example gives raw arcs `c(2,0)=6 > c(2,4)+c(4,0)=5`, while an exact
check found raw transition and cold-source triangles hold on all four frozen
73858/104559 P matrices, with worst bundle-triangle slack of at least 108
misses. This is instance evidence only. The universal K-shift theorem remains
valid, but its 1,152-miss offset is 94.27% / 96.89% of the nine-bundle P
scores; the per-view two-range face-cap objective is still uncovered. The
metric observation may support a stronger exact completion bound, which must
first show safe admissibility and nonzero pruning on the existing exhaustive
nine-bundle oracle leaves. See the [proof, scale check, and empirical receipt](tools/mmtrain/RESET_BUNDLE_SHIFTED_METRIC_RESULT_20261225.md).

The first distinct suffix bound tried to exploit the known two-range structure:
each unvisited bundle can contribute at least `max(0, distinctVisibleVertices
- 2K)` misses across at most two selected fragments. It passed 4,320 exhaustive
tiny checks, but the bound was zero on all four real P partitions and pruned
zero of the ten exact fit-legal leaves. Close this configuration; the next
bound needs positive real-view signal. See the
[result](tools/mmtrain/RESET_BUNDLE_SUFFIX_FRAGMENT_FLOOR_RESULT_20261225.md).

The four-boundary follow-up uses full-bundle reset floors while dropping the
four largest possible partial-bundle charges. It passed 1,887,840 exhaustive
toy checks and all 100 prefix/completion checks on the ten exact 73858 leaves,
with ten strict strengthenings, but still exceeded the P incumbent at zero
prefixes and pruned zero leaves. Close this bound configuration. The 104559
suffix profiles are diagnostics only; no combined candidate bound was scored
there. See the [protocol and result](tools/mmtrain/RESET_BUNDLE_FOUR_BOUNDARY_FLOOR_RESULT_20261221.md).

The follow-up two-path assignment relaxation uses checked raw transition
triangles and minimizes over up to four possible partial active bundles. It
passed 1,887,840 tiny checks plus all 100 exact 73858 prefix/completion
checks, strengthening 50; however, the root bound reached only 33.0–33.4% of
P's miss score and pruned zero legal leaves. Close this solver-bound
configuration. Reopening the fixed-partition route line needs a materially
stronger state or guarantee, not another small variant of the same bound.
See the [protocol and result](tools/mmtrain/RESET_BUNDLE_TWO_PATH_ASSIGNMENT_RESULT_20261221.md).

**Fixed-order three-range LRU oracle (2026-12-23).** An exact per-view fit
oracle on 384 73858 ManyMesh views could omit up to two invisible gaps while
respecting the P two-range face cap. It reduced modeled LRU-128 misses by only
3.026% (and faces by 2.639%), below the 5% gate. Peak DP state count was 443;
runtime was 326 s. Because each view used its true fit mask, this is already an
upper bound on a shared selector for the same order and objective. Close this
fixed-order line; a successor needs a changed face order or a distinct
rendering-cost mechanism. See the [result](tools/mmtrain/LRU_AWARE_MULTI_RANGE_SELECTION_RESULT_20261223.md)
and [probe](tools/mmtrain/probe_lru_multi_range_real_view.py).

**Final-resolve pullback identity (2026-12-23).** For a fixed linear resolve
`A`, squared final-image loss is exactly `e^T A^T W A e`; the 4-sample witness
shows a ranking reversal against independent sample MSE. The algebra passed
2,000 deterministic operator checks. This is standard linear algebra, and its
edit expansion matches the residual-interaction form already screened in
multi-collapse work; it does not clear a method. See the
[derivation and verifier](tools/mmtrain/FINAL_RESOLVE_PULLBACK_IDENTITY_20261223.md).

**Exact nine-bundle cache oracle (2026-12-22).** Held-Karp found globally
optimal whole-stream LRU-128 bundle routes for both 73858 variants, with
3.28–4.09% fewer misses than P. Both routes exceeded P's per-view fit face
cap (by up to 52 and 75 faces); exact exposed-test two-range misses improved
only 0.95% versus P and 0.14% versus Z, while submitted faces rose 1.95%.
Close this cache-only oracle under its gate; it is not an exact joint solver
and has no novelty or GPU result. See the
[protocol](tools/mmtrain/RESET_BUNDLE_HELD_KARP_ORACLE_PROTOCOL_20261222.md),
[result](tools/mmtrain/RESET_BUNDLE_HELD_KARP_ORACLE_RESULT_20261222.md),
and [verified receipt](out/reset-bundle-held-karp-73858-20261222.json).
The exact face-cap constrained follow-up enumerated all 362,880 routes per
variant and retained only 4 and 6 under P's 384-view fit cap. Its paired test
misses were 0.29% lower than P, 0.52% higher than Z, and 15.55% higher than
direct culling A, at equal submitted faces to P. Close this fixed-partition
cache-only oracle; a joint solver and other partitions remain open. See the
[protocol and result](tools/mmtrain/RESET_BUNDLE_FACE_CAP_ORACLE_RESULT_20261222.md)
and [receipt](out/reset-bundle-face-cap-oracle-73858-20261222.json).
The exact fit-only joint replay then scored carried LRU-128 misses on each
view's two retained draw ranges, rather than the full face stream. It selected
4/6 face-cap-legal routes and matched P's face total, but exposed misses were
only 0.289% below P and 0.523% above Z. Close this exact objective on the
fixed partition; its receipt and independent verifier are recorded in the
[joint-oracle result](tools/mmtrain/RESET_BUNDLE_TWO_RANGE_JOINT_ORACLE_RESULT_20261223.md).
Scoring all 10 fit-cap-legal routes on the already exposed directions gives
the same route minima as fit-only selection and still misses the 5% gate.
There is no remaining selector headroom in this finite partition; see the
[exposed-oracle upper bound](tools/mmtrain/RESET_BUNDLE_TWO_RANGE_EXPOSED_ORACLE_RESULT_20261223.md).

**Span-only hypergraph ordering (2026-12-22).** The paper-level FORCE baseline
cut holdout submitted faces by 5.42% versus packet tour P, but increased
carried LRU-128 misses by 74.31%; versus signed order Z it saved 4.73% faces
and increased misses by 75.44%. Close FORCE and cut/span-only face ordering
under this fixed-order protocol. Any successor must preserve or explicitly
optimize cache locality jointly with view-span/gap cost. The exact replay and
source hashes are in the [FORCE receipt](out/force-face-order-20261222-v2.json)
and [protocol](tools/mmtrain/FORCE_FACE_ORDER_PROTOCOL_20261222.md). This is a
modeled screen; it did not trigger a GPU run.

**Cache-reset bundle factorization (2026-12-22).** Full packet bundles with at
least 128 distinct IDs erase the incoming LRU-128 state. Directed transition
weights plus exact partial-boundary simulation reproduced all 5,712 P fit/test
routes and 2,688 randomized bundle routes; current meshes compress to 9–47
bundles. This makes exact carried-cache scoring cheaper to evaluate. It does
not itself improve the order. Before an optimizer screen, require a source-
checked solver distinction beyond Hoppe/Han cache-aware ordering, and constrain
fit submitted faces to P's budget. See the
[result](tools/mmtrain/CACHE_RESET_BUNDLE_RESULT_20261222.md).
The exact-score local-search follow-up enumerated all bundle rotations and
prefix/suffix reversals under P's per-view fit face budget. It accepted no
moves on any of 14 variants; test LRU misses were unchanged from P, 0.645%
higher than Z, and 13.647% higher than A. Close this fixed partition and move
set. A new screen needs a materially different solver state or operation, not
more rounds of the same neighborhood. See the
[receipt-backed result](tools/mmtrain/RESET_BUNDLE_ORDER_SCREEN_RESULT_20261222.md).
The subsequent reset-prefix identity reduces each exact transition to its
cold miss count plus a correction from the ordered incoming state. It passes
11,796 directed transitions and 448 arbitrary-state checks, but the prefixes
contain most of current bundle streams and the identity supplies no new solver.
The attractive set-overlap shortcut is invalid because LRU recency order
affects eviction before first use. Keep this as a score-representation lemma,
not a route candidate. See the
[protocol and result](tools/mmtrain/RESET_BUNDLE_PREFIX_IDENTITY_RESULT_20261222.md).
The face-budget side now has an associative longest-gap summary over bundle
concatenations. It reproduced 51,408 endpoints and 5,000 algebra checks; after
preprocessing, query time was 3.49x lower and nine-route all-in time was 3.5%
higher. This can support a large candidate search, but no solver or route gain
has been demonstrated. Any next search must make many enough route queries to
amortize summaries and must still optimize cache transitions and face caps
together. See the
[frozen protocol and result](tools/mmtrain/TWO_RANGE_SUMMARY_MONOID_RESULT_20261222.md).
An abstract reduction proves general reset-bundle LRU-128 route thresholding
NP-hard, even for 86-face bundles and degree-two directed Hamiltonian-path
instances. Six named and 120 deterministic random completions, plus all 1,699
degree-bounded loopless digraphs on four vertices, yield closed connected
orientable 2-spheres; the max-degree-two face-incidence construction proves
the general completion is genus zero, and Steinitz implies an intersection-
free convex R3 realization. No coordinates or physical camera visibility
witness are constructed. The result gives no practical
solver or rendering gain. Keep the closed fixed neighborhood closed. See the
[reduction](tools/mmtrain/RESET_BUNDLE_HAMILTONIAN_REDUCTION_RESULT_20261220.md)
and [manifold extension](tools/mmtrain/RESET_BUNDLE_MANIFOLD_REDUCTION_RESULT_20261221.md).

**Packet boundaries (2026-12-20).** [The cold objective](tools/mmtrain/PACKET_RANK_RESULT_20261220.md)
is solved for these consecutive packets and 384 fit cameras. Reordering
by [signed two-piece edits](tools/mmtrain/PACKET_SPLICE_RESULT_20261220.md)
missed the 5% hardware gate against direct cache culling and the
Hamming tour. A weighted run bound explains only 13.54% of observed
test fill. Keep general permutations and draw-aware partitioning open.
Use matched draw budgets, direct cache culling, the packet tour and
signed edit controls before claiming additional hardware savings.
The fixed-order two-range fill has an exact [cut-area minus gap-rebate
identity](tools/mmtrain/PACKET_TWO_RANGE_CUT_IDENTITY_20261221.md), verified
on 5,712 fit/test masks. It does not include carried LRU cost; a candidate
must optimize both terms together.
The post-hoc [P/Z attribution](tools/mmtrain/PACKET_SPLICE_CUT_DECOMPOSITION_RESULT_20261221.md)
finds that Z's 6,655-face reduction is driven by 9,309 fewer cut-area units,
with 2,654 fewer gap-rebate units offsetting part of it. This is not a new
solver result and does not change the measured-invocation gate.
The [timing follow-up](tools/mmtrain/PACKET_SPLICE_TIMING_RESULT_20261220.md)
matched captured pixels and missed the 5% average pass-time gate.
The [active-packet scalarization](tools/mmtrain/PACKET_DRAW_COST_RESULT_20261220.md)
trades away two-range face savings while reducing packet count. Close
λ=0–64 under the tested fit objective. Keep the joint order and draw
problem open.

The exact [draw-aware partition Pareto frontier](tools/mmtrain/PACKET_PARTITION_PARETO_FRONTIER_RESULT_20261222.md)
contains 56,147 unsupported points across fourteen parents, but the exposed
test oracle gains only 0.74% mean submitted faces over the scalarized oracle,
with no change from two draws. The frozen pass condition was impossible for
distinct nondominated points, so this is diagnostic evidence only. A successor
needs a fit-only selector with a meaningful runtime resource budget and fresh
confirmation views before hardware work.
The fit-only selector is now implemented and replayed: exact 384-view fit
submitted-face scoring selected unsupported points for 13/14 parents, but its
existing 24-direction test replay improved only 0.318% across seven paired
assets. This is below the 5% hardware trigger and is not independent
confirmation. Close this selector screen. Reopen the packet branch only after
mechanism-level prior-art review identifies a distinct operation or guarantee
and a frozen rule is evaluated on fresh licensed views/assets. See the
[protocol and result](tools/mmtrain/PACKET_PARTITION_FIT_FACE_SELECTOR_RESULT_20261222.md).
Exact carried LRU-128 replay of those selected routes found a 1.228% miss
reduction over the λ-supported fit selector on the same exposed directions;
all seven paired assets improve, but the 5% gate fails. Do not run GPU timing
or expand this selector. Any packet successor needs a distinct source-checked
solver operation and a fresh licensed cohort. See the
[LRU replay result](tools/mmtrain/PACKET_PARTITION_FIT_SELECTOR_LRU_REPLAY_RESULT_20261222.md).

The [whole-packet relocation screen](tools/mmtrain/PACKET_RELOCATE_RESULT_20261220.md)
cut the training score by only 0.20% in aggregate and regressed the
exact two-range count on all fourteen exposed variants, by 5.66% against
P and 6.51% against Z. Close this bounded randomized neighborhood.
Continue only with an objective that directly represents merged-draw
cache reuse and evaluate against untouched assets and views.

The [exact cold-LRU gap selector](tools/mmtrain/PACKET_CACHE_GAP_RESULT_20261221.md)
adds an exact range scorer from reuse distance and 2D dominance queries.
Across K=16, 32, 64 and 128, it saves under 0.009% modeled misses on the
24 exposed views. This misses the 5% GPU-count trigger by a wide margin.
Close single-gap selection under independent cold draws. A next candidate
must change the face order or represent reuse between the actual draw
segments, then beat direct culling at equal guarded coverage.

The [carried-state LRU follow-up](tools/mmtrain/PACKET_WARM_CACHE_GAP_RESULT_20261221.md)
exactly models state transfer between the two draw ranges, with an
exhaustively checked convergence shortcut. It improves test misses by only
0.00782% at K=32 (paired 95% asset interval [−0.01477%, −0.00235%]) and
increases submitted faces by 0.00472%. The 5% GPU trigger is not met. Close
this fixed-order one-gap selector. Continue the packet line only with a
method that changes order/placement or directly targets cross-segment reuse
and has a credible path to the predeclared hardware threshold.

The [per-view index-floor audit](tools/mmtrain/PACKET_VIEW_CACHE_FLOOR_RESULT_20261221.md)
finds 32.05% modeled headroom at LRU-128, with a paired asset interval of
[28.78%, 35.16%]. This only says that a broad cache-order search is not ruled
out by the unique-index floor. It is not a predicted or measured gain. Before
implementing a shared-order optimizer, require a source-checked solver
distinction beyond established view-dependent/cache-locality ordering, then
use exact per-view two-range cache costs on a held-out direction cohort and
the existing 5% hardware-invocation gate against direct cache culling and
packet routes.

The [per-view meshoptimizer oracle](tools/mmtrain/PACKET_PER_VIEW_MESHOPT_ORACLE_RESULT_20261221.md)
attains the unique-ID floor on all 336 test-view pairs at K=128 and reduces
the shared `N` route's modeled misses by 32.05%. It relies on a distinct
per-view order for every camera and leaves storage/build/update costs
uncharged. Treat it as an oracle control only. The next unresolved mechanism
is a source-checked shared-order solver that recovers useful gain with a
bounded resident order budget. Cache-aware view-dependent ordering is close
prior art, so no method claim is cleared by the oracle result.

The [fixed Borda consensus control](tools/mmtrain/PACKET_BORDA_SHARED_ORDER_RESULT_20261221.md)
aggregated 384 per-view cache-reordered ballots into one order per variant.
It increased modeled misses on all 14 variants by 73.8% at LRU-128
(paired 95% asset interval [+46.9%, +101.7%]); LRU-32 and 64 regressed more.
Close this equal-weight rank aggregation and do not spend GPU time on it.
The result does not invalidate the per-view floor or close all shared-order
methods. Any next candidate needs a distinct, source-checked solver operation
and a plausible path to the existing 5% hardware gate before implementation.
The [prior-art delta](docs/manymesh/PACKET_VIEW_CACHE_ORDER_PRIOR_ART_DELTA_20261221.md)
shows that view/keyframe clusters with a bounded bank of cache-efficient
triangle orders were already published by Han and Sander (2017), with related
view-indexed constrained cache orders in Han et al. (2018). Do not reopen this
line with rank-weight, medoid, or representative-view variants. A successor
must change the state/representation or solver operation and specify a
nontrivial guarantee before another implementation screen. Kerbl et al. (2018)
also published a GPU batch-predictor and batch-aware face-order optimizer.
The packet screens measured vertex-shader invocations directly but did not
include Kerbl's orderer as a comparison arm. Any future triangle-order claim
must reproduce or faithfully port its relevant Intel batch variant and include
it beside the direct hardware controls; see the
[prior-art delta](docs/manymesh/PACKET_VIEW_CACHE_ORDER_PRIOR_ART_DELTA_20261221.md).
The frozen paper-level, low-cost Kerbl port has now been screened on seven
paired development assets. It increased LRU-128 misses by 8.59% on average
(paired 95% asset-bootstrap interval +6.42% to +10.97%), so it failed the
predeclared 5% reduction gate and did not proceed to hardware. This closes
that modeled comparator path. It is not an exact `gbatch.intel` reproduction;
the source-level comparison gap remains if a materially new triangle-order
candidate is proposed. See the
[screen result](tools/mmtrain/KERBL_PAPER_PORT_RESULT_20261221.md).

**Stable camera slots (2026-12-20).** Close the [fixed mask
configuration](tools/mmtrain/STABLE_CUT_RESULT_20261220.md). The cut
missed the 5% hardware invocation gate against direct cache culling
and 16-face blocks. Primal and dual witnesses leave only 0.0602%
mean improvement in the fitting charge. Further solver changes cannot
reach the fit target. A different mask or reuse model still needs the
same strong controls. No draw-time claim follows from this test.

**Two ranges (2026-12-20).** Close the [tested angular layouts](tools/mmtrain/TWO_RANGE_RESULT_20261220.md).
The four-pole order missed the 5% incremental count target and both
two-range selectors lost to full cache order on Iris Xe. The
[owner reassignment screen](tools/mmtrain/TWO_RANGE_CAPACITY_RESULT_20261220.md)
excludes the guarded four-pole order under the two 128-entry policies.
The 256-entry and unrestricted-policy interval tests remain inconclusive.
Any new face placement should measure vertex work and compete with both
the single and split full cache orders at equal pixels.

**Sector lookup (2026-12-20).** Close the [two 32-sector orders](tools/mmtrain/SECTOR_MERGE_RESULT_20261220.md)
and their tested compact encoding. The aligned run misses the
increment over the best sector control and loses with free exact
endpoints. All fourteen 880-byte tables meet independent upper bounds
for their fixed orders and code family. Further allocation changes
alone cannot improve them. The single-range global optimum remains open.

**Nested camera regions (2026-12-20).** Close exclusive, nested
circular certificates for the 5% incremental face target on this
cohort. The [analytic screen and numerical bound](tools/mmtrain/NESTED_CAP_RESULT_20261220.md)
show a 1.21% improvement over fixed centers and at most 4.69% with
unlimited levels against refined static thresholds. Allowing a row to
claim one cap per end raises this upper bound to only 4.74%. Neither
bound applies to noncircular regions, unions of incomparable caps
on the same end or arbitrary exact endpoints.

**One-range submission (2026-12-20).** Close both the twelve-cap
layout and its center-trained transfer variant. Exact cap counts miss
both thresholds. With free lookup, the fixed center order submits
1.74% more faces than the best control per mesh on 144 new directions.
The [group relaxation](tools/mmtrain/ONE_RANGE_RESULT_20261220.md)
leaves a 13.91 percentage point gap between realized control savings
and their possible improvement ceiling. Reconsider only with a new
mechanism that sustains an advantage against component sorts and
local search on new views.

**Flat record limits (2026-12-20).** The [Vulkan counter check](tools/mmtrain/PROVOKING_COUNTER_RESULT_20261220.md)
misses both the 10.67% typical invocation and 5% draw thresholds.
Strict duplicate equality failed on the initial grid run. Even after
dropping unique IDs, [minimum exact record counts](tools/mmtrain/FLAT_RECORD_BOUND_RESULT_20261220.md)
save only 9.14% versus one record per triangle and 0.76% versus
greedy. Close the exact assignment screen. Additional ordering work
would need a separately justified cost mechanism.

**Provoking vertex gate (2026-12-20).** Close the tested nested assignment
for draw savings. It passes the discrete and image checks but misses
the 5% GPU gate twice. The uniform-offset optimum improves 32-face
expected references only 2.50% more than the nested assignment. It
misses the separate GPU preflight. A smaller predicted reference count
alone is insufficient. The same matroid stream also optimizes any fixed
nonnegative nonincreasing reuse-gap price, including arbitrary mixtures of
uniform-offset batch widths; this strengthens the model guarantee but does
not change the measured result or reopen the draw-savings line. See the
[paired results](tools/mmtrain/PROVOKING_BATCH_RESULT_20261220.md) and
[rank-profile corollary](tools/mmtrain/SLIDING_PROVOKING_PROTOCOL_20261220.md#corollary-arbitrary-width-mixtures-and-decreasing-gap-prices).
Kenzel et al. (PACMCGIT 2018) already establish within-batch vertex
uniquization for fixed and unique-count-limited consecutive batches. The
uniform-offset rank-profile theorem is a narrower mathematical distinction,
not a broad batch-reuse novelty claim; its remaining 2.50% modeled advantage
over N does not meet the GPU advancement gate. Keep the line closed. See the
[source comparison](tools/mmtrain/SLIDING_PROVOKING_PROTOCOL_20261220.md#additional-primary-source-check-2026-12-21).

**Bounded deletion gate (2026-12-20).** Close exact planar cleanup
for this cohort by the [surface bound](tools/mmtrain/EXACT_SURFACE_HEADROOM_20261220.md).
The [single round with a disk correspondence](tools/mmtrain/STAR_CHORD_RESULT_20261220.md)
passes the local eligibility increment for chord roots but fails the
increment over endpoint fans, the 5% GPU gate and the 97859 ManyMesh
PSNR margin. No observed packing failure arose from an intersection.
More expensive collision handling alone cannot recover the excluded
stars. A new experiment needs a material change to feasible edits or
rendered work with a separate source-relative quality check.

**Recovered pair gate (2026-12-20).** Close the tested fixed cuts for
draw savings. The [three new comparisons](tools/mmtrain/EMBEDDED_FLIP_RESULT_20261220.md)
miss the 5% mean reduction after intersection repair. Even unrestricted
patch dots cannot recover 84757 ManyMesh or the six rounded stress
outputs in one face-disjoint round. [Conditional motion bounds](tools/mmtrain/PAIR_CHOICE_CLOSURE_20261220.md)
can screen choices. Further work needs a change to the cost of the
rendered geometry and the same strict validation before scoring.

**Embedding gate (2026-12-19).** Close simultaneous displacement alone
for the three fixed exchange pools at the frozen 0.001 radius and
positive projected-area margins. See the [crossing and area certificates](tools/mmtrain/SWAP_EMBEDDING_BOUND_20261219.md).
On 104559 and 84757 a same-radius alternative must touch at least four
additional fixed faces each. The earlier five stock and two repaired
captures retain their original measurement scope. Only three stock and
one repaired pair survive a post-hoc no-intersection requirement.

**Four-incidence exchange test (2026-12-19).** The [shared-vertex
pairing test](tools/mmtrain/SHARED_VERTEX_PAIRING_20261219.md) finds a
consistent combinatorial choice on each of three stress outputs. Reject
the fixed-position one-exchange family there under the local geometric
constraint. Parity alone is insufficient. The [two eligible repaired
comparisons](tools/mmtrain/SOURCE_FLOOR_SWAP_CONTROL_20261219.md) on
different inputs do not pass the simultaneous quality and cost gate.
Leave stock controls, repaired controls and topology-only tests separate.

**CWF fixed-site deletion gate (2026-12-19).** Close deletion-only repair
on the archived 741525 and 383021 exports at their exact face targets.
The [link certificates](tools/mmtrain/CWF_DEFICIT_FOLLOWUP_20261219.md)
require at least 7 and 58 new faces respectively. On 741525 neither
shared-junction filtering nor splitting disconnected cells qualifies.
No CWF image or timing comparison follows from these exclusions. A change
in connectivity outside the pool requires a fresh budget, vertex-link,
orientation, component, boundary and geometry check before scoring.

**Current-source six-model chain screen failed (2026-12-19):** the uniform
chain at `--ratio 0.11182` averaged -3.21 dB PSNR against same-face-count
meshoptimizer on six topology-eligible Thingi10K development assets (paired
asset-bootstrap 95% CI [-8.55, -0.02] dB). ManyMesh was 2.53% faster in a
narrow Iris Xe draw pass, but its interval crossed zero; SSIM, LDR-FLIP, and
silhouette XOR did not give a stable alternate win. Close this chain setting
as a general quality-cost claim. This does not test or close a distinct new
algorithm. Two topology-ineligible controls remain visible in the receipt.
See the [six-model protocol and raw data](tools/mmtrain/THINGI10K_8_MODEL_MATCHED_BUDGET_RESULT_20261219.md).

**84736 lower-face equal-quality screen failed (2026-12-19):** the current
726-face ManyMesh chain used 29.1% fewer faces than the 1,024-face
meshoptimizer control and passed topology/boundary checks, but failed the
PSNR (-0.412 dB), SSIM (-0.00473), and LDR-FLIP (+0.00100) margins across 24
fixed views. Its narrow Iris Xe draw pass was only 2.07% faster, below the
predeclared 5% practical threshold. Close the 0.08 ratio configuration; do not
tune this asset/view set. See the [result and limits](tools/mmtrain/MMGEO_84736_EQUAL_QUALITY_FACE_BUDGET_RESULT_20261219.md).

Updated 2026-12-17. **No method has cleared its gate.** The proposed
node-specific free-placement operation is already supported by `GeneratedVertex`
and the shared graph vertex buffer; it is closed as a new mechanism. See the
[source precheck](tools/mmtrain/NODE_SPECIFIC_FREE_PLACEMENT_PRECHECK_20261216.md).

**Meshlet codec partition search closed (2026-12-17):** a best-of-128
triangle-order/cone sweep found 0.9–8.2% reductions in a partial
position-and-topology payload on four reused CC0 models. A deterministic
one-triangle exact-reencode transfer search then saved 0.48–1.12%, passing its
1% threshold on only 1/4 models; it also exceeded the randomized search time
on 3/4 models. Both use incomplete payload accounting and neither is a new
solver. A deterministic exact-rate agglomerative construction then increased
the partial payload by 1.42% on average, improving only 1/4 assets, and took
66–116× the stock build time. Close this formulation; do not tune these
controls. See the
[screen and raw-result paths](tools/mmgeo/MESHLET_CODEC_PARTITION_SCREEN_20261217.md).

**Meshlet compression novelty boundary tightened (2026-12-17):** the public
STRIDE/MeshPress repository documents a joint-learned meshlet partitioner and
an encoder portfolio that chooses the smallest partition bitstream. Do not
reopen a generic learned partitioner or best-of-encoders search as a new
ManyMesh method. The associated paper is marked under review; its full text was
not audited here. See the [bounded prior-art delta](docs/manymesh/stride-meshpress-prior-art-delta-20261217.md).

**Visible cut-interface error screen (2026-12-17):** across the corrected
build's seven exact-face assets, source-only coverage had 1.54 mean
area-normalized enrichment within two pixels of visible internal interfaces,
but the asset-bootstrap 95% interval `[0.89, 2.31]` includes 1. The band
contained only 3.35% of source-only RGB SSE on average. This does not support
an interface-specific solver operation; do not advance it without a different
mechanism and new evidence. See the [measurement protocol and raw receipt](tools/mmtrain/CURRENT_SOURCE_DAG_INTERFACE_ERROR_RESULT_20261217.md).

**Source-only contour localization (2026-12-17):** in the same seven
exact-face assets, the equal-asset mean share of source-only SSE within two
pixels of the outer silhouette was 99.56%, with 95% asset-bootstrap interval
`[99.15%, 99.90%]`; the deep-interior share was zero. This supports the outer
silhouette as the location of missing-coverage error, not a new solver. The
existing view-sampled contour-weighting control is closed against meshoptimizer
on quality/cost, and persistent/view-dependent silhouette constraints have
direct prior art. Do not retune those controls. See the [localization report](tools/mmtrain/CURRENT_SOURCE_ONLY_CONTOUR_ATTRIBUTION_20261217.md)
and [contour screen](tools/mmgeo/CONTOUR_AWARE_SIMPLIFICATION_SCREEN_20261205.md).

**Wild Mesh virtual-edge baseline gate failed (2026-12-17):** three of twelve
licensed Thingi10K selections were eligible after requiring a generated
virtual edge, exact face budget, manifold/oriented output, and exact source
boundary. The three-asset Iris Xe/D3D12 image screen breached its frozen
regression margin on one asset; no performance advantage appeared. Do not
expand this community-port comparison on the current evidence. See the
[protocol and audited result](tools/mmtrain/THINGI10K_VIRTUAL_EDGE_QUALITY_RESULT_20261217.md).

**Multi-view AA-coupled batch scoring closed (2026-12-17):** pairwise
coupling did not alter the best legal batch over 16,076 Monkey edit triples,
and exact image loss tied sequential greedy. Do not retune this candidate pool.
See the [result and raw receipt](tools/mmtrain/VFJCS_MULTIVIEW_SHADED_BATCH_RESULT_20261217.md).

**Joint coverage reachability is not an open candidate (rechecked 2026-12-17):**
the proposed source-coverage certificate duplicates DVSS's reachable joint
MSAA states and CVR-DP's legal-cut propagation. CVR-DP's tile-coupling oracle
already enumerated the full tested cut set without reducing search work. Do not
relabel this as hard silhouette preservation or a coverage-constrained collapse
queue. See the [closed JCSS record](tools/mmtrain/JOINT_COVERAGE_STATE_SEARCH_HYPOTHESIS_20261214.md)
and [CVR-DP result](tools/mmtrain/CUTWISE_TILE_COUPLING_ORACLE_SCREEN_20261214.md).

**Image-recovery architecture update (2026-12-17).** T2-Splat (NeurIPS 2026)
already combines image-gradient-ranked QEM collapses and vertex splits with
per-face mipmapped residual textures, then reports PSNR, SSIM, LPIPS and
standard-graphics export performance. This closes architecture-only claims
for "simplify topology, then recover appearance". Its task is posed-image mesh
splatting and scene reconstruction, not source-preserving authored-mesh LOD
with legal cluster-DAG cuts; that difference does not establish novelty. Any
future candidate must name a different solver operation or guarantee and must
compare against T2-Splat where the input and render contract permit. See the
[full-text prior-art delta](docs/manymesh/recent-mesh-rendering-prior-art-20261217.md#t2-splat-topology-adaptation-plus-appearance-residuals).

**Differentiable simplification prior-art update (2026-12-17):** SimpliGuard
(ACM Multimedia 2024) already combines manifold surface reconstruction, QEM,
texture initialization, and differentiable geometry/texture fitting with
image-gradient and mesh-structure losses. The generic “simplify, then optimize
rendered appearance” architecture is occupied. DiffSimp separately closes
gradient propagation through a fixed QEM collapse history to optimize the
deployed simplified mesh; see the [full-text audit](docs/manymesh/siggraph-prior-art-screen-20261123.md#differentiable-simplification-and-deployed-mesh-objectives).
SimpliGuard does not preserve the input surface or build ManyMesh's legal
shared-boundary cluster-DAG cuts; those constraints alone still do not establish
novelty. Its reported 77.99-second differentiable stage is offline fitting cost,
not mobile runtime. See the [source-level delta and limits](docs/manymesh/recent-mesh-rendering-prior-art-20261217.md#simpliguard-reconstruction-simplification-and-differentiable-appearance-fitting).

**Strong-baseline update (2026-12-17).** The current 14-asset image-quality
screen only compares against preserve-border QEM and meshoptimizer; it is not
a state-of-the-art comparison. Liu, Zhang, and Yuksel's SIGGRAPH Asia 2025
method simplifies triangle soups and non-manifold, multi-component meshes as
simplicial 2-complexes, with a modified quadric and successive source-surface
correspondence for texture transfer. Their evaluation includes 10,000 Thingi10K
meshes and user studies ([paper](https://www.dgp.toronto.edu/~hsuehtil/pdf/wild_mesh_paper_compressed.pdf),
[ACM record](https://doi.org/10.1145/3763277)). This closes generic novelty
claims based on handling "wild" assets, disconnected components, or UV seams.
The paper does not establish the shared cluster-DAG, locked-boundary, and
multi-cut constraints as solved, but that difference alone is not a novelty
claim. A third-party TypeScript implementation was located; its repository
identifies it as agent-engineered, not as the authors' reference implementation
([repository](https://github.com/illusioneering/textured-mesh-simplification)).
Before any new method claim, audit that implementation or reproduce the paper's
method, then include it as a geometry/appearance baseline where its inputs and
outputs can be compared fairly. Until then, the current ManyMesh-vs-QEM/meshopt
result is a development deficit diagnosis, not evidence of beating the field.

Image-Optimal Critical-Pair Completion (ICPC) was tested on two synthetic closed meshes and
closed before image evaluation: every non-commuting pair changed its surviving
vertex set, making a split/collapse repair equivalent to the established
vertex-teleport operation. See the [result]
(tools/mmtrain/ICPC_CRITICAL_PAIR_PREFLIGHT_20261215.md). The fixed-hierarchy selector,
two-depth policy, whole-mesh chain, and every screened mechanism failed their
gates; the earlier base-cut, placement, boundary, and representation controls
are historical evidence and remain closed unless a new mechanism is predeclared
and distinguished from prior art. B5 remains an exploratory evaluation pilot, not an open
method line; its original 3/4 ranking-disagreement count was corrected to 2/3
on the three strictly eligible assets (see the audit below). On 2026-12-09 the held-out benchmark's shading model
was found to be confounded and the whole set was re-scored under one uniform
operator; the correction makes the chain a non-significant positive but still
fails the no-regression half of the gate, so the closure stands for a different
reason. See **Auto-smooth fair-normal re-score** below.

**Current-source actual-face quality correction (2026-12-16):** the current
dirty-source `mmgeo` cuts were rescored on all 14 frozen assets after generating
QEM and meshoptimizer controls at each cut's realized face count. All 14 passed
exact-budget, topology, and source-boundary gates. Current ManyMesh remained
worse than meshoptimizer on PSNR (-7.020 dB), SSIM (-0.01327), LDR-FLIP
(+0.005598), and silhouette XOR (+0.001037), with all four paired asset
bootstrap intervals excluding zero. Against QEM, PSNR and silhouette XOR were
also worse with intervals excluding zero; SSIM and FLIP remain uncertain. This
is development evidence on exposed assets, not a new method or confirmation
result. See the [result and independent audit]
(tools/mmtrain/CURRENT_SOURCE_ACTUAL_FACE_QUALITY_SCREEN_20261216.md).

**Legal-cut Shapley credit is not cleared (2026-12-15).** It adds no distinct
mesh transition beyond the repository's tested marginal collapse scores and
cumulative rendered-delta selection. Do not implement it as a new algorithm
under the current formulation. Reopen only with a distinct search operation,
not a new aggregation rule over existing image deltas. See the [status note]
(MANYMESH.md#open-design-question-what-should-the-new-algorithm-change).

**Learned sequential mesh-edit policy closed at prior-art screen (2026-12-15).**
Prior work already learns sequences of mesh flip/split/collapse operations,
edge-collapse pooling, and vertex-removal actions. Using rendered-image loss
as the reward is not a distinct architecture by itself; any future learned
solver needs a new state/action mechanism or mesh-specific guarantee, plus
asset-held-out evidence. See the [prior-art screen](tools/mmtrain/LEARNED_SEQUENTIAL_MESH_EDIT_PRIOR_ART_SCREEN_20261215.md).

**Surface residual pullback closed before implementation (2026-12-15).**
Mapping rendered residuals through visibility and barycentric coordinates to a
cross-view surface field is an error-attribution form of the renderer gradient;
image-driven simplification and multiview photometric mesh refinement already
cover the core mechanism. Storing that field in source-surface coordinates does
not yet change the edit search or provide a new guarantee. See the [prior-art
screen](tools/mmtrain/SURFACE_RESIDUAL_PULLBACK_PRIOR_ART_SCREEN_20261215.md).

**Topology-operation prior-art screen (2026-12-15).** Image-driven mesh
optimization already covers edge swaps and vertex teleports, while image-driven
simplification covers edge collapse; classic surveys document vertex removal,
hole retriangulation, and face collapse. A new loss on a familiar local edit is
not a new method. The [operation-level source screen](tools/mmtrain/TOPOLOGY_OPERATION_PRIOR_ART_SCREEN_20261215.md)
records the bounded check and the remaining novelty bar: a distinct
representation, solver operation, or mesh-specific guarantee.

**Boundary-Port Render-Rate Decoder (BPRD) closed at mechanism/prior-art
screen (2026-12-15).** The proposed quotient-port latent factorization reduces
to standard parameter tying across shared boundary variables. Ladeuil et al.'s
2026 clustered HLOD already represents each node with progressive interiors
and progressive boundary portions paired with neighbors; Neural Progressive
Meshes already supply learned subdivision decoding and progressive residual
features. Adding render loss and latent codes to that combination is not a
distinct algorithm. No implementation or quality run is authorized by this
candidate. See the [screen and rejection](tools/mmtrain/BOUNDARY_PORT_RENDER_RATE_DECODER_HYPOTHESIS_20261215.md).

**MODL and current feature-aware QEM checked (2026-12-15).** Full MODL text
confirms that image-loss mesh fitting with curvature-adaptive split/collapse
remeshing is already used for reconstruction; a separate 2026 textured-mesh
paper adds seam-angle, sharpness and texture-complexity terms to QEM. Neither
solves ManyMesh's authored-mesh DAG task, but these close generic remeshing,
feature-weighted ranking, and architecture-only novelty claims. No new
candidate passed the novelty or quality gate. See the [prior-art recheck](docs/manymesh/differentiable-mesh-prior-art-recheck-20261214.md#full-text-follow-up-modl-and-recent-textured-mesh-simplification-2026-12-15).

**GTR-Mesh full text and supplement checked (2026-12-15).** GTR-Mesh already
combines analytic antialiasing gradients, image-driven topology-adaptive SDF
shells, densification/pruning, and textured-mesh export for reconstruction.
The paper does not optimize a source mesh's simplification or shared LOD DAG;
that difference alone is not a novelty claim. Its RTX 5090/CUDA implementation
trains at about 53 minutes per scene and is not directly runnable on this
workstation. Exported meshes render at 201 FPS on a MacBook Air M3 with Metal
and 4x MSAA; this is laptop evidence, not a phone result. Multiresolution
isosurface methods already cover LOD extraction and topology control, so
retaining GTR's intermediate shells as LODs is not a novelty claim either. See
the [GTR-Mesh prior-art
recheck](docs/manymesh/differentiable-mesh-prior-art-recheck-20261214.md#full-text-follow-up-gtr-mesh-and-its-relation-to-simplification-2026-12-15).

**Render-Conditioned Topology-Field Flow (RCTF) closed at prior-art review
(2026-12-15).** SoftMesh and DMesh already optimize mesh connectivity under
image supervision; Differentiable Stereopsis also changes topology during
multiview rendering optimization. Applying those objectives to TriFlow's
nearest-vertex topology field does not currently establish a new solver
operation or guarantee. Do not implement or claim this composition as novel.
See the [prior-art decision](tools/mmtrain/RENDER_CONDITIONED_TOPOLOGY_FIELD_FLOW_HYPOTHESIS_20261215.md#prior-art-decision).

**Render-Constrained Safe Edit closed at prior-art review (2026-12-15).**
DMesh++ already combines image-supervised topology changes with
self-intersection-free mesh construction; ExMesh combines image losses and
split/merge topology updates; Palfinger performs adaptive remeshing inside each
inverse-rendering optimization iteration; PaMO combines simplification with
safe projection and explicitly names their integration as future work.
Applying this composite to fixed-budget source-mesh simplification or ManyMesh
cuts is not a defensible new architecture without a new solver operation or
guarantee. Do not implement or run its quality experiment. See the
[prior-art decision](tools/mmtrain/RENDER_CONSTRAINED_SAFE_EDIT_HYPOTHESIS_20261215.md#prior-art-decision).

**Counterfactual Render-Response Edge Network closed before implementation
(2026-12-15).** The proposed network would approximate a per-collapse image
delta already computed by image-driven simplification and the repository's
exact depth-aware local evaluator. The available local-evaluation benchmark
does not show a scale regime where this predictor could repay its feature,
training, and inference costs. Do not train or evaluate CRREN as a method
candidate. See its [prior-art and feasibility decision](tools/mmtrain/COUNTERFACTUAL_RENDER_RESPONSE_EDGE_NETWORK_HYPOTHESIS_20261215.md#follow-up-prior-art-and-feasibility-decision).

**Visibility-Deficit Budget Exchange (VDBE) closed at prior-art screen
(2026-12-15).** Lindstrom and Turk's *Image-Driven Mesh Optimization* already
pair edge collapse and edge split as a fixed-complexity "vertex teleport" that
transfers vertices between regions under rendered-image guidance. The proposed
source witnesses and DAG legality are not yet a distinct solver operation or
guarantee. Do not implement or reopen by renaming that operation. See the
[full-text decision](tools/mmtrain/VISIBILITY_DEFICIT_BUDGET_EXCHANGE_HYPOTHESIS_20261215.md#prior-art-decision-closed).

**TRCO closed before implementation (2026-12-14).** Temporal multiplexing of
LOD geometry, temporal visibility modeling for LOD changes, and image-driven
mesh/LOD fitting are established. The proposed cross-member edits add a search
arrangement and temporal loss, but no distinct solver or representation
mechanism survived the novelty screen. Do not present TRCO as a new algorithm.
Its closure record is in
[`TEMPORAL_RESIDUAL_CODEBOOK_HYPOTHESIS_20261214.md`](tools/mmtrain/TEMPORAL_RESIDUAL_CODEBOOK_HYPOTHESIS_20261214.md).
No candidate is currently cleared for implementation. Continue literature-led
candidate discovery; any new proposal must state its mechanism and closest
prior art before an experiment is scheduled.

**Calibrated Collapse Adjoint closed before implementation (2026-12-15).**
Online calibration of soft-render predictions for discrete collapse choices
does not presently establish a mesh-specific solver operation or guarantee
beyond image-driven collapse search, differentiable fixed-history fitting, and
generic surrogate query allocation. See the
[prior-art screen and archived rejection experiment](tools/mmtrain/CALIBRATED_COLLAPSE_ADJOINT_HYPOTHESIS_20261215.md).

**View-conditioned image fitting is not a new architecture.** Rademacher's
SIGGRAPH 1999 method already interpolates same-connectivity key deformations
by view direction. Thus fitting a coarse mesh to multiple rendered views and
using camera-conditioned vertex corrections is not a novelty claim by itself.
A solver specific to legal ManyMesh DAG cuts would still need a distinct,
source-checked mechanism and a quality result. See the [prior-art recheck](docs/manymesh/differentiable-mesh-prior-art-recheck-20261214.md#nearby-methods).

**ACUES closed before implementation (2026-12-14).** Its remaining delta—a
sound ReLU activation-region certificate for candidate mesh edits—composes
standard neural-network verification with established incremental inference
and image-driven simplification. IVAN (PLDI 2023) and learned-conflict
incremental verification (2026) further show that sound state reuse across
related queries is an established research direction. No mesh-specific
certificate, solver guarantee, measured advantage, or distinct architecture
was established. This bounded search does not prove that no related work
exists. Reopen only with a concrete mesh-specific theorem or search operation;
do not implement the current formulation. See the
[`ACUES closure record`](tools/mmtrain/ACTIVATION_CERTIFIED_UPSCALER_EDIT_SEARCH_HYPOTHESIS_20261214.md).

**VISF closed as a direct solver-architecture composition (2026-12-14).**
Visibility-graph clustering and Schur decomposition are already used in
bundle adjustment; Schwarz--Schur and block-render optimization cover the
other proposed ingredients. No mesh-specific operation survived. See the
[`VISF closure record`](tools/mmtrain/VISIBILITY_INTERFACE_SCHUR_FIT_HYPOTHESIS_20261214.md).

**GCIC shared-tangent formulation closed at the synthetic CPU mechanism gate.**
On four legal edges, the shared-tangent rank tied raw rendered image-delta
ranking against a candidate-specific linearized oracle (Spearman 0.80,
Kendall 0.67); the two-edge microcase ranked worse. The larger run stopped
before producing results. This is not an asset-quality result, but it fails the
predeclared requirement to improve candidate prediction over the simpler image
delta. Do not tune this version on the same pool or advance it to full assets.
The research objective remains open; continue source-led discovery outside
this closed configuration. See the [probe decision](tools/mmtrain/GCIC_SHARED_TANGENT_PROBE_20261214.md)
and [hypothesis record](tools/mmtrain/GLOBAL_COMPENSATION_IMAGE_COLLAPSE_HYPOTHESIS_20261214.md).

**AA-Persistent Contour Witness Simplification closed before implementation
(2026-12-14).** Function-space persistence simplification already uses the same
stability margin to protect persistent features under bounded perturbations;
Topology-GS applies persistent homology losses to rendered images, and
image-driven collapse is established. The projection-to-collapse formulation
does not yet add a distinct solver mechanism. Its equal-error toy diagnostic
does not establish mesh quality or algorithmic novelty. See the
[closure record](tools/mmtrain/AA_PERSISTENT_CONTOUR_WITNESS_HYPOTHESIS_20261214.md),
which now records the SIGGRAPH 2026 cut/fill conflict-graph min-cut solver and
its filtration invariant as a more precise prior-art boundary.

**CVR-DP closed after tile-coupling oracle screen (2026-12-14).** Larger
16x16 tile signatures made the lower bound exact on all 37 nonzero-error
budgets of the 73-cut Monkey subtree, but the diagnostic enumerates the entire
cut list first and shows no search advantage. It is not a scalable algorithm,
quality improvement, or novelty result. See the
[tile-coupling receipt](tools/mmtrain/CUTWISE_TILE_COUPLING_ORACLE_SCREEN_20261214.md)
and [CVR-DP decision](tools/mmtrain/CUTWISE_VISIBILITY_REACHABILITY_DP_HYPOTHESIS_20261214.md).

**Tile-Reference-Constrained Simplification closed (2026-12-14).** Its current
solver is only a changed cost objective over established image-driven mesh
edits, not a distinct algorithm architecture. A new per-tile tail diagnostic
also failed its predeclared threshold: p99 reduction reached 5% on 7/14 assets
at 16 px and 3/14 at 32 px; maximum occupancy failed as well. See the
[protocol](tools/mmgeo/PROJECTED_TILE_TAIL_PRESSURE_PRESCREEN_PROTOCOL_20261214.md),
[result](tools/mmgeo/PROJECTED_TILE_TAIL_PRESSURE_PRESCREEN_RESULT_20261214.md),
and [method decision](tools/mmtrain/TILE_REFERENCE_CONSTRAINED_SIMPLIFICATION_HYPOTHESIS_20261214.md).
No method line is open. Continue literature-led candidate discovery; do not
repackage a new loss term, hardware proxy, or standard optimizer as novelty.

**VFJCS closed at first real-mesh gate (2026-12-14).** The frozen Monkey
frame-0 screen examined all 16,076 one-ring-disjoint triples in the 48-action
pool. Six triples passed conservative projected-support bounds; all eight
assignments for each preserved the source's topology summary, but the third-
order image and squared-loss terms were at floating-point zero. This provides
no reason to implement the higher-order factor solver. The result is restricted
to one 64x64 coverage/depth view and does not rule out all possible cases. See
the [receipt](tools/mmtrain/VFJCS_THIRD_ORDER_REAL_MESH_SCREEN_20261214.md) and
[raw JSON](tools/mmtrain/VFJCS_THIRD_ORDER_REAL_MESH_SCREEN_20261214.json).

**CCRFES closed as a duplicate extension of VFJCS (2026-12-14).** Its patch
alternative library and added DAG constraints retain the same exact raster-
factor joint-edit mechanism. Neither a toy factorizer nor a quality experiment
is active; a new branch requires a different solver operation or guarantee.
See the [closure audit](tools/mmtrain/CUT_COUPLED_RASTER_FACTOR_EDIT_SOLVER_HYPOTHESIS_20261214.md).

**Current WSL CPU verification (2026-12-14).** The current source copies matched
the WSL build tree; `test_manymesh` reports 116 passed, 1 optional HTTP test
skipped, and 0 failed. The `mmgeo` target build reports no rebuild needed. This
is functionality/build evidence, not a geometry quality or hardware performance
result. See the [receipt](tools/mmtrain/LOCAL_WORKSTATION_VERIFICATION_20261214.md).

**Fresh asset-source preflight (2026-12-13): five geometry candidates.** Twelve
additional Smithsonian CC0 records were checked against their official API
manifests and per-item media-rights pages. Five decoded GLBs pass face-count
and strict topology checks; three contain topology defects, three have Draco
accessor/decode count mismatches, and one differs from its API byte-size claim.
The five clean models are not yet a balanced or independent confirmation pool
and have not been rendered. Source hashes, exclusion evidence, and reproduction
tools are in the [asset audit](tools/mmgeo/SMITHSONIAN_CC0_ASSET_SOURCE_AUDIT_20261213.md).

**Projected triangle-tile touch prescreen (2026-12-13): no signal to advance.**
On the same 14 exposed development assets, the existing same-face ManyMesh
cuts averaged 0.58% more 16 px tile touches and 0.09% more 32 px touches than
meshoptimizer. No asset reached the 5% proxy reduction, and none passed both
the proxy and the image floor. Do not add a tile-footprint term to C++ based on
this prescreen. A new construction would need to demonstrate the quality/cost
frontier on real hardware first. [Protocol and result](tools/mmgeo/PROJECTED_TILE_TOUCH_PRESCREEN_RESULT_20261213.md).

**Confirmation-pool correction (2026-12-13):** a raw-receipt audit found that
the 14-asset matched-cut and 16-asset global-root quality reports together
cover every asset in the formerly reserved 30-model Poly Haven pool. It is no
longer untouched confirmation data; a fresh licensed cohort is required for a
new method. See the [audit and reproduction script](tools/mmtrain/POLYHAVEN_CONFIRMATION_POOL_EXPOSURE_AUDIT_20261213.md).

**Topology-aware QEM head-to-head (2026-12-13): fixed two-depth policy closed
at the GPU-cost gate.** Four nested CPU-QEM controls hit the exact mmgeo face
budgets and passed strict topology/boundary audits. The two-depth mmgeo cut
passed the source image floor and pairwise margins on both reused assets, but
was 3.65% and 8.14% slower than QEM in forward/reverse Iris Xe runs, missing
the required 5% saving both times. QEM itself missed the source FLIP floor on
FlightHelmet, so this is not a quality-matched win for either arm. Do not tune
the `0.48/0.60` policy; no method line is opened. See the [protocol and
result](tools/mmgeo/QEM_SCALE_POLICY_HEAD_TO_HEAD_RESULT_20261213.md).

**Fourteen-asset image-quality prescreen (2026-12-13): current 50% cut rejected.**
With exact face counts and all three arms passing the recorded topology and
boundary checks, the frozen ManyMesh cut trailed QEM by 3.97 dB mean PSNR and
meshoptimizer by 7.15 dB. After adding official LDR-FLIP, it passed all
per-view PSNR/SSIM/FLIP/silhouette margins on 1/14 and 0/14 assets,
respectively. This remains a software-rasterized geometry diagnostic; no
hardware cost was measured. Do not tune this cut or spend the reserved
confirmation pool on it. A distinct construction must first clear the
complete desktop quality gate. See the [FLIP-complete result](tools/mmtrain/POLYHAVEN_14_ASSET_QUALITY_PRESCREEN_20261213_FLIP_RESULT.md)
and [original result](tools/mmtrain/POLYHAVEN_14_ASSET_QUALITY_PRESCREEN_20261213_RESULT.md).

**Silhouette-error decomposition (2026-12-14): not a majority term on the 14
asset pool.** Silhouette-XOR pixels contain 45.35% of ManyMesh's image SSE
(asset-bootstrap 95% CI 41.45%--49.10%) while occupying 0.168% of pixels. This
post-hoc grayscale diagnostic weakens a silhouette-only direction; any future
loss should preserve a full-image/surface term as well. See the [protocol and
result](tools/mmtrain/POLYHAVEN_14_SILHOUETTE_ERROR_SHARE_RESULT_20261214.md).

**Matched legal-cut control preflight (2026-12-14): still ineligible.** Exact
face-count meshoptimizer 0.18.1 controls preserved source boundary edges, but
strict topology checks found two zero-area FlightHelmet faces at both depths.
The predeclared v1.3 attribute-aware replacement passed three of four asset
depth cells and failed FlightHelmet's 0.48 cell with a duplicate face and 20
nonmanifold edges; a position-only v1.3 control also failed both FlightHelmet
levels, so that two-asset screen is closed without scoring those controls. Two
earlier exploratory captures showed mmgeo 3.4--4.5% slower than the 0.18.1
controls, but those measurements are not qualified results. A compatible local
metric overlay now passes a metric smoke. That report proposed a larger licensed
pool with uniform topology eligibility across ManyMesh, meshoptimizer and
topology-aware QEM, plus shader manifests captured before scoring. Later gates
closed the tested methods; no method line is currently open. See the
[preflight report](tools/mmgeo/SCALE_DEPTH_MMGEO_MESHOPT_MATCHED_CUT_RESULT_20261214.md).

**Wide-angle sampled visibility reuse (2026-12-13): closed.** On the first
frozen cell, Bronze at -15°, the ±18.5° list omitted path-visible triangles and
changed 63/64 full-frame hashes. Crop metrics were strong on average but had
sparse per-frame errors; after charging list build, one 8-use order missed the
5% wall-time gate. The pre-registered stop rule ended the screen before the
other asset/offset cells. This does not open a method branch. See the
[protocol and result](tools/mmgeo/WIDE_ANGULAR_VISIBILITY_SCREEN_20261213_RESULT.md).

**Manual corner-attribute pulling (2026-12-13): closed as a desktop cost path.**
The two-asset same-geometry pilot did not reach the repeatable 5% GPU-pass gate
on either model; per-corner data increased payload to 2.28--2.31x the baseline.
The numeric image-similarity results are descriptive because the fallback
quality rule did not define a valid delta for this same-geometry control. See
the [protocol and result](tools/mmgeo/CORNER_ATTRIBUTE_PULLING_MANUAL_PILOT_RESULT_20261213.md)
and [API preflight](tools/mmgeo/CORNER_ATTRIBUTE_PULLING_API_PREFLIGHT_20261213.md).

**Upscaler budget screen (2026-12-13): corrected and closed for these settings.**
The first comparison used different tone-mapping paths and is invalid. In the
common-color rerun, 0.75-scale FSR1/SGSR1 failed the Bronze quality floor; on
720p Monkey, FSR1 worsened every image metric and was 6.0% slower than native
meshoptimizer at the same 8,660 faces. Do not treat an upscaler as a separate
recovery branch: it is part of the final reconstruction operator and must pass
the same quality-floor, full-cost comparison. See the [corrected report and
receipts](tools/mmtrain/UPSCALE_COMMON_COLOR_RECHECK_20261213.md).

**Weld ablation (2026-12-09).** Pre-registered in
[`WELD_ABLATION_PROTOCOL_20261209.md`](tools/mmgeo/WELD_ABLATION_PROTOCOL_20261209.md)
before the first cell: run **unmodified** meshoptimizer 0.18 and v1.3 on a
position-welded copy of each source at the chain's exact realized face count, all
arms under the same auto-smooth operator. Result: H1 (welding) supported, 9 of 10
assets sign-agree with `ch − mo`. Welding is worth **+0.975 dB mean** to stock
meshoptimizer, 12/20 cells, r = +0.672 against source seam ratio. With welding
controlled, the chain's own simplifier adds +0.469 dB mean but **+0.036 dB** without
one cell and **−0.124 dB mean / −0.005 dB median** on the 14 cells where both welded
controls stay legal and that cell is removed. The one residual
(`chinese_screen_panels` 0.50) is geometric, still **+7.42 dB** under a pure faceted
operator. The harness reproduces the frozen fair benchmark bit-for-bit for the three
shared arms (+0.833 dB, 13 wins, −4.743…+11.388), so it is not a new pipeline.
Receipt: [`WELD_ABLATION_RESULT_20261209.md`](tools/mmgeo/WELD_ABLATION_RESULT_20261209.md).

**UV-weld audit (2026-12-09).** The ablation's own largest caveat was that the fair
carrier has no UV channel, so welding is free by construction. Counting on the ten
source glTFs settles it: a weld that respects `TEXCOORD_0` reclaims **exactly zero
vertices in 7 of 10 assets** (`chinese_screen_panels`, `WoodenTable_02`, `croissant`,
`sweet_potato`, `brass_vase_04`, `carved_wooden_elephant`, and
`ClassicNightstand_01` to within 0.6%), because every vertex a position weld merges
is a texture-seam vertex. The median UV discontinuity of those merges is **0.39–0.65
atlas units** — half the texture — and 90–100% of merge groups exceed 1% of the
atlas. Those 7 assets carry **59% of the total welding gain** (+5.78 of +9.75 dB
summed over the ten), and `pearson(free_share, weld_gain) = −0.021`. The one asset
whose duplication is genuinely normal-driven (`long_life_food`, 64.6% free, median UV
δ 0.00) gains **−0.24 dB**. So the +0.975 dB is the value of **discarding the UV
channel**, not of a better simplifier, and with attributes restored the frozen
negative result stands. No textured render was performed; this is a count from the
source data. Receipt:
[`UV_WELD_AUDIT_20261209.md`](tools/mmgeo/UV_WELD_AUDIT_20261209.md), data
`out/uv-weld-audit-20261209/audit.json`.

**Normal-policy sensitivity, full set (2026-12-09).** A follow-up diagnostic
rendered all three arms of all 20 cells under three normal policies from identical
geometry: `stored` (the frozen protocol's normals, which encode each arm's own
split-vertex structure), `flat` (per-face), and `as35` (uniform 35° smoothing
groups). Reshading span (max − min mean PSNR) is an arm property: **chain 4.380 dB
mean, max 21.980; 0.18 control 1.784; attribute control 2.091**. The best arm per
cell is chain **4/20** under `stored`, **13/20** under `flat`, and **13/20** under
`as35`. The two geometric policies agree with each other in **18 of 20** cells, and
`stored` is the unique outlier in **10 of 20**. So the frozen protocol's operator
was not a neutral measurement: it was correlated with the very property (vertex
split topology) that separates the arms. This is now the project's strongest
publishable measurement claim, and it is scoped to that: three arms, ten small
assets, one renderer, no UV/tangent channel. Receipt:
[`NORMAL_POLICY_SENSITIVITY_20261209.md`](tools/mmgeo/NORMAL_POLICY_SENSITIVITY_20261209.md).

**Cost-unit audit (2026-12-10).** The last untested assumption in the protocol was
that a matched face count is a matched draw cost. A single-factor probe (triangle
soup: identical triangles and identical rendered image, 2.1x referenced vertices)
shows that at the benchmark's own operating point — one object per frame at 256² —
the soup costs **+0.5%** against a 0.3% noise floor, so faces *are* cost there. The
vertex term only appears at scene scale: at 576 instances 2.1x vertices costs
**+62%** with a 0.7% noise control, and at 2,304 instances **+84%**. A least-squares
fit gives `cost = 0.179 ms + 9.69e-4·V + 7.77e-4·F`, i.e. **one triangle ≈ 0.80
vertices**. A referenced-vertex audit of the 20 cells then shows the arms are far
from matched cost at matched faces: chain `V/F` is 0.50-0.74 while the stock control
reaches 1.46, so in cost units the chain is **2-78% cheaper in 20 of 20 cells**
(median 0.79x) at whatever quality it reaches. The quality ordering itself is
invariant under the face weight (`w = 0` to `4`): 4/20 wins at every setting. This
closes the render-cost budget as an algorithmic path — the cost axis adds a second
coordinate on which the chain is already ahead, and its only lever is the
already-priced attribute-seam discard, with the one repair (vertex-cache reorder)
already shipped by the baseline and closed as unstable. Receipt:
[`COST_UNIT_AUDIT_20261210.md`](tools/mmgeo/COST_UNIT_AUDIT_20261210.md), data
`out/cost-unit-probe-20261210/`.

**Textured path preflight (2026-12-10).** Every quality number in this project is
attribute-blind: the GPU harness is a grayscale light shader with no texture
sampling and the fair PLY carrier has no UV channel, which is the root cause of all
three corrections this week. A one-script preflight now reads
`POSITION/NORMAL/TEXCOORD_0` from each source glTF, uploads a 32-byte interleaved
vertex buffer, and samples a procedural checkerboard in the fragment shader. It
passes on **10 of 10 held-out assets**: the flat arm is exactly 0.0 chroma, the
textured arm is 15.7-20.0, and the visual check on `chinese_screen_panels` shows
undistorted checker cells across all 32 panels and their folds. Still missing
before this is an instrument: the fair pipeline's framing (elongated assets cover
1-2% of pixels here), the real base-colour maps, sRGB decode, and — critically —
UV transport through simplification, since no simplifier in this repository carries
UVs. Receipt:
[`TEXTURED_PATH_SMOKE_20261210.md`](tools/mmgeo/TEXTURED_PATH_SMOKE_20261210.md),
data `out/textured-smoke-20261210/`. This is the first step of the path switch
below.

## Historical direction (2026-12-10): attribute-channel experiments

This section records the direction that was active on 2026-12-10; it is not
the current experiment gate. Subsequent screens closed the UV-welding and
attribute-packing configurations as algorithm/performance candidates. The
current state is the opening decision above: **no method line is open**. Do not
read the historical “only open axis” wording below as authorization for another
attribute or quality/cost parameter sweep. A successor must first specify a
distinct mechanism and prior-art boundary.

The LOD-mechanism line is closed: 18 constructions failed, the surviving margin
attributed to welding, the welding gain priced as an attribute discard, and the
cost axis shown to add a coordinate without changing the quality ordering. Every
measured asymmetry that remains routes through one object: **attribute seams and
what they cost**. The historical proxy estimated 2.7x-4.6x vertex work
(`V/F` 0.50 versus 1.46-2.9) and up to 0.975 dB of apparent quality. The
textured screen tests whether removing UV splits saves enough GPU time to
retain more triangles while meeting a full-UV control's quality floor.

**2026-12-12 resolution.** The [textured evaluator and paired control](tools/mmgeo/TEXTURED_PATH_SMOKE_20261210.md#results-on-actual-base-color-maps-2026-12-12)
now cover two development models. Merging UVs with equal positions and normals
failed the quality and cost test against intact UVs. Close this configuration.
Retain the full-UV cost ladder and hardware duplicate control for future tests.

**Auto-smooth fair-normal re-score (2026-12-09).** The frozen held-out benchmark
wrote every arm's normals as area-weighted averages over that arm's own
vertex-split structure. The meshoptimizer controls keep the source split-vertex
array and therefore inherit its hard edges; the chain LOD is a compacted welded
mesh, so the same pass averages across every crease. On `chinese_screen_panels`
0.50 the single 408-face chain LOD scores 29.681 dB under those normals, 50.351 dB
under per-face normals, and 51.661 dB under uniform auto-smooth, while its mean
vertex distance to the source surface is 0.055% of the bounding diagonal versus
0.025% for the attribute control. The 20.7 dB swing is a normal-representation
effect, not a geometry effect. A pre-registered re-score
([protocol](tools/mmgeo/AUTOSMOOTH_FAIR_PROTOCOL_20261209.md), frozen after that
one already-inspected cell) applied one operator to all arms: cluster a vertex's
incident faces at 35°, emit one vertex per cluster with the cluster's
area-weighted normal, re-index. Result
([receipt](tools/mmgeo/AUTOSMOOTH_FAIR_RESULT_20261209.md)): **13/20 PSNR wins,
11/20 all-metric wins, mean +0.833 dB, 9/20 sign flips**, versus 4 wins and
−3.651 dB under the frozen operator. The class split reverses (hard +1.890,
organic −0.225 dB). Operator validity: applied to the source itself it renders
bit-identical to inf / 95.292 / 66.232 dB on the three checked cells, i.e. 60+ dB
above every margin it measures. Threshold robustness: 20° and 50° leave every
checked sign unchanged. Face matching: 18/20 cells have all three arms within 10%
of the median face count; the two exclusions are budget-eligibility statements
and one of them is conservative against the chain. **Decision: the gate still
fails** — 12/18 face-matched PSNR wins with two-sided p = 0.238, and 4 of 10
assets retain a regressing cell, so the no-per-asset-regression half of the
frozen rule is violated. Do not present +0.833 dB as a method result. Two limits
block promotion: the fair PLY carrier has no UV or tangent channel, so the
chain's welding is free in this benchmark but would break texturing in a
production asset; and the loss is specifically smooth closed geometry
(`sweet_potato` −2.314, `long_life_food` −0.897, `ClassicNightstand_01` 0.25
−2.323), which is the already-closed accumulated-QEM-error diagnosis.

**Control-legality correction (2026-12-09).** The frozen runner audited the chain
for boundary/non-manifold legality but not the controls. Three of 20 cells have an
illegal control: `carved_wooden_elephant` 0.25 (0.18 control non-manifold),
`ClassicNightstand_01` 0.25 and `handsaw_wood` 0.25 (attribute control
non-manifold). Recomputing against the strongest *legal* control changes two
margins (−1.116 → −1.054 and −2.797 → −2.504 dB), giving mean −3.651 dB, 4 PSNR
wins, 1 all-metric win. The decision is unchanged. Audit:
[`CONTROL_LEGALITY_AUDIT_20261209.md`](tools/mmgeo/CONTROL_LEGALITY_AUDIT_20261209.md).

**B5 floor-crossing pilot eligibility correction (2026-12-14).** A strict
re-audit leaves 3 estimable assets and 10 shared budget cells; the rankings
disagree on 2/3, not the original unqualified 3/4. `ClassicNightstand_01` has
no fully eligible shared budget. This small pilot remains underpowered and is
not a method result; see the [eligibility audit](tools/mmgeo/B5_PILOT_ELIGIBILITY_AUDIT_20261214.md)
and the [historical result](tools/mmgeo/B5_FLOOR_CROSSING_PILOT_RESULT_20261208.md).

**B5 dense-budget correction (2026-12-13).** The 47-cell corrected shading
diagnostic disagrees on only 1/3 previously exposed assets. The initial dense
run mixed source and candidate normal operators and is excluded; the corrected
run processes both reference and candidates uniformly. This remains an
underpowered metric study, not an algorithm result. Any confirmation requires
a fresh licensed cohort and a protocol frozen before scoring. See the
[result](tools/mmgeo/B5_DENSE_PILOT_RESULT_20261213.md),
[corrected protocol](tools/mmgeo/B5_DENSE_PILOT_PROTOCOL_20261213.md), and
[topology preflight](tools/mmgeo/B5_DENSE_ELIGIBILITY_PRESCREEN_20261213.md).

**Historical B5 pilot report (2026-12-08; superseded).** The original four-asset
summary reported 3/4 ranking disagreements. The strict shared-eligibility audit
reduced the estimable set to three and the disagreement count to 2/3. The coarse
ladder and small development cohort still prevent a general conclusion. Receipt:
[`B5_FLOOR_CROSSING_PILOT_RESULT_20261208.md`](tools/mmgeo/B5_FLOOR_CROSSING_PILOT_RESULT_20261208.md).


**Prior-art gate update (2026-12-06):** Alfrink and Rossmann's 2026 *Parallel
Clustered Mesh Simplification with Quantifiable Error for Unified Mesh
Representations in Rasterization and BVH-Based Digital Twin Simulations*
already combines clustered meshes, multi-attribute simplification, per-cluster
error, and hierarchy construction balancing spatial and rasterization needs.
Only indexed metadata/abstract were accessible in this screen; the full paper
must be read before defining a distinct method or choosing the next prototype.
Generic quality-cost or cluster-construction weighting is not an admissible
novelty claim. See the [prior-art delta]
(tools/mmgeo/HLOD_ASAP_PRIOR_ART_DELTA_20261205.md#2026-12-06-prior-art-update-unified-clustered-simplification).

**Prior-art scope recheck (2026-12-08).** The ACM abstract/introduction of
Alfrink and Roßmann 2026 (DOI `10.1145/3821431`) is now readable through the
public index. It describes a single four-dimensional BVH over all detail levels
built from a cluster-based DAG LOD hierarchy, with a guaranteed bounded spatial
error `epsilon_spatial`, dual clustering (meshlet packing for rasterization, SAH
for ray tracing), and an interleaved traversal that avoids overlapping multi-LoD
representations. That directly covers "cluster DAG + per-cluster error bound +
unified rasterization/BVH" and the bounded-error hierarchy itself, so a
hierarchy-level novelty claim is not available. The full text is still not
accessible, so exact algorithmic differences cannot be checked; treat the
boundary as provisional and do not claim priority over it.

**New-formulation prior-art delta (2026-12-08).** Path (B) was to find a new
problem formulation instead of another simplification mechanism. Five
formulations were screened against prior art. Four are covered and closed:
perceptually certified minimum budget (Cheng & Boulanger, JND 2005/2006;
Luebke & Hallen 2001), rate--distortion with rate as complete frame cost
(Funkhouser & Séquin 1993; Lee, Lavoué & Dupont 2011), temporal cut jitter with
accumulation (Hoppe 1998; NVIDIA stochastic LOD; Karis 2021), and per-asset
runtime simplifier selection (engineering, no new invariant). One survives
provisionally as a *measurement* formulation: floor-relative
comparator-calibrated evaluation, which compares methods by the smallest
legal budget that meets a declared rendered-metric floor instead of by quality
at matched faces, with a matched-face comparator portfolio. Its novelty is the
conjunction of pre-registration, legality gating, a four-metric rendered floor,
and a quantified disagreement rate between the two rankings; no single screened
source does all four. This is an evaluation contribution at best, not a new
algorithm, and it has a kill criterion (if the two rankings agree in every
eligible cell, or fewer than 8 of 20 cells are legally eligible, it closes).
See the [delta](tools/mmgeo/NEW_FORMULATION_PRIOR_ART_DELTA_20261208.md).

**Held-out chain benchmark is closed and negative (2026-12-08).** The
pre-registered protocol ran to completion on 10 untouched assets × 2 budgets.
All 20 cells were legally eligible, so the exploratory pilot's single legality
failure did not replicate. Result: **1 all-metric win in 20 cells** (`croissant`
0.50, +0.742 dB), 4 PSNR wins, mean `chain − strongest control` **−3.651 dB**
after the control-legality correction, worst cell −13.130 dB
(`long_life_food` 0.50), two-sided sign test **p = 0.0118**
against the chain, and 8 of 10 assets regress. The hard/flat class is worse than
organic (−4.457 versus −2.879 dB) and has zero all-metric wins, so the
"flat surfaces favour the chain" hypothesis is refuted. The frozen decision rule
required a majority of all-metric wins with no per-asset regression; it fails on
both halves. **Close the whole-mesh chain as a general method.** Do not retune the
ratio, level count, chart flag, or asset set. Two side results are now part of
the record: the strongest control is the 0.18 position-only arm in 11 cells and
the v1.3 attribute arm in 9, with an `attr − mo` spread of −4.743 to +7.619 dB on
this set, extending the observed spread to **−4.743 to +12.349 dB over 38 matched
points**. Protocol: [`HELDOUT_CHAIN_BENCHMARK_PROTOCOL_20261208.md`]
(tools/mmgeo/HELDOUT_CHAIN_BENCHMARK_PROTOCOL_20261208.md). Result:
[`HELDOUT_CHAIN_BENCHMARK_RESULT_20261208.md`]
(tools/mmgeo/HELDOUT_CHAIN_BENCHMARK_RESULT_20261208.md).

**Chronology note:** several older report paths retain `20261214` suffixes,
although their raw measurements were generated on 2026-12-13 local time. The
suffix was retained for path compatibility and does not prove the run date.
This page and the dense B5 correction above use the observed 2026-12-13 date.

**Filter-aware collapse ranking is closed (2026-12-06):** the new default-off
term improved armchair image metrics over the default cut but regressed bronze
SSIM/FLIP/silhouette and failed the repeatable 5% cost gate (1/4 repeats). Keep
the option as research infrastructure only; do not tune its weight, sigma, pixel
scale, or views. Protocol and receipt: [pre-registration]
(tools/mmgeo/FILTER_AWARE_CLUSTER_DAG_PROTOCOL_20261206.md) and [screen]
(tools/mmgeo/FILTER_AWARE_CLUSTER_DAG_SCREEN_20261206.md).

**Source-domain image-aware parent is closed (2026-12-06):** applying the same
filtered objective to a complete source-domain parent instead of local group
parents changed legal geometry at both budgets but lost 0.453 dB and 4.583 dB
mean PSNR to matched meshoptimizer. The timing signal was not repeatable. Do not
retune this combination or use it as a novelty claim. Protocol and receipt:
[pre-registration](tools/mmgeo/DOMAIN_IMAGE_AWARE_PARENT_PROTOCOL_20261206.md)
and [screen](tools/mmgeo/DOMAIN_IMAGE_AWARE_PARENT_SCREEN_20261206.md).

**Source-surface vertex relaxation is closed (2026-12-06):** a boundary-preserving
prototype that moved cut vertices toward sampled source surface points was a
no-op on the endpoint-only source-domain parent; the aggressive variant created
degenerate triangles before any quality gain. Do not retry this as a ranking or
placement variant without a new constraint that changes endpoint-only placement.

**Shared-parent alternative cuts are closed (2026-12-06):** a legal many-parent
construction with mutually exclusive root groups was implemented and screened.
Armchair emitted the ordinary baseline cut; bronze selected the source-domain
parent but missed the image floor by 0.131 dB and had worse FLIP/silhouette, with
non-repeatable timing. The structural distinction is precise but provisional
because both nearest full texts remain access-blocked. Do not tune group ratio or
threshold. See [prior-art boundary]
(docs/manymesh/prior-art-boundary-recheck-20261206.md) and [screen]
(tools/mmgeo/SHARED_PARENT_ALTERNATIVE_CUT_SCREEN_20261206.md).

**Shared-parent error-accounting recheck (2026-12-06):** source-domain parents no
longer add child accumulated error because their `selfError` is already source-relative.
A second repair makes an oversize alternative-root cut replace its ordinary subtree
with the shared parent when that fits the budget. Armchair now emits the exact
1,337-face parent cut, but its FLIP and silhouette are worse than meshoptimizer;
bronze remains 0.131 dB below with worse FLIP/silhouette. The construction remains
closed; do not sweep thresholds or weights. See [recheck]
(tools/mmgeo/SHARED_PARENT_ERROR_ACCOUNTING_RECHECK_20261206.md).

**Comparator-version caution:** this continuation verified that the checked-in
`third_party/meshoptimizer/CMakeLists.txt` declares version 0.18, while some
research pages label a comparator “meshoptimizer v1.3.” The new same-loader
bronze report pins the bundled simplifier helper by source hash. Do not treat
older `v1.3` labels as a verified package version until their actual helper or
binary hashes are tied to a release.

**Prior-art correction:** the 2026 HLOD-ASAP paper already simplifies cluster
boundaries through coordinated internal and boundary progressive meshes. That
directly overlaps the locked-boundary bottleneck in the current hierarchy.
In addition, constrained per-object LOD allocation for image quality under a
target frame time dates to Funkhouser and Séquin (SIGGRAPH 1993); rendering-time
models separating geometry and pixel bottlenecks date at least to Wimmer and
Wonka (2003). Image-driven collapse costs date to Lindstrom and Turk (2000),
and differentiable appearance-aware simplification with MSAA-assisted
shape/appearance prefiltering is covered by Hasselgren et al. (2021). Generic
quality--cost selection, parent admission, silhouette weighting, image-space
losses, or adding MSAA to the fitting loop are therefore not novelty claims.
Before investing in a reproduction, state a concrete algorithmic difference
against these lines and read the full HLOD-ASAP paper; use it as a baseline
only if the measured failure profile justifies that comparison.
See the [prior-art delta](tools/mmgeo/HLOD_ASAP_PRIOR_ART_DELTA_20261205.md).
The [two-asset rejection profile](tools/mmgeo/QUALITY_REJECTION_CAUSE_PROFILE_SCREEN_20261206.md)
shows geometry/topology rejects outnumber locked-mask rejects in the current
development assets, so the published boundary method is not presumed to solve
the dominant failure mode.
The 2026-12-06 [parent-sharing audit]
(tools/mmgeo/HIERARCHY_PARENT_SHARING_AUDIT_20261206.md) found that the current
bronze and armchair graphs are forests with no shared child nodes. A
multi-parent DAG-specific novelty argument is therefore unsupported by these
outputs; the existing quality-constrained-parent hypothesis needs a distinct
mechanism beyond HLOD-ASAP's neighbor-indexed progressive boundaries before
more code or asset tuning is justified.
The supplemental [same-loader bronze recheck]
(tools/mmgeo/SAME_LOADER_BRONZE_QUALITY_RECHECK_20261206.md) keeps the
922-face ManyMesh cut 7.606 dB below the same-loader meshoptimizer control and
only 0.67%/1.72% faster in two Iris Xe repeats. Both cuts preserve the exact
same-loader boundary. The earlier 11.175 dB gap used a seam-expanded source
representation and must not be presented as an isolated simplifier delta.
The frozen `splitCharts=0` follow-up mapped six matched-face budgets on
armchair. Its 1,729-face point gained 2.13 dB PSNR and ran 2.8--3.0% faster,
but silhouette XOR was slightly worse and the 5% cost gate failed. The exact
65% transfer to bronze ray lost 7.96 dB and was 0.28% slower. Close this as a
transferable method; do not sweep more chart flags or ratios. See the
[quality-cost curve and transfer](tools/mmgeo/UNSPLIT_CHARTS_QUALITY_COST_TRANSFER_SCREEN_20261206.md).
An exploratory meshoptimizer point at 1,899 faces used 8.95% more triangles
than the 1,729-face unsplit cut, while losing PSNR/SSIM/FLIP but slightly
improving XOR in two views. At 1,991 faces meshoptimizer dominated all image
metrics. This does not waive the frozen per-view floor or reopen chart
crossing.
The published SIGGRAPH 2027 schedule lists the submission form for 21 January,
the paper for 28 January, and checksum upload/conflicts/review commitment for
29 January 2027, all at 22:00 UTC. Peer-reviewed papers published after 14
December generally do not trigger a missing-comparison rejection, but work
that influenced the submission must still be cited.
The review period begins 14 January; the public ManyMesh repository identifies
its owner and must not be linked in a double-blind submission. See the
[official call](https://s2027.siggraph.org/program/technical-papers/) and
[anonymity policy](https://s2027.siggraph.org/anonymity-policy/). The schedule
does not relax the evidence gate.

The lossless representation follow-up is now measured and closed. On the
pinned Iris Xe/D3D12 path, a persistent indexed-indirect stream was slower than
a direct draw by 24--172% for one to eight commands; referenced-vertex
compaction, cache/fetch reorder, and 16-bit indices did not produce a stable
complete-cost win. Keep these as negative engineering controls. There is still
only one permitted algorithmic line: a new hierarchy/cost construction with
complete CPU/upload/GPU/frame accounting and a held-out quality floor. No
second branch or mobile claim may be opened by threshold tuning.

The latest official-ClusterLOD screens now close the remaining simple spatial
repairs: disjoint parent grouping removed overlapping refinement links, and
boundary-preserve simplification removed duplicate/non-manifold mixed cuts.
The exact 1,337-face boundary-preserve candidate still lost 0.7695 dB mean
PSNR and was 8.11% slower than matched meshoptimizer on Iris Xe/D3D12. Keep
this as a negative topology-versus-quality control; do not reopen it with
another partition, boundary weight, or ratio sweep. See the [boundary-preserve
screen](tools/mmgeo/CLUSTERLOD_BOUNDARY_PRESERVE_SCREEN_20261214.md).

## Historical hierarchy/cost construction hypothesis (superseded)

The plans and forward-looking wording in this chronological section record the
state of the project when each screen was written. They are not current
authorization to run another selector, tile-cost, ratio, or hierarchy sweep.
The current status is the summary at the top of this file: **no method line is
open**. A future method attempt needs a distinct mechanism, a prior-art
boundary, and a newly frozen gate before implementation.

At the time this hypothesis was recorded, the fixed-hierarchy selector had
failed its armchair and dense holdouts. The proposed replacement was to change
the hierarchy or cost construction while keeping topology and boundaries
legal. Later screens and the current status summary supersede that proposal;
the boundary-preserving mixed frontier and its lossless representation
experiments also failed their desktop cost gates. The historical protocol
required CPU selection, upload, GPU, and complete-frame timing against stock.
The negative representation receipt is [here]
(tools/mmgeo/BOUNDARY_FRONTIER_INDIRECT_STREAM_SCREEN_20261205.md).

The frozen development hypothesis is **quality-constrained hierarchy construction**:
admit legal parents only when worst-view FLIP, silhouette, and SSIM remain
inside the declared floor while measured vertex/triangle work is Pareto
non-dominated. Runtime selection stays ordinary; this is not another
threshold or asset-identity policy. It has no established novelty distinction
yet, and its generic quality--cost and image-space components overlap prior
art. A concrete DAG-specific algorithmic constraint is required before coding
it as a paper method; it must then beat the unmodified meshoptimizer hierarchy
on untouched assets or the method line closes.
The frozen protocol is [here]
(tools/mmgeo/QUALITY_CONSTRAINED_HIERARCHY_CONSTRUCTION_PROTOCOL_20261205.md).

The first source-domain parent prototype recovered meshoptimizer-equivalent
PSNR, SSIM, LDR-FLIP, and silhouette on the two development assets at matched
faces. Its two-repeat desktop result still missed the 5% cost margin (armchair
was tied and bronze was 4.94% faster), so it is retained as a quality-parity
baseline, not admitted as a contribution. See the [screen]
(tools/mmgeo/MATERIAL_DOMAIN_PARENT_SCREEN_20261205.md).

The meshoptimizer-candidate arbitration diagnostic is also closed. It changed
the armchair cut by four faces and gained 0.1055 dB, but worsened FLIP and
silhouette; bronze lost 0.1094 dB. The canonical-position welded variant was
identical to arbitration and added no gain. Relaxing the gate reached the
budget only with an ineligible result. The exact-face follow-up then compared
1,333 versus 1,333 armchair faces: ManyMesh lost 7.3357 dB mean PSNR and also
lost SSIM, LDR-FLIP, and silhouette XOR. Two Iris Xe GPU-p50 repeats showed no
repeatable 5% cost advantage. Candidate tie-breaking is closed; this is not a
result for the separate hierarchy-construction hypothesis. See the [diagnostic
screen](tools/mmgeo/MESHOPT_CANDIDATE_ARBITRATION_SCREEN_20261205.md).

The spatial source-parent follow-up is also closed: it was a no-op on armchair
and bronze, and the only changed cabinet cut was 11.33% faster but lost
20.539 dB PSNR and added 0.050049 LDR-FLIP at equal faces. Its speed signal is
not eligible under the image floor. See the [screen]
(tools/mmgeo/SPATIAL_SOURCE_PARENT_SCREEN_20261205.md).

The boundary-locked global-parent repair is closed as well. Explicitly locking
all canonical positions on the source physical boundary admitted one legal
armchair parent with image-identical quality but a 1.91% slower Iris Xe pass;
bronze and cabinet admitted no parent under the strict topology/boundary gate.
Do not retune the mask or treat the armchair submit-time diagnostic as a GPU
win. See the [screen]
(tools/mmgeo/BOUNDARY_LOCKED_GLOBAL_PARENT_SCREEN_20261205.md).

The normal-cone coherent grouping probe is closed. Its cabinet arm was 13.51%
faster, but it lost 20.49 dB PSNR; armchair and bronze also lost 5.87/6.98 dB
and were slower. All three same-loader boundary audits passed, so this is a
quality failure rather than a legality excuse. Do not reopen it with cone
weights, envelope margins, or group-size sweeps. See the [screen]
(tools/mmgeo/NORMAL_CONE_GROUPING_SCREEN_20261205.md).

The frozen two-depth scale policy has now been rerun through legal same-loader
ManyMesh PLY cuts on four reserved holdout assets. All three eyes pass the
PSNR/SSIM/LDR-FLIP/silhouette floor in two 48-frame, five-batch repeats, but
the mean GPU-pass reduction is only 3.70%, below the pre-registered 5% cost
gate. Close this policy without threshold retuning; CPU selection, upload, and
complete-frame accounting remain future evidence, not a SIGGRAPH or mobile
claim. See the [legal holdout screen]
(tools/mmgeo/MMGEO_TWO_DEPTH_LEGAL_HOLDOUT_SCREEN_20261205.md).

The source-backed parent construction is also closed after its first frozen
armchair screen. It kept the exact welded boundary but lost 0.4254 dB PSNR at
the matched 1,337-face cut and was only 0.73% faster in the GPU pass, while
offline construction took 6.3x longer. Do not tune source-region or ratio
variants; the negative screen is
[here](tools/mmgeo/SOURCE_BACKED_PARENT_SCREEN_20261205.md).

The simplification-aware grouping probe is closed as a no-op. It invoked the
same simplifier for every adjacent grouping candidate, yet produced the same
149-node graph and matched 1,337-face metrics as child-backed grouping; its
short Iris Xe pass was 0.16% slower. Further ranking-weight or asset sweeps are
not permitted. See the [screen]
(tools/mmgeo/SIMPLIFICATION_AWARE_GROUPING_PROTOCOL_20261205.md).

The fixed contour-aware simplification control is closed. It protected vertices
whose incident normals straddled one of 64 frozen view-sphere directions. The
armchair and bronze cuts improved the weak ManyMesh control by about 0.60 dB,
but remained 3.73 dB and 6.22 dB below meshoptimizer at the nominal half-face
budgets (the emitted cuts differ by 2--4 faces). Armchair was slower by about
6.6%; bronze's roughly 3.0% speed signal was below the 5% gate and its FLIP was
worse. A lower-ratio ladder lost quality,
so no contour-weight, view, or ratio tuning is allowed. See the [screen]
(tools/mmgeo/CONTOUR_AWARE_SIMPLIFICATION_SCREEN_20261205.md).

The whole-mesh-parent screen is closed as a transferable method, although it
isolated where the coarse-budget loss lives. A global LOD chain (every level
simplified from the source, `splitCharts=0`, legal exact boundary) beat the
pinned position-only meshoptimizer 0.18 control on all four image metrics on
armchair at 619, 1,185, 1,395 and 1,641 faces (+1.03 to +2.63 dB PSNR), while
the clustered cut at 629 faces was ~4 dB worse at the same budget: the
hierarchy's internal seams, not the simplifier, own that tax. Against the
unmodified v1.3 `simplifyWithAttributes` control with vertex normals those
margins fall to +0.53--+1.10 dB and LDR-FLIP regresses at two of the four
budgets, so the screen ends mixed rather than all-metric dominant. An
attribute-aware whole-mesh root installed in the DAG reproduced the chain at 627
faces (+1.04 dB, better SSIM/FLIP/XOR, 199 boundary edges, 0 non-manifold). The
transfer failed: legal bronze levels at 962/1,132/1,332 faces lost 0.93--2.24 dB
to the 0.18 control and 0.68--1.40 dB to the attribute-aware control, and the
one better bronze point (693 faces) had 22 boundary edges and 2 non-manifold
edges and was excluded. A later descriptive extension over the whole legal
bronze curve (502, 590, 818, 962, 1,132, 1,332 faces) found no winning budget:
the chain loses to the attribute-aware control at all six points, by up to
1.97 dB, and its only apparent win against the weaker 0.18 control (502 faces,
+0.69 dB) flips to a 1.13 dB loss against the fair control. Keep
`--global-root-attribute`, `--global-root-ratio`
and `--global-root-ladder` default-off; the ladder installs only its coarsest
rung because the screen-error cut cannot rank independent rungs. The route
"remove the seam tax without whole-mesh simplification" is now closed: the
seamless chain itself loses on bronze, so seam coordination has nothing to
recover there, and the residual deficit is the simplifier's error metric on
smooth organic geometry. A successor must therefore change the per-collapse
error metric (and clear the prior art for image/attribute-driven simplification)
rather than the hierarchy, or make the simplifier dominate on both flat-hard and
smooth-organic assets without an asset-identity switch. Do not retune ratios,
chart flags, normal weights, or assets. See the [hierarchy-tax screen]
(tools/mmgeo/GLOBAL_CHAIN_HIERARCHY_TAX_SCREEN_20261207.md) and the
[control-strength screen](tools/mmgeo/ATTR_MESHOPT_CONTROL_SCREEN_20261208.md).

Endpoint-only vertex placement was screened as the last structural difference
between the attribute simplifier and the control, and closed. The attribute path
never moves a surviving vertex (`Quadric` has no minimiser, and
`evaluateCollapse` scores the `keep` endpoint), while meshoptimizer solves the
combined quadric. A fixed-topology diagnostic moved exported LOD vertices to the
source-plane quadric optimum with the source boundary fixed and flips rejected,
and the image got worse: a conservative 2-ring fit moving vertices by 0.008 of a
mean edge cost 0.42 dB at bronze 962, and an aggressive 2-edge patch cost 5.46 dB
at bronze 962, 8.69 dB at bronze 1,332 and 5.63 dB at armchair 619. This matches
the closed patch-fit result, so a surface-distance placement objective is not the
recoverable deficit and no C++ option was added. A real in-collapse placement
experiment would need new output vertices (the current `LodLevel` references only
source vertices) plus an image-aligned objective, i.e. the closed image-aware
line. See the [diagnostic]
(tools/mmgeo/PLACEMENT_HEADROOM_DIAGNOSTIC_20261208.md). Also note that the chain
screen runs with `qualityGate=0`, which leaves every candidate's attribute score
at zero, so the meshopt candidate is generated but never selected; any future
chain claim must state that the chain level is the attribute candidate, not a
selected best of several.

**Multi-asset transfer pilot (2026-12-08, exploratory).** The chain's armchair
win does not reproduce on three new development assets screened with a fixed
matched-face protocol. `brass_vase_03` (2,616 faces): chain +0.28 dB over the 0.18
control but -2.00 dB against the attribute control at 1,364 faces.
`wooden_cutting_board` (3,520 faces): -2.87/-4.05 dB at 1,836 faces and
-0.74/-3.10 dB at 692 faces. `fancy_picture_frame_01` (938 faces): no legal chain
LOD at 482 faces (14 added boundary edges, Euler 2 to -2), so it is excluded as a
legality failure. The same pilot extends the control spread to a `+12.35 dB`
extreme on the flat-panel frame (18 matched points now span -2.27 to +12.35 dB).
The pilot reuses development assets and is not pre-registered, so it closes the
"flat/hard surfaces favor the chain" story but does not authorize a claim or a
class-switching policy. Tool: `tools/mmgeo/multasset_chain_screen.py`; receipt:
`tools/mmgeo/MULTIASSET_CHAIN_TRANSFER_PILOT_20261208.md`.

The 2026-12-05 plan proposed a performance-first direction. Its candidate
would construct the hierarchy itself with a measured quality--cost objective:
every admitted
parent keeps legal boundaries and a frozen worst-view FLIP/silhouette/SSIM
margin, while its triangle/binning and unique-vertex work must remain on a
Pareto frontier. Runtime selection then uses the ordinary legal cut. Cost will
be reported separately for triangle/binning work, vertex work, bytes, CPU
construction/selection, and complete GPU frame time. A candidate that cannot
beat the unmodified meshoptimizer hierarchy on untouched assets closes the
line rather than spawning another selector variant.

The development comparator is a source-hash-pinned, unmodified meshoptimizer
cut at the same camera path and quality floor, with QEM and the current
ManyMesh cut kept as additional controls. The first screen will use the
existing eight BC-16 assets for development only, then a frozen untouched
asset set if the gate passes. The pass condition is a paired reduction in
complete GPU frame time or vertex/triangle bandwidth with non-inferior FLIP,
silhouette error, SSIM and
topology/boundary validity. Equal static faces, an offline quota replay, or a
software-renderer time result cannot pass this gate. A real hardware GPU is
required for the performance claim, and a phone is required before making a
mobile claim.

This is a hypothesis, not a SIGGRAPH contribution yet. If the controller does
not reduce measured cost at the fixed quality floor against the
source-hash-pinned comparator, the candidate closes and the project remains a
benchmark/negative-result study.

The first calibration-derived mixed-instance screen now supplies a local
development pass: an isolated LDR-FLIP sensitivity prepass set the source
retention rule, and the resulting scale-threshold policy was 5.36% and 8.18%
faster in two dense Iris Xe repeats while losing only 0.0083 dB PSNR and adding
0.000050 FLIP. This is not held-out confirmation or a complete-frame result.
The next experiment must repeat the prepass and policy on a new licensed asset
split, include CPU selection/upload/presentation cost, and compare against
QEM/meshoptimizer and the declared AA controls before this line can advance.
See the [policy screen](tools/mmgeo/SCALE_SENSITIVITY_MIX_POLICY_SCREEN_20261205.md).

The first migration check is deliberately recorded as unresolved: on the
independent `display-wall` scene, the default sensitivity rule failed the image
floor, while a declared absolute FLIP floor recovered quality but straddled the
5% cost margin in two long repeats (`-4.7552%`, `-5.4837%`). Do not promote a
threshold sweep or call this a SIGGRAPH result. The next gate is a new licensed
split with complete selection/upload/presentation cost and a predeclared floor.
See the [display-wall transfer record](tools/mmgeo/SCALE_SENSITIVITY_DISPLAY_WALL_TRANSFER_20261205.md).

A third identical long repeat measured `-4.2912%` (after `-4.7552%` and
`-5.4837%`). The image floor still passes, but the three-run mean is only
`-4.8434%`; the fixed sensitivity/absolute-FLIP policy is therefore closed at
the 5% cost gate. See the [recheck](tools/mmgeo/SCALE_SENSITIVITY_DISPLAY_WALL_RECHECK_20261205.md).

The frozen follow-up is an area-aware cap, not a threshold sweep: with
reference scale `0.48`, absolute FLIP floor `0.000100`, and exponent `2`, it
passed two display-wall development repeats but reduced to the failed default
on layered-aisles. The next gate must test this exact rule on an untouched
licensed split and include complete selection/upload/presentation cost; do not
promote the single-scene speedup. See the [area-policy record]
(tools/mmgeo/SCALE_SENSITIVITY_AREA_POLICY_SCREEN_20261205.md).

The first no-recalibration transfer is closed: mixed-scale-derived caps applied
to display-wall were 6.30% faster but failed the image floor by -0.066155 dB
PSNR and +0.00035373 FLIP. A surviving candidate must learn or measure its
quality model on calibration assets and then pass a separately licensed,
scene-held-out set without changing the rule.

Keeping every unseen asset at source protects the image floor but is not a
stable cost win; the two display-wall repeats were -7.69% and -3.21%. A small
face-count fallback was only -1.04% and worsened FLIP, closing that shortcut.

The geometry-only area-loss predictor transfers image quality to both scenes,
but not a stable GPU saving. The next candidate must add a measured cost
feature (tile fan-out, vertex work, or bytes) without losing this quality
transfer; otherwise this remains a negative quality-model result.

The isolated-cost safety control is closed: requiring positive source-to-cluster
GPU saving per eye preserved quality but still failed the layered-aisles cost
gate. The next cost feature must be scene-level (draw count, tile fan-out, or
vertex work), not another isolated asset timing rule.

Single-asset scene marginals are also closed: they are non-additive and mostly
slower because each coarse subset adds a split draw. The next implementation
must select a combined cut and measure its complete scene cost directly.

A whole-asset cluster1 control removed the split draw and produced a large
ToyCar speed signal on two development layouts (-59.45%/-61.22% and
-48.28%/-47.12%). Only mixed-scale passes both cost and per-eye quality;
layered's second eye misses FLIP by 0.000000427, and all three display-wall
eyes fail. Keep this as conditional evidence only; the next gate requires an
asset-held-out predictor and must reject these failures without post-hoc
threshold tuning. See the [whole-asset screen]
(tools/mmgeo/WHOLE_ASSET_CLUSTER1_SCREEN_20261205.md).

The two mixed-scale-safe choices (`SheenCloth` and `ToyCar`) compose without a
split draw: -52.22%/-53.15% in two long repeats and all per-eye quality gates
pass. This remains one reused asset/layout pool, so it is a development pass,
not transfer evidence. The next gate must freeze an asset-held-out/layout-held-
out rule before any method claim. See the [composition screen]
(tools/mmgeo/WHOLE_ASSET_COMPOSITION_SCREEN_20261205.md).

The same frozen composition passed a separately defined alternate mixed-scale
layout at -54.23%/-54.22% in two long repeats with all per-eye margins. This
closes only the layout-held-out development check; the assets are still reused
and display-wall still fails. The remaining gate is licensed asset-held-out
evaluation with complete frame accounting. See the [layout holdout screen]
(tools/mmgeo/WHOLE_ASSET_LAYOUT_HOLDOUT_SCREEN_20261205.md).

That licensed asset-held-out check is now negative. Across 16 Poly Haven meshes
that passed the frozen exact-face and boundary preflight, the same whole-asset
cluster1 cut lost 2.2705 dB to same-face QEM and 9.1299 dB to same-face
meshoptimizer; it won PSNR on 3/16 and 0/16 assets. This closes the current
transfer rule as a general method despite the reused-scene speed signal. The
screen reports PSNR/SSIM/silhouette only because the Windows FLIP extension
was blocked; it is not a GPU or mobile result. See the [asset-transfer screen]
(tools/mmgeo/POLYHAVEN_ASSET_TRANSFER_SCREEN_20261205.md). A replacement
candidate must be a new, predeclared mechanism rather than another threshold
or asset-specific rule.

The legal same-loader PLY bridge then tested four reserved holdout assets at
ratio 0.60. Its interleaved aggregate was 29.12% faster than source, but one
frozen eye lost 0.1668 dB, so the per-eye gate rejected the fixed ratio. A
camera-labeled oracle that used the cut on two eyes and source geometry on the
third passed the static floor at -16.74% aggregate GPU p50. This is an upper
bound, not a selector: it has no view predictor, hysteresis, moving-camera
metric, or complete cost accounting. The nearest-eye plus two-frame-hysteresis
follow-up failed the 48-frame path gate (worst PSNR -0.2653 dB, GPU p50 only
-2.97%), so close this view-conditioned construction. Do not reopen it with
another hysteresis or nearest-eye sweep. See the [oracle screen]
(tools/mmgeo/VIEW_GATED_CUT_ORACLE_SCREEN_20261205.md) and [path screen]
(tools/mmgeo/VIEW_GATED_PATH_SCREEN_20261205.md).

A topology-preserving meshoptimizer vertex-cache/fetch reorder was the next
distinct layout probe. It was 11.16--13.74% faster on the four-asset bridge but
16.74% slower on an independent armchair/bronze pair, despite negligible image
change. Close this hardware-dependent control; do not select the positive
cohort as a method result. See the [reorder screen]
(tools/mmgeo/VERTEX_CACHE_REORDER_SCREEN_20261205.md).

The next hierarchy-objective probe, `--boundary-length-grouping`, was also
negative. It grew parents by physical shared-boundary length released per new
tile. The bronze DAG changed from 50 to 48 nodes, but the matched cut lost
0.0705 dB PSNR and ran 3.20% slower; armchair was unchanged in quality and
0.90% slower. This is **0/2** complete gates and is closed. See the
[boundary-length screen](tools/mmgeo/BOUNDARY_LENGTH_GROUPING_SCREEN_20261205.md).

The predeclared boundary-band ranking control is closed as well. It kept the
exact welded boundary contract but did not improve the quality/cost frontier:
the candidate used 43.1319% of source triangles versus 42.9040% for the
control, lost 0.0138 dB mean PSNR, and was 6.4% slower on the Iris Xe
same-loader screen. No Android run is justified by this result. See the
[boundary-band screen](tools/mmgeo/BOUNDARY_BAND_RANKING_SCREEN_20261205.md).

Selective normal-seam chart merging is closed too. Exact-position, exact-UV
normal seams were allowed to share chart connectivity, but matched-face PSNR
still trailed meshoptimizer by 5.8709 dB on armchair and 7.3772 dB on bronze.
Topology and welded-boundary checks passed; no mobile run is justified. See the
[normal-seam chart screen](tools/mmgeo/NORMAL_SEAM_CHART_SCREEN_20261205.md).

The curvature-ranked collapse screen is closed too. At equal face counts it
lost 6.7682 dB and 6.0423 dB to meshoptimizer on the two development assets,
and were 2.27% and 1.75% slower on GPU p50. No mobile run or second algorithmic
branch is justified. See the [curvature screen]
(tools/mmgeo/CURVATURE_COLLAPSE_SCREEN_20261205.md).

The existing ClusterLOD border-area compensation is closed too. With legal
boundary-preserving cuts, dilation remained 0.7677 dB and 5.4765 dB below
meshoptimizer and was 6.86% and 5.84% slower on GPU p50. Do not reopen the
boundary line with another compensation parameter. See the [boundary-dilation
screen](tools/mmgeo/CLUSTERLOD_BOUNDARY_DILATION_SCREEN_20261205.md).

The soft-boundary variant is closed too. At matched 1,335/920-face cuts it
lost 0.4999 dB and 5.6422 dB to meshoptimizer and was 6.45% and 3.67% slower
on GPU p50. Do not continue boundary locks/dilation variants; a successor must
change the simplification objective or representation. See the [soft-boundary
screen](tools/mmgeo/CLUSTERLOD_SOFT_BOUNDARY_DILATION_SCREEN_20261205.md).

As a final legality control, clearing the ClusterLOD boundary-lock bit emitted
cuts that missed 8 and 16 welded source boundary edges and added 4 and 8 on
armchair and bronze respectively. Those candidates are not scored for image or
timing and do not reopen the boundary line. See the [unlock-boundary
screen](tools/mmgeo/CLUSTERLOD_UNLOCK_BOUNDARY_SCREEN_20261205.md).

The relaxed global-parent quality threshold was screened next on the frozen
16-asset Poly Haven transfer pool. Against same-face meshoptimizer it changed
mean PSNR by only +0.00095 dB (8 wins / 8 losses), while mean SSIM and both
silhouette/coverage errors regressed. It exposed no complete-frame cost win,
so the option was removed and this representation branch is closed. See the
[relaxed global-root screen]
(tools/mmgeo/GLOBAL_ROOT_RELAXED_QUALITY_TRANSFER_SCREEN_20261205.md).

The receipt-driven worst-view selector is now implemented and replayed on the
24 topology-valid armchair frontiers. It admitted 6 candidates but selected
`frontier_0-7-5` at -3.1653% versus stock GPU p50; none met the 5% cost gate.
This closes selection-only changes on that hierarchy. See the [measured
selector screen](tools/mmgeo/MEASURED_FRONTIER_SELECTOR_SCREEN_20261205.md).

A new two-depth scale policy is the first repeatable local performance signal
within the same active line. With `cluster1` at authored scale `<= 0.48`,
`cluster2` through `0.60`, and source above that, it passed the per-eye image
floor and measured -15.88%/-12.60% on two long mixed-scale repeats and
-16.11%/-15.88% on two long layered-aisles repeats. The policy adds split draws
(8 to 10 or 7 to 15) but removes enough vertex work to win on this Iris Xe
screen. This is still reused-layout development evidence: it excludes CPU and
presentation cost, has no untouched-asset confirmation, and has not beaten the
official meshoptimizer comparator at an equal quality floor. Freeze these
thresholds and evaluate the reserved licensed asset-held-out set next; do not
retune them from the same scenes. See the [two-depth scale policy screen]
(tools/mmgeo/SCALE_DEPTH_POLICY_SCREEN_20261214.md).

The required licensed glTF holdout was materialized and scored once with the
thresholds frozen. The source-index cuts failed all three eyes by roughly
-0.46 dB PSNR and +0.000277 LDR-FLIP, but 8 of 10 generated depth cuts also
failed the directed boundary contract. A same-loader Linux mmgeo preflight
removed that audit ambiguity for FlightHelmet: both legal 0.50 and 0.25
requests emitted approximately 50% cuts, so the required 25% depth is not
available under the current hierarchy. This is a budget-eligibility failure,
not a quality score; do not substitute the 50% cut or retune thresholds. The
next gate must change hierarchy construction or use an official hierarchy with
a legal second depth, then rerun the frozen policy once. See the [licensed
holdout screen](tools/mmgeo/SCALE_DEPTH_HOLDOUT_SCREEN_20261214.md) and [legal
depth preflight](tools/mmgeo/MMGEO_LEGAL_DEPTH_PREFLIGHT_SCREEN_20261205.md).

The corrected same-loader PLY bridge resolved the boundary-contract ambiguity
for four reserved assets and generated legal 0.50/0.60 cuts. The frozen policy
passed every per-eye image floor, but its two long interleaved Iris Xe repeats
were only -1.7630% and -4.2418% GPU-p50 versus source, below the predeclared 5%
cost gate. Exact-face meshoptimizer controls were faster in both paired runs
(-6.1857% and -4.8212%) with the same image floor. This closes the legal
two-depth configuration as a performance method; the bridge remains a control,
not a SIGGRAPH or mobile result. The next candidate must change the selection
mechanism or cost representation rather than retune these thresholds. See the
[legal holdout screen](tools/mmgeo/SCALE_DEPTH_LEGAL_HOLDOUT_SCREEN_20261205.md).

The scale recheck at 1,000 instances kept the legal cuts and caps unchanged.
It measured -7.4128% GPU p50 versus source, but all three frozen eyes exceeded
the LDR-FLIP ceiling by +0.00012852, +0.00022630, and +0.00017296. The
conjunctive image gate therefore rejects the speed signal; the second repeat
was not run after this decisive failure. This closes the two-depth policy at
dense scale as well. See the [dense recheck]
(tools/mmgeo/SCALE_DEPTH_HOLDOUT_DENSE_RECHECK_20261205.md).

An exhaustive scene oracle over the same four legal assets tested all 80
non-source source/0.50/0.60 assignments. Eight combinations passed every
per-eye image floor; the frozen fastest combination was 15.12% and 16.34%
faster than all-source in two long repeats. The matched meshoptimizer
assignment was still faster by 11.19% and 5.93%, so the strong-baseline gate
fails. This closes asset-identity scene selection and any further combination
or threshold sweep. See the [scene-frontier screen]
(tools/mmgeo/LEGAL_HOLDOUT_SCENE_FRONTIER_SCREEN_20261205.md).

A finer-level control (`levels=16`, `ratio=0.85`) did not solve eligibility on
`GlassVaseFlowers`: quality-gated 0.25 emitted 46.8795% with exact boundaries;
gate-off emitted 24.9858% but added six boundary edges and 56 flipped
triangles. Close level-count-only changes and gate disabling. The next gate is
a new simplification or hierarchy constraint, with the same quality and
boundary checks frozen.

Joint grouping and larger leaves were then screened as boundary-count controls:
the 0.25 request reached 45.6113% and 42.9040%, respectively, with exact
welded boundaries, but neither reached 25%. Close these simple construction
variants; a successor must change the cross-cluster simplification constraint
or error objective.

Disabling attribute-QEM was also closed on the same holdout: the gated 0.25
request emitted 52.8641% with exact boundaries, worse than the default
attribute-aware construction. Keep the attribute terms and change the
cross-cluster simplification or error objective instead.

The fixed-tree rechecks already close the two cheapest proxy variants: the
stored cut is the exact minimax projected-error cut, and a bounding-sphere tile
fan-out proxy produces only a monotone trade. See the [tree optimum recheck](tools/mmgeo/TREE_CUT_OPTIMUM_RECHECK_20261203.md)
and [cost-frontier recheck](tools/mmgeo/TREE_COST_FRONTIER_RECHECK_20261203.md).
The existing mixed-detail controls also fail the fixed quality-and-cost floor
against meshoptimizer; see the [quality-cost screen](tools/mmtrain/QUALITY_COST_FLOOR_SCREEN_20261203.md).
The legal-cut solver is now executable with injectable per-node quality and
cost receipts; its triangle-proxy pilot is documented in the [selector pilot](tools/mmgeo/QUALITY_COST_SELECTOR_PILOT_20261203.md).
The first whole-asset per-node receipt preflight materialized all 159 targets
of the saved armchair DAG and checked them on Iris Xe/D3D12. Its equal-face
stored cut was 6.32 dB below the normal-parity meshoptimizer control, with
+0.00523 mean FLIP and +7.87% p50 GPU time. An older zero-normal receipt is
excluded as incomparable. This validates the receipt plumbing but closes no new
official-hierarchy method; the [preflight report](tools/mmgeo/NODE_QUALITY_FRONTIER_PREFLIGHT_20261204.md)
records the distinction and raw hashes.
The pinned upstream ClusterLOD demo has also been instrumented in a research
copy to export its group/cluster refinement graph. Its native level-one cut
was 2.995 dB below the normal-parity fair meshoptimizer control and 6.77%
slower; this is an input/export preflight, not the active controller result.
For the checked armchair, the graph is a whole-asset level chain rather than
independent spatial groups, so legal mixed-cut selection still needs a
partitioned hierarchy with crack-free boundaries. See the [official ClusterLOD
preflight](tools/mmgeo/OFFICIAL_CLUSTERLOD_LEVEL_PREFLIGHT_20261204.md).
The subsequent partitioned/disjoint research copy and its boundary-preserve
follow-up supplied that topology test: the graph became independently
refinable and the exact 1,337-face frontier became topology-valid, but it lost
0.7695 dB mean PSNR and was 8.11% slower than stock. That construction is now
closed; a future experiment must change hierarchy geometry or objective rather
than repeat boundary or partition tuning.
The first software-only metric plumbing is recorded in the [quality preflight](tools/mmgeo/QUALITY_PREFLIGHT_20261204.md)
and carries no hardware-cost claim.
The first multi-threshold image-quality curve is recorded in the [threshold-cut calibration](tools/mmgeo/QUALITY_CURVE_20261204.md).
The first Iris Xe/D3D12 same-face hardware comparison closes the tested
threshold/ratio variant against meshoptimizer; see the [hardware quality-cost curve](tools/mmgeo/HARDWARE_QUALITY_COST_CURVE_20261204.md).
At this point in the 2026-12-04 chronology, the proposed implementation was a
worst-view quality-floor selector: every calibration view would stay under its
declared loss floor before a cheaper cut was admitted. Its executable contract
and smoke test are recorded in the
[multi-view selector report](tools/mmgeo/MULTIVIEW_QUALITY_FLOOR_SELECTOR_20261204.md);
the three-view Iris Xe calibration rejects the old ratio cut but does not yet
exercise the new selector on untouched assets; see the [hardware calibration](tools/mmgeo/MULTIVIEW_HARDWARE_QUALITY_FLOOR_CALIBRATION_20261204.md).
Two frozen PolyHaven entries now extend the matched-face screen with normal
parity: `bronze_ray_statue` loses 7.3305 dB mean PSNR while being 1.66% slower,
and `chinese_armchair` loses 5.8709 dB while being 4.16% slower. These close the current DAG/ratio
implementation on two new assets, but they do not supply per-node receipts for
the still-unvalidated worst-view selector. See the [bronze-ray report](tools/mmgeo/MULTIVIEW_HARDWARE_UNTOUCHED_BRONZE_RAY_20261205.md)
and [armchair report](tools/mmgeo/MULTIVIEW_HARDWARE_UNTOUCHED_CHINESE_ARMCHAIR_20261205.md).
The 150-node single-replacement neighborhood around the armchair cut also
produced 0/150 quality passes; its fastest candidate was 2.49% slower and its
best PSNR candidate remained 1.58 dB behind meshoptimizer. This closes local
cut selection changes, while preserving the distinction from a genuinely new
hierarchy and from additive per-node receipts.
A 64/64 cluster partition changed the graph to 178 nodes but still scored
32.40 dB at 1,337 faces and was 4.83% slower than meshoptimizer. Cluster-size
alone is therefore closed; a remaining candidate must change the construction
objective rather than only the partition limits.
The finite follow-up grid is also closed: 32/32 reached 1,337 faces but scored
32.4005 dB and was 3.39% slower, while 256/256 selected 1,335 faces and failed
the matched-face eligibility check. No quality claim is made for the latter;
see the [32/32 and 256/256 screen](tools/mmgeo/MULTIVIEW_HARDWARE_CLUSTER32_256_CHINESE_ARMCHAIR_20261205.md).
The stock normal-cone clustering option also failed at 1,335 matched faces:
5.8005 dB below meshoptimizer and 1.60% slower. Close this as a baseline;
the next candidate must change the construction objective or geometry. See the
[cone-weight screen](tools/mmgeo/MULTIVIEW_HARDWARE_CONE_WEIGHT_CHINESE_ARMCHAIR_20261206.md).
A frozen `dag-group=2,4,8,16` screen on the same armchair then produced the
same normalized 1,337-face geometry for every grouping. It therefore changes
neither static quality nor raster geometry cost; MMB byte differences were not
measured as a complete streaming or frame-time result. Close grouping-only
construction and do not count it as a new method. See the [grouping screen](tools/mmgeo/DAG_GROUPING_ARMCHAIR_SCREEN_20261205.md).
A contour-aware exact-budget DP over the saved DAG then improved FLIP against
the weak ManyMesh cut but remained 0.6556 dB below meshoptimizer, worsened
silhouette XOR by 0.000392, and was 5.30–6.88% slower in two runs. Close this fixed proxy
configuration; the signal does not pass the all-metric quality/cost gate. See
the [contour-aware screen](tools/mmgeo/CONTOUR_AWARE_DAG_ARMCHAIR_SCREEN_20261205.md).
A multi-budget armchair extension then tested uniform ratios 0.55, 0.60, and
0.65; all were slower than the 1,337-face meshoptimizer control, and ratio
0.65 still lost 0.3982 dB mean PSNR while being 5.63% slower. Close this
uniform-ratio extension; it does not exercise the per-node worst-view selector.
See the [ratio extension](tools/mmgeo/MULTIVIEW_HARDWARE_RATIO_EXTENSION_CHINESE_ARMCHAIR_20261204.md).
The same protocol on the CC-BY GlassBrokenWindow development asset also loses
to same-face meshoptimizer by 2.48 dB mean PSNR and is 2.15% slower after
matched normals; see
the [cross-asset screen](tools/mmgeo/MULTIVIEW_HARDWARE_CROSS_ASSET_20261204.md).
The same asset's historical 491-face CPU exception also loses by 2.71 dB mean
PSNR under hardware rendering, so it cannot reopen the old ratio line.
An index-only meshoptimizer vertex-cache reorder kept quality identical but
was 0.73% slower at p50 in a longer Iris Xe run; close that engineering
control as well. See the [reorder screen](tools/mmgeo/INDEX_CACHE_REORDER_SCREEN_20261204.md).
A repeated 33-draw versus one-draw armchair isolation changed p50 by only
0.26% with identical geometry, so a global-root draw-count shortcut also misses
the 5% gate. See the [global-root proxy](tools/mmgeo/MULTIDRAW_GLOBAL_ROOT_PROXY_CHINESE_ARMCHAIR_20261204.md).
An exact unique-vertex/binning proxy on three stored graphs found no strictly
dominating legal threshold cut, so it also cannot be used to claim a free
performance win. See the [vertex/binning frontier screen](tools/mmgeo/CUT_VERTEX_BIN_FRONTIER_20261204.md).
The BC-18 global-locked quality construction was also rendered at an exact
6,204-face budget on `rock_09`. Two frozen Iris Xe/D3D12 offscreen runs were
3.16% to 5.12% slower than official cluster v1.3, and global-locked lost
0.1721 dB mean PSNR and 0.000695 mean SSIM. Its small FLIP/silhouette changes
did not pass the all-metric floor. Close this construction as a performance
candidate; the harness is not a complete-frame measurement and it does not
supply the missing per-node receipts for the active selector. See the
[hardware screen](tools/mmgeo/BC18_GLOBAL_LOCKED_HARDWARE_SCREEN_20261204.md).
BC-20 lowered the target of the boundary-locked global v1.3 solve on `rock_09`;
the 0.58% and 2.51% reductions both failed the quality/cost gate, while the
unrestricted whole-mesh control remained a baseline-only trade. See the
[BC-20 result](tools/mmtrain/BASE_CUT_BC20_RESULT_20261204.md).
The eight-asset BC-20 extension passed on only 1/8 assets and averaged
−0.562 dB PSNR for the locked arm, so lower-budget boundary locking is closed
as a stable candidate. See the [cross-asset screen](tools/mmtrain/BASE_CUT_BC20_CROSS_ASSET_20261204.md).

## Operator floor dominates the standard FSR1 metric: measurement gate passed

A frozen exact decomposition on the same 21 reused models / 16 source groups
separated the upscaler's own error (`FSR1(full detail)` against the
full-resolution reference) from the LOD-induced error (candidate against
`FSR1(full detail)`). All 336 runs / 4,032 images were captured on the expected
Iris Xe adapter with one camera manifest per asset/distance, the algebra closes
to a 5.7e-16 relative residual, and 1,512 view/arm pairs reproduce the bound
prior receipt to 0.0021 dB mean / 0.215 dB max. The floor is 22x to 406x the LOD
term (median 113x, all 21 assets above 10x). Against an operator-consistent reference the operator keeps
68%-91% of the native cross-method magnitude and restores the native asset-level
ordering in 18 of 21 assets; the standard metric matches in 5 of 21 with 50.8%
pairwise agreement. The previously reported +3.989 dB / +6.849 dB interaction
correlates 0.9999 with the negation of the native delta, so it records the
operator removing sensitivity, not favouring ManyMesh. **Consequence: close the
"operator destroys LOD signal" reading, treat the standard post-FSR target as an
invalid optimization objective at this sample size, and re-target the open
question to the base cut deficit (4.23 dB behind QEM and 6.76 dB behind
meshoptimizer at exact face count natively).** This is a measurement and protocol
result; it establishes no method and revives no closed configuration. See the
[protocol](tools/mmtrain/OPERATOR_FLOOR_DECOMPOSITION_PROTOCOL_20261201.md),
[result](tools/mmtrain/OPERATOR_FLOOR_DECOMPOSITION_RESULT_20261201.md),
[receipt](tools/mmtrain/operator_floor_decomposition_20261201.json), and
[derived statistics](tools/mmtrain/operator_floor_decomposition_20261201_DERIVED.json).

## BC-1. Static seam penalty measured

On the 21-model Iris Xe development cohort, static seam locks cost the same
QEM solver 1.539 dB PSNR [1.261, 1.849]. This falls between the frozen small
and large penalty regions. The locked solver still leads the ManyMesh cut
by 6.159 dB [5.113, 7.228] with lower LDR-FLIP on all 21 models. See the
[protocol](tools/mmtrain/BASE_CUT_BC1_PROTOCOL_20261202.md) and
[result](tools/mmtrain/BASE_CUT_BC1_RESULT_20261202.md).

## BC-2. Node quota penalty measured on the eligible subset

The archive's directed interfaces recover source ownership for 19 models.
Sixteen also meet every node quota and topology check. Relative to global
allocation under the same seam contract, the original quotas cost 0.983 dB
PSNR [0.549, 1.425]. The quota-matched control still led ManyMesh by 5.489 dB
[4.557, 6.547] on the eligible subset. Leave the whole-cohort decision open.
The ManyMesh output uses original source positions much more often.
See the [BC-2 result](tools/mmtrain/BASE_CUT_BC2_RESULT_20261202.md).

## BC-3. Endpoint restriction measured

All 16 BC-2 eligible models also reached all 683 frozen node quotas with
endpoint-only QEM. Against free placement, endpoint restriction cost
0.853 dB [0.615, 1.100], an intermediate effect under the frozen rule.
Endpoint QEM still led the ManyMesh cut by 4.636 dB [3.801, 5.540] and
trailed archived meshoptimizer by 3.226 dB [2.302, 4.167]. Next, isolate
collapse ranking or intermediate-level constraints under fixed final quotas.
The full evidence gate for a new method remains open.
See the [BC-3 result](tools/mmtrain/BASE_CUT_BC3_RESULT_20261202.md).

## BC-4. One quadric restart has a small effect

All 16 endpoint-only model pairs met the final quota checks at 640×360
4× MSAA on Iris Xe. A halfway restart from current surface planes changed
PSNR by +0.109 dB [-0.014, +0.261], inside the frozen ±0.5 dB band.
Close the single-restart explanation under this protocol.
See the [BC-4 result](tools/mmtrain/BASE_CUT_BC4_RESULT_20261202.md).

## BC-5. Actual intermediate schedule gave mixed results

At 640×360 4× MSAA on Iris Xe, the staged arm gained 0.543 dB on Iceplant
and lost 0.562 dB on Ottoman versus direct endpoint QEM at the same
node quotas. Iceplant retained one shared native node. Ottoman replayed
all 66 stages including six merges. Both schedules trail global stock
meshoptimizer at exact total faces. See the
[BC-5 result](tools/mmtrain/BASE_CUT_BC5_RESULT_20261203.md).

## BC-6 and BC-7. The stock gap shrinks under shared constraints

At the same final node quotas and internal partitions, the strict
contract rejects all 16 stock outputs. A separate compatibility audit
admits 12 without changing the indices or the quotas, and rejects
genuine edge and face conflicts. The subset comparison finds +0.336 dB
PSNR [−0.034, +0.821] and worse FLIP versus endpoint QEM. Global
stock still leads by 3.244 dB at equal total faces. See the
[strict test](tools/mmtrain/BASE_CUT_BC6_RESULT_20261203.md) and
[compatibility test](tools/mmtrain/BASE_CUT_BC7_RESULT_20261203.md).

## BC-8. Synchronized internal seam edits miss both quality thresholds

All 12 development models met the exact total face budget and the topology
checks. Qualifying blocks covered more than half the source faces of each
model. At 640×360 with 4× MSAA on Iris Xe, synchronized endpoint collapses
at the same node quotas changed PSNR by −0.149 dB [−0.483, +0.162] and
LDR-FLIP by +0.000020 [−0.000018, +0.000069] versus locked endpoint QEM.
Union QEM led by 0.612 dB and compatible stock by 3.573 dB. Close the
bounded seam prepass. See the [BC-8 result](tools/mmtrain/BASE_CUT_BC8_RESULT_20261203.md).

## BC-9. Pair-local face allocation recovers little of the union gap

The two reallocation controls reproduced the BC-8 baselines and admitted
all 12 assets. At 640×360 with 4× MSAA on Iris Xe, reallocating under locked
seams added 0.124 dB [0.015, 0.241] and the FLIP interval crossed zero.
Reallocating under synchronized seams added 0.073 dB [−0.029, 0.198].
Union still leads the locked reallocation by 0.339 dB. Compatible stock
leads by 3.300 dB. Close the tested cumulative-queue-cost allocator. The
remaining gap motivates a distinct intervention, with compatible stock
as the development gate.
See the [BC-9 result](tools/mmtrain/BASE_CUT_BC9_RESULT_20261203.md).

## BC-10. Marginal quadric priority lowers FLIP with mixed PSNR

All 12 models matched 488 node quotas and the BC-3 geometry and topology
controls. At 640×360 with 4× MSAA on Iris Xe, subtracting inherited error
from other patches changed PSNR by −0.014 dB [−0.035, +0.004]. Marginal
ranking changed PSNR by +0.110 dB [−0.084, +0.262] and LDR-FLIP by
−0.0000236 [−0.0000361, −0.0000121] versus endpoint QEM. The frozen PSNR
gate failed. Separate patches produced different geometry on the Ottoman
probe even with a shared protected-edge catalog. Keep both tested ranking
configurations closed and compare any different partition design against
a stock control in the same partition.
See the [BC-10 result](tools/mmtrain/BASE_CUT_BC10_RESULT_20261203.md).

## BC-11. Moving locked seams helps against the original partition

At 640×360 with 4× MSAA on Iris Xe, angular repartitioning with the same
meshoptimizer solve and every original quota gained 0.244 dB [0.039,
0.494] with lower FLIP over the original partition. Its 0.047 dB
[−0.021, +0.160] gain over compact repartitioning and the paired FLIP
interval both missed the gate. A separate exact solve established
21 and 24 edges versus 25 and 36 for greedy compact on two tested
pairs, with local topology and quotas preserved. That probe motivates
a stronger search control before retesting any feature objective.
See the [BC-11 result](tools/mmtrain/BASE_CUT_BC11_RESULT_20261203.md).

## BC-12. Certified shorter seams do not improve the greedy control

Fifty certified replacements reduced the seam count by 180 on 11 matched
models, with eight models meeting the frozen coverage gate. At 640×360 and
4× MSAA on Iris Xe, the PSNR difference was −0.039 dB [−0.303, +0.164]
and both quality intervals crossed zero. Rock failed the cross-patch edge
ownership audit despite local pair eligibility. Close the unweighted edge
count objective as a quality intervention. A subsequent objective must
account for visibility and pass cross-patch composition before capture.
See the [BC-12 result](tools/mmtrain/BASE_CUT_BC12_RESULT_20261203.md).

## BC-13. Source visibility changes seam placement with limited coverage

At equal seam counts and node quotas, the visibility-aware objective
increased total visible contour length by 37.6% on 40 changed pairs.
On the 11 admitted models at 640×360 and 4× MSAA on Iris Xe, the whole-model
PSNR difference versus facing-only was −0.003 dB [−0.035, +0.032], and the
FLIP interval crossed zero. Two models met the frozen rule for distinct
geometry. Close this fixed-count configuration at the coverage gate.
A later objective should measure the impact of an actual geometry edit
through the final AA operator, with enough feasible changes to exercise
the intervention. See the [BC-13 result](tools/mmtrain/BASE_CUT_BC13_RESULT_20261203.md).

## BC-14. Direct MSAA scoring misses the seam-selection gate

Select one of the three archived seam choices per pair by its actual
RGB loss under native 4× MSAA. The static composition passed quota and
topology checks on all 11 reused models. On odd azimuths at both distances,
it added +0.044 dB [+0.017, +0.080] against certified compact, with a FLIP
interval crossing zero. The gain over either uniform BC-13 choice was less
than +0.03 dB. Global meshoptimizer led by 3.241 dB at equal total faces.
Close the independently selected fixed-menu configuration under the frozen
gate. The confirmation assets remain unscored.
See the [BC-14 result](tools/mmtrain/BASE_CUT_BC14_RESULT_20261203.md).

## BC-15. Larger domains recover the majority of the static dB gap

BC-16 identified a vertex-count defect in the WASM wrapper used below.
The published frames describe the archived meshes. The primary comparison
was later repeated with corrected counts. See the
[BC-16 audit](tools/mmtrain/BASE_CUT_BC16_RESULT_20261203.md) and
[BC-17 rerun](tools/mmtrain/BASE_CUT_BC17_RESULT_20261203.md).

The same vendored meshoptimizer solver in groups of up to eight nodes
matched all 12 models at identical total faces. Against per-node stock,
PSNR increased +1.903 dB [1.572, 2.258] and LDR-FLIP fell by 0.000136
[−0.000178, −0.000094]. The strongest global control still led by 1.341 dB.
This passes the domain-effect diagnostic. A candidate now needs to preserve
quality under legal mixed cuts and compare its group switching and complete
frame cost to upstream clustered LOD. Leave the confirmation assets unscored.
See the [BC-15 result](tools/mmtrain/BASE_CUT_BC15_RESULT_20261203.md).

## BC-16. Corrected groups lose to the official exact-face hierarchy cut

The official geometry-only meshoptimizer v1.3 level-one output defined
each face budget. Eight pairs matched and four stock outputs failed the
topology gate. On the eight admitted models, grouped minus stock was
−0.914 dB [−1.452, −0.360] and +0.0000559 LDR-FLIP
[+0.0000206, +0.0000949]. Close the fixed retargeted partition as a method
candidate. A topology-constrained comparison needs a stock configuration
with an explicit boundary policy and clear budget coverage. See the
[BC-16 result](tools/mmtrain/BASE_CUT_BC16_RESULT_20261203.md).

## BC-17. Corrected group-size effect reproduces against per-node cuts

With both arms regenerated at the original quotas, 10 pairs passed strict
geometry. Corrected grouping gained +1.632 dB [1.076, 2.114] and reduced
LDR-FLIP by 0.0001231 [−0.0001764, −0.0000592]. The BC-16 loss to official
clustered stock governs method selection. The effect on the older
per-node control does not reopen that candidate.
See the [BC-17 result](tools/mmtrain/BASE_CUT_BC17_RESULT_20261203.md).

## BC-18 and BC-19. Replay the global budget with group interfaces fixed

Updating the solver at fixed quotas had a small PSNR effect. With the
interfaces pinned, pooling gained +1.109 dB. Removing only the internal
locks gained a further +0.743 dB. Both lower PSNR limits fell below the
+0.5 dB criterion. Independently replaying the pooled quotas kept +1.043 dB
of the gain and left +0.066 dB to the global locked solve. The replay
had a small PSNR difference and an unresolved FLIP difference against
official cluster LOD. A candidate allocation rule still needs to improve
quality at matched total cost. See the [boundary controls](tools/mmtrain/BASE_CUT_BC18_RESULT_20261203.md)
and [quota replay](tools/mmtrain/BASE_CUT_BC19_RESULT_20261203.md).

## FSR interaction replicated on local Iris Xe: transfer gate passed

The 640x360 comparison was preregistered and repeated across all 21 reused
models / 16 source groups through OpenGL on the local Iris Xe via WSLg D3D12.
All 294 renderer runs reported the expected adapter; all 3,528 image hashes,
camera matches, FSR activation pairs, and 3,024 per-view PSNR rows passed the
independent audit. The full-resolution-MSAA to half-resolution-FSR PSNR
interaction was +3.9888 dB vs QEM (95% source-group CI [+2.9694, +4.9683]) and
+6.8495 dB vs meshoptimizer ([+5.6060, +8.1188]). Under FSR, ManyMesh's PSNR
was near-tied to both controls; FLIP was lower, SSIM was lower, and silhouette
XOR was slightly higher with intervals crossing zero. The frozen interaction
and non-regression margins passed on this desktop path. This confirms transfer
of the operator interaction, not a geometry-optimization gain, equal-time
result, mobile result, or contribution. The later operator-floor decomposition
shows that interaction is the negation of the native ranking rather than an
operator advantage, so read this section as a replication of the arithmetic,
not of a quality benefit. Keep all prior optimizer configurations
closed. Any successor must be a newly frozen mechanism within A+B and beat
same-face fitted controls before the reserved confirmation pool is scored. See
the [protocol](tools/mmtrain/FILAMENT_FSR1_IRIS_XE_REPLICATION_PROTOCOL_20261129.md),
[result](tools/mmtrain/FILAMENT_FSR1_IRIS_XE_REPLICATION_RESULT_20261129.md),
[receipt](tools/mmtrain/filament_fsr1_iris_xe_20261129.json), and
[independent audit](tools/mmtrain/filament_fsr1_iris_xe_20261129_AUDIT.json).

## Same-child parent choice under final FSR1: gate failed

On the reused Shapes asset, replacing one group-2 parent with an audited
same-child group-8 alternative preserved the 40,550-face budget and exact cut
boundary. Across eight frozen views, all final half-resolution FSR1 images
were byte-identical, so the mean quality delta was exactly zero and the
+0.25 dB / 6-positive-view gate failed. Close this parent pair; do not score
the confirmation pool or treat this as a candidate method. The one-asset
Vulkan llvmpipe screen establishes no hardware or mobile behavior. See the
[protocol](tools/mmgeo/FSR1_SHARED_PARENT_ALTERNATIVE_SCREEN_PROTOCOL_20261129.md)
and [result](tools/mmgeo/FSR1_SHARED_PARENT_ALTERNATIVE_SCREEN_RESULT_20261129.md),
with a post-run [provenance amendment](tools/mmgeo/FSR1_SHARED_PARENT_ALTERNATIVE_SCREEN_EXECUTION_AMENDMENT_20261129.md)
for the preparation-script hash mismatch.

## Filtered-boundary proxy transfer: gate failed

The frozen geometry-only contour-impact sampler was transferred to 18 pinned
CC0 development assets. All 18 passed the minimum geometry eligibility count,
but only four supplied two or more informative views (10/54 views). The
16-frequency proxy matched the exact sampled silhouette ranking on all 10
informative views (rho 1.0; regret 0%), yet the required 12 informative assets
were not reached. Close this proxy/sampler configuration; do not run a full-
image study or confirmation scoring from it. This is silhouette-only
feasibility, not quality evidence. See the
[protocol](tools/mmgeo/FILTERED_BOUNDARY_TRANSFER_SCREEN_PROTOCOL_20261129.md)
and [result](tools/mmgeo/FILTERED_BOUNDARY_TRANSFER_SCREEN_RESULT_20261129.md).

## FSR1 local-swap oracle: gate failed

The frozen four-asset, 32-view oracle screen found only +0.00304 dB mean PSNR
headroom over the geometry-ranked legal swap choice (95% asset-bootstrap CI
[+0.00062, +0.00613]), versus the required +0.25 dB. FLIP and SSIM moved
slightly in the favorable direction, but the practical PSNR gate failed. Close
this sampled FSR1 swap-ranking configuration; do not train a selector from it
or score the reserved confirmation pool. The oracle is an upper bound, not a
deployable method. See the [protocol](tools/mmtrain/FILAMENT_FSR1_DAG_SWAP_ORACLE_PROTOCOL_20261129.md)
and [result](tools/mmtrain/FILAMENT_FSR1_DAG_SWAP_ORACLE_RESULT_20261129.md).

## FSR1 cluster-size-only ablation: gate failed

On the reused Monkey asset, a 64-vertex/64-triangle cluster setting was
compared with the default 128/128 setting at the same 7,872-face cut over
eight fixed views. Both passed the recorded topology screen, but the smaller
clusters lost 0.0731 dB mean PSNR and worsened mean LDR-FLIP by 0.0001126.
Close this cluster-size-only configuration; it is not evidence against a
different output-aware construction objective. The capture used the
current-workspace Debug renderer on Vulkan llvmpipe and provides no hardware
performance or generalization result. See the [frozen protocol](tools/mmtrain/FILAMENT_FSR1_CLUSTER_PARTITION_SCREEN_20261129_PROTOCOL.md),
[result](tools/mmtrain/FILAMENT_FSR1_CLUSTER_PARTITION_SCREEN_20261129_RESULT.md),
and [capture and score receipts](tools/mmtrain/filament_fsr1_cluster_partition_screen_capture_20261129.json).

## FSR1 joint-swap oracle: gate failed

The frozen 32-view extension exported 16 composites with up to two splits and
two merges on every view, all at the baseline face count and passing the
geometry gate. The composite-only oracle improved equal-asset mean PSNR over
the single-swap oracle by only +0.003066 dB (95% asset-bootstrap interval
[-0.002763, +0.011443] dB), versus the frozen +0.25 dB margin. The union of
both candidate sets gained +0.004551 dB. Close this joint-swap candidate family;
do not tune it further or train a selector. An independent audit checked all
1,088 rendered PNG hashes, recomputed all 1,056 candidate MSE values and all
96 selected-image metric triplets, and reproduced the gate. This is a four-
asset Vulkan llvmpipe CPU screen, not GPU or mobile evidence. See the
[protocol](tools/mmtrain/FILAMENT_FSR1_DAG_COMPOSITE_ORACLE_PROTOCOL_20261129.md),
[result](tools/mmtrain/FILAMENT_FSR1_DAG_COMPOSITE_ORACLE_RESULT_20261129.md),
[preflight](tools/mmtrain/filament_fsr1_dag_composite_oracle_PREFLIGHT_20261129.json),
[score](tools/mmtrain/filament_fsr1_dag_composite_oracle_20261129.json), and
[independent audit](tools/mmtrain/filament_fsr1_dag_composite_oracle_AUDIT_20261129.json).

## FSR1 QEM dithered-gradient diagnostic: failed

The frozen 32-direction QEM-control diagnostic finished on the reused
`crystalline_iceplant` arm. Eight antithetic sub-LSB JVPs increased rho from
0.2947 to 0.3405, but the 95% bootstrap lower bound remained -0.0325, paired
rho-change lower bound was -0.0537, and sign agreement stayed at 50%. The 6.58x
compute ratio passed its cap; gradient-fidelity gates did not. Close this
dither estimator, do not run the fresh five-arm gate or create optimizer
updates, and do not score geometry quality. See the [protocol](tools/mmtrain/FILAMENT_FSR1_QEM_DITHERED_GRADIENT_DIAGNOSTIC_20261129_PROTOCOL.md),
[result](tools/mmtrain/FILAMENT_FSR1_QEM_DITHERED_GRADIENT_DIAGNOSTIC_20261129_RESULT.md),
[receipt](tools/mmtrain/filament_fsr1_qem_dithered_gradient_diagnostic_20261129.json),
and [independent audit](tools/mmtrain/filament_fsr1_qem_dithered_gradient_diagnostic_AUDIT_20261129.json).

## Corrected CPU-to-MSAA gradient gate: passed for optimizer-study eligibility

The earlier CPU surrogate and matched-pattern captures failed image parity; the
old gradients remain invalid. After correcting the PLY color fields, a fresh
`direct_projective` primary-ray path passed six-view parity against the local
Iris Xe D3D12 4x-MSAA output (minimum correlation 0.996081; maximum RMSE
0.012337). The frozen 32-direction test then passed its derivative gate:
Spearman rho 0.890029 (95% bootstrap interval [0.736884, 0.953664]) and
27/32 signs agreed, with all 32 directions geometry-eligible. This advances
only to a separately frozen development optimizer study. It is not a quality
result or evidence against matched-face QEM and meshoptimizer. See the
[protocol](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_GRADIENT_PROTOCOL_20261127.md),
[report](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_GRADIENT_20261127.md),
and [score receipt](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_GRADIENT_SCORE_20261127.json).

## Shader-matched shared-DAG fit screen: gate failed

The corrected objective was applied jointly to legal 2,286-, 5,290-, and
7,934-face cuts, with independently fitted exact-face meshoptimizer/QEM
controls. All 144 raw-geometry CPU/D3D12 parity pairs passed (minimum
correlation 0.994274; maximum linear RMSE 0.013839), and every fitted geometry
passed the boundary, face-count, displacement, and normal constraints. On the
eight reserved views, however, the shared DAG fit lost to its equally fitted
control at every budget: −4.155, −5.309, and −2.127 dB pooled sRGB PSNR; mean
FLIP worsened by 0.001195, 0.001478, and 0.000598 respectively. No budget met
the frozen combined PSNR/SSIM/FLIP gate. This is one reused asset and four
held-out direction groups, not independent asset confirmation. Close this
corrected single-asset configuration and do not score the larger confirmation
pool with it. See the [protocol](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_DAG_PROTOCOL_20261127.md),
[report](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_DAG_20261127.md),
[per-view metrics](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_DAG_RESULT_20261127.json),
and local raw receipts under `out/msaa-shader-matched-dag-v2-20261127/`.

## Full-resolution shader-matched shared-DAG diagnostic: gate failed

The single changed factor was training at 640×640 against the source's native
640×640 4×-MSAA box-resolved target, instead of fitting a 96×96 surrogate.
Fresh views passed all 144 raw CPU/Iris Xe parity checks (minimum correlation
0.992811; maximum RMSE 0.013665), and every fitted arm passed structural
constraints. The shared DAG still lost to equally fitted exact-face controls at
all three budgets: −6.598, −5.035, and −1.701 dB PSNR, with worse LDR-FLIP at
each budget. This closes the tested full-resolution shared-DAG configuration;
it does not prove that every image-driven fitting method fails. The 640×640
CPU fit took 864.79 s and peaked at 2.00 GB RSS. See the [frozen protocol](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_DAG_FULLRES_PROTOCOL_20261127.md),
[report](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_DAG_FULLRES_20261127.md),
[per-view result](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_DAG_FULLRES_RESULT_20261127.json),
and local raw receipts under `out/msaa-shader-matched-dag-fullres-20261127/`.

## Independent-cut image-fit upper bound: gate failed

To isolate whether cross-level parameter sharing explained the negative shared
DAG result, each of the three cuts was fit with its own position array on a
fresh whole-direction split. All 144 raw CPU/Iris Xe parity pairs passed
(minimum correlation 0.993594; maximum RMSE 0.013724), and every fit passed its
per-cut geometry constraints. Against equally fitted exact-face controls, the
independent fits lost 7.003, 4.717, and 1.759 dB PSNR and worsened LDR-FLIP at
all budgets. The fits did improve raw DAG PSNR by 0.435–2.124 dB, but this did
not approach the controls. Shared MMLG vertices also diverged by as much as
0.006222 normalized units (tolerance 0.000001), so these arrays are not a
position-consistent DAG. Close this diagnostic; it does not establish that
all image-guided geometry fitting fails. See the [protocol](tools/mmtrain/CPU_MSAA_SURROGATE_DAG_INDEPENDENT_CUT_PROTOCOL_20261127.md),
[report](tools/mmtrain/CPU_MSAA_SURROGATE_DAG_INDEPENDENT_CUT_20261127.md),
[per-view result](tools/mmtrain/CPU_MSAA_SURROGATE_DAG_INDEPENDENT_CUT_RESULT_20261127.json),
and local raw receipts under `out/msaa-dag-independent-cuts-20261127/`.

## Shader-matched fixed-topology optimizer pilot: gate failed

On the 2,286-face meshoptimizer initializer, eight CPU full-batch steps reduced
training MSE by 2.623%; the same candidate reduced local Iris Xe D3D12 training
MSE by 15.086%. The two held-out D3D12 views instead regressed by 0.531% mean
MSE: view 16 improved by 2.571%, while view 20 worsened by 6.188%. The
candidate retained all faces and passed the boundary, 0.0005 displacement,
and 0.20 signed-normal constraints (observed minimum 0.5620), but missed the
predeclared requirement of at least 1% held-out improvement with no greater
than 1% per-view regression. Close this fixed-topology configuration. The
result is one reused asset, two correlated held-out views, and flat grayscale
MSE; no QEM arm, FLIP/SSIM/LPIPS, ManyMesh DAG-boundary optimization, or device
performance result was measured. See the
[frozen protocol](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_OPTIMIZER_PROTOCOL_20261127.md),
[report](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_OPTIMIZER_20261127.md),
[score](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_OPTIMIZER_SCORE_20261127.json),
and [per-view receipt](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_OPTIMIZER_D3D12_20261127.json).

## Local Deliot-style fit result: gate failed

The non-CUDA fixed-topology route has now been run on Iris Xe/D3D12 at an exact
5,290-face budget. On reused train asset 84736, all four optimizer updates
were rejected in both the ManyMesh and exact-face meshoptimizer arms; their
geometry did not change. An exact deterministic replay confirms all 40
line-search trials failed the normal-floor guard before loss evaluation, with
negative minimum signed normal ratios in every trial. On 24 previously scored
diagnostic views, ManyMesh was behind meshoptimizer by 6.686 dB pooled PSNR and
0.001732 mean LDR-FLIP.
This closes this exact optimizer configuration and does not advance the
confirmation pool. The raw trace, quality gate, and execution hashes are in the
[result report](tools/mmtrain/DELIOT_MSAA_PER_PIXEL_FIT_DEV_20261127.md),
[machine-readable receipts](tools/mmtrain/deliot_msaa_per_pixel_fit_dev_raw_20261127.json),
and the [instrumented rejection replay](tools/mmtrain/DELIOT_FIT_REJECTION_DIAGNOSTIC_20261127.md).
The numerical-mesh-quality constraint and projected-line-search family is
established prior art; see the updated [prior-art screen](docs/manymesh/siggraph-prior-art-screen-20261123.md).

## Active-normal projection follow-up: gate failed

The frozen Hildreth-projected update converged to the `1e-6` linearized
feasibility tolerance on all eight updates, but accepted only 1/4 ManyMesh
updates and 0/4 meshoptimizer updates. The one ManyMesh update improved
training MSE but worsened mean LDR-FLIP by 0.000980 on the 24 reused views.
It remained behind projected meshoptimizer by 6.343 dB PSNR and 0.002712
mean FLIP; all structural geometry checks passed. This is an established
numerical control, not a novelty candidate, and this frozen configuration is
closed. See the [protocol](tools/mmtrain/DELIOT_ACTIVE_NORMAL_PROJECTION_DEV_PROTOCOL_20261127.md),
[report](tools/mmtrain/DELIOT_ACTIVE_NORMAL_PROJECTION_DEV_20261127.md), and
[raw/quality receipts](tools/mmtrain/deliot_active_normal_projection_raw_20261127.json).

## Filament TAA / distance-LOD paired quality screen: mixed result

The frozen 32-frame, 24-degree path has now been applied unchanged to all
eight qualifying repository OBJ fixtures. Every source/cut and AA arm has
matching camera manifests; four assets log moving cut changes. Across assets,
TAA raises PSNR/SSIM over native but worsens LDR-FLIP. Against TAA, 4x MSAA
raises PSNR by 1.019 dB and lowers FLIP by 0.000997, while SSIM is 0.000527
lower. In the switch-local subset of four assets, the PSNR interval crosses
zero but the FLIP result still favors MSAA. CGVQM-5 is retained as a separate
video proxy; each AA mode uses its own full-source reference, so scores across
modes are descriptive only. This is a development-fixture screen on CPU
llvmpipe, with no equal-frame-time or hardware evidence. It does not justify
custom temporal-history code. See the [protocol](tools/mmtrain/FILAMENT_MULTI_ASSET_AA_SCREEN_PROTOCOL_20261127.md),
[per-model report](tools/mmtrain/FILAMENT_MULTI_ASSET_AA_SCREEN_20261127.md),
[static metrics](tools/mmtrain/FILAMENT_MULTI_ASSET_AA_SCREEN_20261127.json),
[video validation](tools/mmtrain/FILAMENT_MULTI_ASSET_AA_VIDEO_VALIDATION_20261127.json),
and [CGVQM receipt](tools/mmtrain/FILAMENT_MULTI_ASSET_AA_CGVQM_20261127.json).

## Geometry versus image reconstruction at equal GPU time: narrow 10% mix signal

A frozen reanalysis of the existing 720p Iris Xe/D3D12 mixed-scene receipt
found 38 eligible geometry/source pairs within 5% median GPU pass time. An
edge-matched cluster cut with 4x MSAA passed the PSNR/SSIM/FLIP margins on
6/7 views against each view's best matched full-source native/MSAA/SMAA/
upscaling arm, across two layouts. The third layout has only one matched view;
one view in `layered-aisles` regressed against source MSAA. Other geometries
either fail the layout rule or have no near-face time match. A new, frozen
reconstructed-input capture then covered nine topology-screened assets, all
three layouts, and all nine views. The fixed cluster2+4x-MSAA arm ran at 0.2485x
the full-source 4x-MSAA median GPU pass time; no geometry/source pair fell
within the frozen 5% time band. Its result is **budget mismatch; equal-time
quality is unavailable**, not a quality loss.

A separate frozen whole-instance LOD mix tested 10%, 20%, and 30% face-reduction
targets. The 10% target (actual reductions 10.3% to 14.2%) matched seven views;
five passed all frozen PSNR/SSIM/LDR-FLIP margins, in two layouts. This met the
pre-registered source-only rule to advance to an asset-held-out development
screen, but the stronger QEM/meshoptimizer time audit below closes the mix for
this budget and scene setup. The five passing source comparisons were against cubic upscaling or
native rendering. Only two views matched source 4x MSAA; both passed PSNR/SSIM
non-regression limits but missed the frozen FLIP-improvement threshold. Seven
views were too fast for equal-time quality decisions. This is not a win over MSAA or evidence against strong
same-face QEM/meshoptimizer controls. The 20% variant matched only one layout
and is closed; 30% had no matches, so equal-time quality is unavailable. This
remains offscreen GPU-pass timing on reused development assets with a flat
shader, not full application frame time, mobile validation, or novelty
evidence. See the [instance-mix result](tools/mmtrain/EQUAL_GPU_TIME_INSTANCE_MIX_VS_AA_RESULT_20261128.md),
[frozen mix protocol](tools/mmtrain/EQUAL_GPU_TIME_INSTANCE_MIX_VS_AA_PROSPECTIVE_20261128.md),
[cluster2 protocol](tools/mmtrain/EQUAL_GPU_TIME_CLUSTER2_VS_AA_PROSPECTIVE_20261128.md),
[cluster2 result](tools/mmtrain/EQUAL_GPU_TIME_CLUSTER2_VS_AA_RESULT_20261128.md),
[reconstruction preflight](tools/mmtrain/EQUAL_GPU_BUDGET_GEOMETRY_VS_AA_RECONSTRUCTION_PREFLIGHT_20261128.md),
[original protocol](tools/mmtrain/EQUAL_GPU_BUDGET_GEOMETRY_VS_AA_20261127_PROTOCOL.md),
[post-hoc report](tools/mmtrain/EQUAL_GPU_BUDGET_GEOMETRY_VS_AA_20261127.md),
and [per-pair result](tools/mmtrain/EQUAL_GPU_BUDGET_GEOMETRY_VS_AA_20261127_RESULT.json).

A post-hoc audit of that same capture now checks the 10% mix against the
captured QEM and whole-mesh meshoptimizer arms. None of the nine views is
within the frozen ±5% time band for either control. The mix is 2.32–2.84× the
QEM GPU-pass time (median 2.75×) and 2.34–2.85× meshoptimizer (median 2.72×).
Equal-time quality against those controls is unavailable, so the earlier
source-only advancement does not survive this stronger-control screen. Close
the 10% mix for the current budget/scene setup; do not score confirmation data
or promote unmatched image scores. This is post-hoc analysis of the existing
capture, not an independent run. See the [diagnostic script](tools/mmtrain/analyze_instance_mix_vs_mesh_simplifiers.py)
and [per-view receipt](tools/mmtrain/equal_gpu_time_mix_vs_simplifiers_diagnostic_20261128.json).

## Current disposition: fitting gates closed or stopped; dithered QEM estimator failed

The fixed-topology, shared-DAG, full-resolution shared-DAG, and independent-cut
image-fit configurations have now all been scored locally against eligible
same-face fitted controls. Each tested configuration failed its frozen gate;
the independent-cut upper bound also violated cross-level vertex identity.
Do not describe the nvdiffmodeling control as the next or first candidate
experiment. That particular two-asset CUDA run remains unexecuted, but it is
optional evidence about that comparator and is not a prerequisite for the
negative CPU/D3D12 results or a reason to continue the closed fitting family.

A post-hoc, hash-verified attribution of the 21-model Iris Xe FSR1 replication
found that binary silhouette XOR contains only 0.66% of ManyMesh's squared
linear-luminance error after half-resolution MSAA plus FSR1 (95% source-group
interval 0.33%–1.18%); QEM and meshoptimizer were similarly below 0.6%. XOR
pixel area increased while its error share fell. This contradicts contour
dominance for this operator and closes contour concentration as the motivation
for a new FSR-aware mechanism. It does not establish that silhouette error is
perceptually harmless or identify a replacement objective. See the [frozen
protocol and result](tools/mmtrain/FILAMENT_FSR1_SILHOUETTE_ATTRIBUTION_IRIS_XE_RESULT_20261129.md)
and [per-view receipt](tools/mmtrain/filament_fsr1_silhouette_attribution_iris_xe_20261129.json).

A paired four-region decomposition of the same captures assigns 99.34% of
ManyMesh's FSR1 error to pixels covered by both reference and candidate
(95% source-group interval 98.81%–99.66%); shared-background pixels contribute
0.005%. The corresponding QEM and meshoptimizer results are nearly identical.
This argues against spending the next experiment on contour-only or
background-halo correction. It does not tell whether common-coverage error is
caused by depth/position or normal/shading mismatch. The [frozen protocol and
result](tools/mmtrain/FILAMENT_FSR1_ERROR_REGION_ATTRIBUTION_IRIS_XE_RESULT_20261129.md)
and [per-view receipt](tools/mmtrain/filament_fsr1_error_region_attribution_iris_xe_20261129.json)
record the diagnosis. Before selecting a new A+B optimizer, isolate these
interior error components on the same pinned cameras.

The frozen FSR1 ranking study supplied a replacement research question:
optimize legal cluster-DAG geometry for the final half-resolution-MSAA plus
FSR1 EASU/RCAS output, keeping group boundaries locked and hierarchy cuts
consistent. The 640x360 development screen passed its preregistered operator-
interaction gate against exact-face QEM and meshoptimizer; see the
[protocol](tools/mmtrain/FILAMENT_FSR1_GEOMETRY_RANKING_640X360_FOLLOWUP_PROTOCOL_20261128.md),
[result](tools/mmtrain/FILAMENT_FSR1_GEOMETRY_RANKING_640X360_RESULT_20261128.md),
and [receipt](tools/mmtrain/filament_fsr1_quality_640x360_20261128.json).
The subsequent corrected five-arm derivative gate failed on the Poly Haven
QEM control; a frozen dithered-gradient diagnostic on that arm also failed
(rho 0.341, 95% lower bound -0.032, sign agreement 50%). No optimizer update or
quality score is authorized by these results. The broad hierarchy-optimization
question remains unproven, not a claimed contribution.
That result motivated a distinct pilot but did not establish a method gain. The
CPU FSR operator passed forward parity; its original base-gradient geometry-
direction gate failed (rho 0.059, bootstrap lower bound -0.356, sign agreement
46.9%). A post-hoc midpoint-gradient reanalysis of those same directions
improved rho to 0.738 and sign agreement to 65.6%, still below the frozen 70%
threshold. A fresh preregistered 32-direction replication then passed: rho
0.788, bootstrap lower bound 0.548, and sign agreement 78.1%. Hash and camera
audit passed for all 1,536 captured images. This validates directional
derivative prediction on one software-rendered asset only. No geometry was
optimized, and the original pilot is still ineligible for quality scoring.
The midpoint estimator has also passed on one legal 5,290-face MMLG cut with
all 1,109 cluster-boundary vertices fixed (rho 0.995, bootstrap lower bound
0.975, 32/32 signs); an independent audit verified 64 variants and 1,572
images. The subsequent frozen multi-cut optimizer passed derivative gates on
all three DAG cuts, all three exact-face controls, and the pooled DAG score.
Its training line search accepted a shared DAG step at 1/4 and QEM at 1/8, but
the 2,286-face meshoptimizer control had no legal loss-decreasing step and the
5,290-face meshoptimizer control violated the face-normal floor at every
scale. The frozen rule stopped before held-out image scoring. A separate
geometry-only step-boundary diagnostic then tested each unchanged proposal at
its maximum normal-safe scale and fixed half/quarter fractions. Shared MMLG,
the 5,290-face meshoptimizer control, and the QEM control found training-loss
decreases; the 2,286-face meshoptimizer control regressed at all three scales.
This shows the original scale schedule was too coarse for two arms, but the
all-controls feasibility gate still fails. Do not score held-out views or the
confirmation pool. See the [diagnostic result](tools/mmtrain/FILAMENT_FSR1_FEASIBLE_STEP_DIAGNOSTIC_20261128_RESULT.md),
[protocol](tools/mmtrain/FILAMENT_FSR1_FEASIBLE_STEP_DIAGNOSTIC_20261128_PROTOCOL.md),
and [raw receipt](out/fsr1-feasible-step-diagnostic-20261128/result.json).
See the
[optimizer result](tools/mmtrain/FILAMENT_FSR1_MULTICUT_SECANT_OPTIMIZER_20261128_RESULT.md),
[protocol](tools/mmtrain/FILAMENT_FSR1_MULTICUT_SECANT_OPTIMIZER_20261128_PROTOCOL.md),
[directional receipt](tools/mmtrain/filament_fsr1_multicut_secant_optimizer_20261128_DERIVATIVES.json),
and [structural audit](tools/mmtrain/filament_fsr1_multicut_secant_optimizer_20261128_CANDIDATE_AUDIT_FINAL.json).
After these runs, a serialized-geometry audit found 45/384 signed perturbation
meshes below the required 0.20 normal-ratio floor after OBJ serialization. The
old 32-direction derivative gates and updates therefore no longer certify
geometry-qualified samples; the optimizer and step-size results above are
historical exploratory traces, not valid comparative evidence. The one-cut
boundary-locked study is separate because it performs feasibility checks on
serialized coordinates. See the
[geometry audit result](tools/mmtrain/FSR1_SERIALIZED_GEOMETRY_AUDIT_20261128_RESULT.md),
[audit protocol](tools/mmtrain/FSR1_SERIALIZED_GEOMETRY_AUDIT_20261128_PROTOCOL.md),
and [raw receipt](out/fsr1-serialized-geometry-audit-20261128/result.json).
The earlier boundary-locked cut evidence is in the
[DAG-cut protocol](tools/mmtrain/FILAMENT_FSR1_DAG_INTERIOR_ADJOINT_PROTOCOL_20261128.md),
[result](tools/mmtrain/FILAMENT_FSR1_DAG_INTERIOR_ADJOINT_20261128_RESULT.md),
[audit](tools/mmtrain/filament_fsr1_dag_interior_adjoint_20261128_IMAGES.json),
[exploratory report](tools/mmtrain/FILAMENT_FSR1_SECANT_ADJOINT_DIAGNOSTIC_20261128.md),
[confirmation protocol](tools/mmtrain/FILAMENT_FSR1_SECANT_ADJOINT_CONFIRMATION_20261128_PROTOCOL.md),
[confirmation result](tools/mmtrain/FILAMENT_FSR1_SECANT_ADJOINT_CONFIRMATION_20261128_RESULT.md),
and [image audit](tools/mmtrain/filament_fsr1_secant_adjoint_confirmation_20261128_IMAGES.json).

A corrected five-arm derivative gate now uses attribute-preserving geometry
and fresh source/base capture. Four arms pass, but the Poly Haven QEM control
fails (rho 0.295, bootstrap lower bound -0.109, sign agreement 50%), so the
frozen rule stops before an optimizer update. Do not score quality or treat the
older Poly Haven training losses as valid; they came from the defective writer.
This tested configuration is closed at the derivative gate. Any new optimizer
proposal needs its own frozen estimator protocol and equal-face QEM and
meshoptimizer controls. See the
[corrected result](tools/mmtrain/FILAMENT_FSR1_ATTRIBUTE_PRESERVING_DIRECTION_GATE_RESULT_20261129.md),
[protocol](tools/mmtrain/FILAMENT_FSR1_ATTRIBUTE_PRESERVING_DIRECTION_GATE_PROTOCOL_20261129.md),
[audit](tools/mmtrain/filament_fsr1_attribute_preserving_direction_gate_AUDIT_20261129.json),
[fresh base receipt](tools/mmtrain/filament_fsr1_attribute_preserving_base_capture_20261129.json),
and [historical training result](tools/mmtrain/FILAMENT_FSR1_TWO_ASSET_OPTIMIZER_TRAINING_GATE_RESULT_20261128.md).

DiffSimp (Oh, arXiv:2611.31018v1, 23 Nov 2026) has now been read in full. Its
fixed-history differentiable QEM, deployed simplified-mesh image objectives,
held-out-view PSNR/SSIM/LPIPS, explicit-mesh optimization, and post-simplification
fine-tuning control make generic differentiable simplification and post-fit
quality established prior art. The [updated prior-art screen](docs/manymesh/siggraph-prior-art-screen-20261123.md)
records the exact overlap and limitation: DiffSimp does not describe Filament
MSAA/FSR1 or a pre-existing locked-boundary cluster DAG, but this difference is
only a testable distinction and may be too incremental.

Before any optimizer quality scoring, freeze a protocol that tests whether the
hierarchy contributes beyond a single deployment-matched mesh fit. The midpoint
estimator passed only a directional test on one llvmpipe asset; it does not
provide a general per-vertex geometry gradient. Validate the optimizer's actual
update direction on fresh renderer perturbations before scoring its candidate.
Use one loss/operator: actual Filament half-resolution 4x-MSAA plus FSR1 EASU/RCAS for
final scoring, with a differentiable approximation whose per-direction
predictions pass that separately frozen fidelity test.
Compare the jointly optimized legal DAG against: unoptimized ManyMesh,
matched-face QEM and meshoptimizer; a DiffSimp-style forward-only simplifier;
and separately post-simplification-fine-tuned single-cut meshes initialized
from both QEM and meshoptimizer under the same loss. Add smoothing-only and
equal-displacement controls. The single-cut controls isolate generic fitting
from any gain due to sharing vertices across DAG levels.

Use the 21 existing assets only for development, with whole contiguous camera
azimuth regions held out across both distances; preserve the reserved 30-model
confirmation set. Freeze geometry inputs, budget, camera regions, loss,
optimizer, stopping rule, regularizers, renderer settings, and decision margins
before inspecting candidate scores. Before image scoring, require exact locked
boundary identity in every legal cut, valid topology, no new self-intersections,
sliver or signed-normal failures, and shared-position consistency across levels.
Report PSNR, SSIM, LDR-FLIP, silhouette XOR, sampled surface distance/normals,
and complete geometry bytes, offline optimization time, load time, peak memory,
and runtime rendering cost. Keep full-resolution MSAA as a secondary
cross-operator diagnostic. A development pass only earns one evaluation on the
untouched confirmation set; it is not a contribution claim. Equal-complete-frame
time, hardware GPU, and mobile claims require separate physical-device evidence.

The forward-operator preflight is now complete. The CPU PyTorch transcription
matches 12 paired Filament Vulkan llvmpipe views with mean RGB RMSE 0.002195,
maximum per-view RMSE 0.002590, and mean Pearson correlation 0.995009. It used
`mm_bench --postprocess-only` for the 320x180 4x-MSAA inputs. This passes only
the primal operator gate; the standalone input capture is 8-bit and is not the
exact internal dynamic-resolution texture. See the
[protocol](tools/mmtrain/FILAMENT_FSR1_MOBILE_CPU_FORWARD_PREFLIGHT_20261128_PROTOCOL.md),
[result](tools/mmtrain/FILAMENT_FSR1_MOBILE_CPU_FORWARD_POSTPROCESSED_20261128.md),
and [per-view receipt](tools/mmtrain/FILAMENT_FSR1_MOBILE_CPU_FORWARD_POSTPROCESSED_20261128.json).

The first actual-render geometry-direction derivative attempt stopped before
rendering: 6 of its 32 frozen random directions could not meet the symmetric
minimum epsilon while preserving the 0.20 face-normal floor. No image scores
were produced. The failure is recorded in the
[geometry preflight report](tools/mmtrain/FILAMENT_FSR1_GEOMETRY_DIRECTION_PREFLIGHT_20261128.md)
and [all-direction receipt](out/filament-fsr1-geometry-direction-gradient-20261128/geometry_preflight.json).
A v2 protocol now selects the first 32 geometry-eligible directions from a
fixed 64-direction stream, using geometry checks only and retaining rejected
rows. Its quality and derivative gates are unchanged; see the
[v2 protocol](tools/mmtrain/FILAMENT_FSR1_GEOMETRY_DIRECTION_GRADIENT_20261128_V2_PROTOCOL.md).
That corrected screen completed and failed derivative fidelity: rho 0.0594,
direction-bootstrap 95% lower bound -0.3556, and sign agreement 46.9%, despite
the base CPU FSR replay passing its primal thresholds. All 1,536 perturbed
images and camera manifests passed the artifact audit. Do not score the
FSR-aware geometry candidate with this derivative path. See the
[result report](tools/mmtrain/FILAMENT_FSR1_GEOMETRY_DIRECTION_GRADIENT_20261128.md),
[score receipt](tools/mmtrain/filament_fsr1_geometry_direction_gradient_20261128_v2_corrected.json),
and [image audit](tools/mmtrain/filament_fsr1_geometry_direction_gradient_20261128_v2_corrected_IMAGES.json).
The WSL and workspace Git revisions differ, so full-tree source identity is
not established; relevant renderer files match and the current-binary base
replay passed its frozen forward thresholds. See the
[build provenance audit](tools/mmtrain/FILAMENT_FSR1_BUILD_PROVENANCE_20261128.md).

The FSR operator derivative screen has now failed despite passing base-image
parity. Do not score geometry candidates with this derivative path. The
same-operator diagnostic is complete: autograd versus finite differences had
rho 0.389–0.440 and sign agreement 65.6–71.9% over five step scales, with no
consistent convergence as the step shrank. The current CPU FSR gradient is not
a reliable finite-step predictor even before accounting for Filament mismatch
or input quantization. EASU's piecewise edge classification and gather
neighborhood may contribute, but this is not a causal diagnosis. See the
[same-operator result](tools/mmtrain/filament_fsr1_cpu_autograd_directional_fd_20261128.json)
and [step-size sweep](tools/mmtrain/filament_fsr1_cpu_autograd_local_step_sweep_20261128.json).
The screen needs no CUDA. The separate
nvdiffmodeling comparator is CUDA-specific and is not a prerequisite. A fresh
midpoint derivative path later passed all DAG and control fidelity gates, but
the frozen multi-cut optimizer stopped before quality scoring because two
meshoptimizer controls had no legal training-loss-decreasing update. Keep that
configuration closed; a new optimizer formulation requires a new protocol and
must solve the control-feasibility gate before held-out scoring.

The original CPU surrogate failed its frozen directional thresholds and image
parity audit, so those old gradients remain ineligible. The corrected
shader-matched path subsequently passed its own six-view primal and
32-direction derivative gates, allowing a separately frozen development
optimizer study. This later gate does not erase the earlier result or establish
that fitting improves quality. See the [original diagnostic](tools/mmtrain/CPU_MSAA_SURROGATE_FIDELITY_20261127.md),
[corrected protocol](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_GRADIENT_PROTOCOL_20261127.md),
and [corrected result](tools/mmtrain/CPU_MSAA_SURROGATE_SHADER_MATCHED_GRADIENT_20261127.md).

## Recent baseline coverage gap

The 21-model quality screen compares against QEM and meshoptimizer, but does
not include two recent published simplifiers. Liu et al. (TOG / SIGGRAPH Asia
2025) evaluate their in-the-wild textured-mesh method on Poly Haven and
Thingi10K, with geometric/texture metrics and a user study. The authors' page
links no implementation; a third-party TypeScript port is not a verified
reproduction. I audited the MIT port at commit
`3b9195cb75cf32014bf7a0ff0b1e42f94ecc5fe9` in the ignored `out/` directory:
type checking passes in Windows and WSL. Its Windows Vitest runner cannot start
because Vite's safe-path setup receives `spawn EPERM`; in the D-drive WSL the
suite ran with 457/458 passing, with the one failure in a texture-worker
progress assertion (`batchId === -1`). Neither run validates fidelity to the
paper.
Bhosikar et al. (CVPR 2026 workshop) describe FA-QEM for generated and
real-world meshes. Rechecked 2026-11-28, the official project page still says
code is coming soon, and its code link resolves to the placeholder
`github.com/yourusername/FA-QEM` (404). There is no author implementation to
audit yet. Recheck before any new broad simplification comparison; see the
expanded [prior-art screen](docs/manymesh/siggraph-prior-art-screen-20261123.md).

This does not invalidate the existing frozen negative results. It does mean
that a broad simplification-quality claim or a new candidate comparison must
include a verified Liu et al. implementation when one is available, or state
the reproduction gap, and must check FA-QEM availability before freezing the
baseline set. Neither paper alone evaluates a cluster DAG after a specified
final AA/upscaler.

The community port has now passed a one-asset geometry-only feasibility screen
on BarramundiFish at exactly 1,932 faces. Its source-boundary audit passed, but
it was far worse than the same-face QEM and meshoptimizer controls on the 24
fixed views, both with native sampling and 4x MSAA. The port is not an author
release, textures were not transferred, and this one reused asset does not
reproduce or reject the published method. It does not advance to a multi-asset
study. See the [frozen protocol](tools/mmtrain/STMW_COMMUNITY_PORT_BARRAMUNDIFISH_PROTOCOL_20261127.md),
[result](tools/mmtrain/STMW_COMMUNITY_PORT_BARRAMUNDIFISH_20261127.md), and
[raw per-view receipt](tools/mmtrain/stmw_community_port_barramundifish_raw_20261127.json).

A separate single-cut CPU feasibility preflight has now tested MMLG node-label
reconstruction and projective RGB fitting with shared cluster-boundary
vertices locked. On reused train asset 84736, the fitted ManyMesh cut did not
beat the same optimizer on an exact-face meshoptimizer control; the frozen
gate failed. This is not a test of fitting all DAG levels or of the final AA /
upscaler operator, and it does not replace Gate 1 or advance the confirmation
pool. See its [protocol](tools/mmtrain/CLUSTER_DAG_PROJECTIVE_FIT_PREFLIGHT_PROTOCOL_20261127.md)
and [report](tools/mmtrain/CLUSTER_DAG_PROJECTIVE_FIT_PREFLIGHT_20261127.md).

A shared-position follow-up fit three selected cuts of the same DAG jointly.
It failed against fitted exact-face controls at 2,286, 5,290 and 7,934 faces;
the 7,934-face meshoptimizer geometry was ineligible and fitted QEM was the
predeclared fallback. This closes that one-asset, three-cut CPU configuration.
It does not fit every legal cut or transition and uses a sampling proxy rather
than the final AA/upscaler. It is not a Gate 1 pass or confirmation result. See
the [frozen protocol](tools/mmtrain/CLUSTER_DAG_MULTICUT_PROJECTIVE_FIT_PROTOCOL_20261127.md),
[report](tools/mmtrain/CLUSTER_DAG_MULTICUT_PROJECTIVE_FIT_20261127.md), and
[raw receipt](tools/mmtrain/CLUSTER_DAG_MULTICUT_PROJECTIVE_FIT_20261127.json).

Close prior art includes Hasselgren et al.'s differentiable mesh and shading
optimization for simplification and LOD. Their full paper uses MSAA during
optimization for its shape-and-appearance prefiltering application to improve
silhouette visibility gradients while matching a supersampled target; it does
not state that MSAA is used for every simplification experiment. Reported 1-spp
results are rendered without AA unless noted. Thus differentiable fitting,
scale-specific appearance fitting, and MSAA-assisted silhouette gradients are
already established. The remaining experiment question is whether fitting a
hierarchy for a specified final reconstruction operator improves quality over
applying that same operator to unoptimized geometry, while retaining legal
cluster-DAG cuts and boundaries. The local three-cut CPU screen did not test
that operator or establish a gain, so this remains untested and is not a
novelty claim. [Full paper](https://users.aalto.fi/~laines9/publications/hasselgren2021egsr_paper.pdf) |
[Luebke and Erikson](https://dl.acm.org/doi/10.1145/258734.258847) |
[Luebke's detailed dissertation treatment](https://www.luebke.us/publications/pdf/dissertation.pdf) |
[Sander et al.](https://hhoppe.com/silclip.pdf)

Dou et al.'s [Differentiable Micro-Mesh Construction (CVPR 2024)](https://openaccess.thecvf.com/content/CVPR2024/papers/Dou_Differentiable_Micro-Mesh_Construction_CVPR_2024_paper.pdf)
is another close precedent. It optimizes displacement-based geometry against
multi-view image loss and selects adaptive per-triangle subdivision levels
from image-space improvement. Its representation and compact ray-tracing
target differ from a standard cluster-DAG triangle mesh, but differentiable
image-driven geometry fitting and adaptive LOD are not a novelty distinction.
Its evaluation holds out views of each optimized asset, not transfer to unseen
assets, and does not report fitting through final MSAA or temporal upscaling.
Any later comparison must state this overlap and test only the narrower
final-reconstruction-operator question.

DMesh++ (ICCV 2025) also reconstructs changing-topology meshes from multi-view
image loss and uses pixel-area antialiasing in a custom CUDA differentiable
renderer to obtain geometry visibility gradients. It reconstructs meshes from
observations rather than simplifying an authored mesh into a cluster-DAG LOD,
and does not evaluate its result through a separate final hardware MSAA or
upscaler pipeline. This rules out claiming topology-changing image optimization
or antialiasing-derived visibility gradients as new by themselves. See the
[paper](https://openaccess.thecvf.com/content/ICCV2025/html/Son_DMesh_An_Efficient_Differentiable_Mesh_for_Complex_Shapes_ICCV_2025_paper.html),
[supplement](https://openaccess.thecvf.com/content/ICCV2025/supplemental/Son_DMesh_An_Efficient_ICCV_2025_supplemental.pdf),
and [prior-art screen](docs/manymesh/siggraph-prior-art-screen-20261123.md).

Choi et al.'s [LTM (CVPR 2024)](https://openaccess.thecvf.com/content/CVPR2024/papers/Choi_LTM_Lightweight_Textured_Mesh_Extraction_and_Refinement_of_Large_Unbounded_CVPR_2024_paper.pdf)
is a close comparator for the simplify-then-optimize sequence. It applies
differentiable image loss to per-vertex deformation after geometry-aware QSlim
decimation, regularizes mesh shape and normals, and selectively subdivides and
re-decimates during training. Its full system reconstructs neural-SDF scenes
and optimizes a neural appearance field, so it is not a drop-in baseline for a
given authored asset. Still, Gate 2 must include an LTM-style fixed-LOD
render-guided vertex-deformation control on the same authored inputs, face
budget, training views, and final reconstruction operator, or document a
specific feasibility reason before scoring. A cluster-DAG result must improve
on this control as well as QEM and meshoptimizer; the DAG distinction alone is
not novelty. [Full-paper audit](docs/manymesh/siggraph-prior-art-screen-20261123.md).

The recent [T²-Splat preprint](https://arxiv.org/abs/2611.06974) is a close
neighbor: it combines QEM edge collapses, gradient-driven vertex splits,
multi-view image supervision, and scale-adaptive per-face mip-textures to reduce
aliasing and flicker. This closes broad claims to differentiable adaptive mesh
topology and scale-filtered appearance recovery. It reconstructs scenes from
images rather than building a cluster DAG for a supplied authored asset, and
it does not evaluate a separate final hardware MSAA or upscaler. Because its
task and renderer differ, it is required prior art but not a direct matched-face
baseline for the frozen source-mesh experiment. Any Gate 2 paper claim must show
that legal cluster-DAG optimization improves the output of the same specified
final reconstruction operator over unoptimized geometry; that distinction is
still untested and does not itself establish novelty. See the expanded
[prior-art screen](docs/manymesh/siggraph-prior-art-screen-20261123.md).

Hierarchy-level fitting also overlaps conceptually with [V3DG (SIGGRAPH
2025)](https://arxiv.org/html/2505.06523), which differentiably fits cluster
levels in a Gaussian representation. Boundary simplification overlaps directly
with [HLOD ASAP (2026)](https://doi.org/10.1111/cgf.70380): its publisher
preview describes a binary progressive-mesh hierarchy with per-neighbor
boundary PMs and compares against Quick-VDR's locked-boundary construction.
The full methods and quantitative results remain unavailable in the reviewed
sources. Triangle-mesh controls must also address
[Quick-VDR](https://diglib.eg.org/server/api/core/bitstreams/c7622379-a7d8-4af9-ae6e-977df7a26ea3/content).
Adaptive HLOD construction, parent-child vertex interpolation, and crack- and
popping-free view-dependent transitions are also described by Li's SIGGRAPH
Asia 2022 poster and CVMP 2023 paper ([2022 poster abstract](https://www.siggraph.org/wp-content/uploads/2023/01/SA-22-SIGGRAPH-Asia-2022-Posters.html),
[2023 proceedings abstract](https://www.siggraph.org/wp-content/uploads/2023/12/CVMP-23-Proceedings-of-the-20th-ACM-SIGGRAPH-European-Conference-on-Visual-Media-Production.html)).
Li's related i3D 2023 poster paper is available in full and details grid
partitioning, octree-like merges, parent-child displacement bounds, and
viewpoint-dependent vertex blending ([paper](https://i3dsymposium.org/2023/posters/rui_li_paper.pdf)).
It reports 82.4M aggregate HLOD triangles for a 60.0M-triangle source and
170 fps on an integrated-GPU desktop; these are not equal-face comparisons.
The CVMP paper's ACM full text was inaccessible during this review; see the
[prior-art screen](docs/manymesh/siggraph-prior-art-screen-20261123.md) for
review scope. The remaining experiment question is narrow: does fitting a
triangle-mesh hierarchy to a specified final reconstruction operator improve
quality over using that same operator on unoptimized geometry, while retaining
legal cuts and boundaries? This is unproven and is not yet a novelty claim.
Production prior art already uses TAA to blend subpixel Nanite LOD changes,
and Unreal TSR accumulates coverage to stabilize thin geometry; the frozen
two-asset placement control does not test those systems. Any later method claim
must measure an optimization gain over the same actual reconstruction operator,
not over an unfiltered image alone. See the
[prior-art screen](docs/manymesh/siggraph-prior-art-screen-20261123.md).

## Gate 1: evaluate the frozen placement control

Use the frozen adapter built on NVIDIA's public
[nvdiffmodeling](https://github.com/NVlabs/nvdiffmodeling) source on two
hash-pinned, redistribution-cleared meshes. This is a constrained fixed-
topology control, not a reproduction of the paper: its training call disables
MSAA and uses 2x supersampling with nvdiffrast edge antialiasing. Hasselgren et
al. use MSAA for shape and appearance prefiltering; the paper does not state
that every simplification experiment uses MSAA. Freeze source
meshes, held-out views, lighting, renderer, face targets, AA conditions, and
metrics before scoring. Compare at identical final face counts against current
ManyMesh placement, QEM, and meshoptimizer. Render all arms against a common
reference, both without AA and with the same 4× MSAA. Report LDR-FLIP, PSNR,
SSIM, silhouette/coverage, sampled surface and normal error, topology failures,
preprocessing time, peak memory, and face count. Do not use CPU timing as a
substitute for the documented CUDA baseline.

The pinned training call renders at 2x resolution, enables nvdiffrast edge
antialiasing, disables its MSAA option, and box-averages to 128 x 128. Gate 1
is a differentiable placement baseline, not optimization through the final
hardware 4x MSAA or an upscaler. Gate 2 must separately fit and score against
the same final reconstruction operator before supporting that claim.

This experiment does not train a neural network; it optimizes mesh vertex
positions from image-loss gradients. CUDA is an implementation requirement
of this frozen adapter, not of the optimization method: the adapter uses
nvdiffrast, whose rasterization, interpolation, texturing, antialiasing, and
gradients are CUDA GPU operations. A CPU experiment is possible with a
different differentiable renderer (for example, PyTorch3D's CPU rasterizer
and backward pass), but it changes the renderer and therefore must have a
separate protocol and receipt. Keep it as an exploratory laptop route; do not
pool its fit timings with the frozen CUDA run or describe it as an exact
reproduction.

This two-asset reused-development screen tests the frozen configuration only;
its held-out views do not establish generalization across assets.

**Pass only** if the control produces repeatable improvement on reserved views
at equal face count without topology regressions. A pass justifies a new,
asset-held-out study. If it fails, close this configuration and do not advance
to a custom DAG optimizer; the result does not falsify differentiable mesh
fitting in general.

## Gate 2: test the cluster-DAG distinction

### Image-quality and model-count protocol

Do not treat any single metric as an industry-standard verdict. For static
renders, use LDR-FLIP as the perceptual-difference measure, with PSNR and SSIM
as conventional full-reference checks; report silhouette XOR and sampled
surface/normal distance as task-specific geometry diagnostics, and LPIPS as a
complementary learned feature metric. Pin each implementation, color space,
resolution, viewing condition, and reference. FLIP was designed and evaluated
for rendered-image differences ([paper](https://research.nvidia.com/sites/default/files/node/3260/FLIP_Paper.pdf));
LPIPS is a learned perceptual metric calibrated against human patch judgments
([CVPR 2018 paper](https://openaccess.thecvf.com/content_cvpr_2018/html/Zhang_The_Unreasonable_Effectiveness_CVPR_2018_paper.html)).
Neither metric alone proves human preference. For moving-camera sequences,
add the graphics-specific full-reference video metric [CGVQM](https://doi.org/10.1111/cgf.70221)
and report switch-local flicker/popping diagnostics. Both the isolated
13-asset dynamic-LOD screen ([report](tools/mmmetrics/CGVQM_DYNAMIC_LOD_SCREEN_20261122.md))
and the eight-model Filament TAA/DAG-cut screen are now scored. The latter is
still only a development-fixture quality screen: it has no equal-time AA
comparison, hardware renderer timing, or held-out assets. See its
[protocol and report](tools/mmtrain/FILAMENT_MULTI_ASSET_AA_SCREEN_20261127.md).

The existing 21-model, six-class screen already supplies a broad negative
control result, but it has been examined and cannot serve as an untouched
confirmation set. Any frozen method that clears development gates must be
evaluated on at least 20 independently licensed, category-balanced assets,
with all views of an asset kept together and uncertainty resampled by asset
or source family. Report per-model results as well as the grouped aggregate;
do not count camera views as independent models. The 30-model pool meets the
asset-count target. A superseding camera manifest now holds out a contiguous
spherical cap with a 15-degree angular guard band and two distance bands; use
that split for a future frozen method. The legacy rendering-source hash has
drifted, so pin the active scorer source and binary again before any scoring.
The pool remains reserved until a method passes its development gate. See the
[camera manifest](tools/mmtrain/POLYHAVEN_REGION_BLOCKED_VIEWS_20261128.md).

The closest optimizer control is not only nvdiffmodeling or an LTM-inspired
offline fit. Deliot et al. demonstrate per-pixel stochastic gradients in a
conventional in-engine rasterizer using ID/UV buffers and compute shaders
([full paper](https://arxiv.org/abs/2404.09758)). Include an equivalent
fixed-topology, same-renderer control when the required contributor IDs can be
obtained; otherwise document the precise implementation or API limitation
before results are scored. The cited paper does not evaluate MSAA or temporal
upscaling, so those remain conditions to test, not assumed novelty.

The frozen nvdiffmodeling two-asset comparator still requires CUDA and remains
unrun; this is a limitation of that implementation, not a general requirement
for image fitting or local validation. Separate non-CUDA experiments on Iris
Xe/D3D12 and CPU have been completed. A non-CUDA feasibility probe on Iris
Xe/D3D12 succeeded with a 4x
multisampled `r32float` ID attachment and compute-side per-sample reads; the
same backend rejected `r32uint` multisampling. Both the plain Deliot-style
optimizer and the active-normal projection control failed, so there is no
active Gate-1 pass. Do not retune these closed configurations on the reused
views; any replacement needs a distinct optimization mechanism under a new
frozen protocol. See
the [probe report and receipts](tools/mmtrain/MSAA_ID_BUFFER_FEASIBILITY_20261127.md),
[fit result](tools/mmtrain/DELIOT_MSAA_PER_PIXEL_FIT_DEV_20261127.md), and
[protocol](tools/mmtrain/DELIOT_MSAA_PER_PIXEL_FIT_DEV_PROTOCOL_20261127.md).

Only after a Gate-1 path passes, optimize geometry across topology-distinct DAG
levels for post-reconstruction image quality. First isolate vertex placement
with fixed topology, then compare boundary treatments that allow simplification
without cracks. Check parent/child consistency, legal mixed cuts, manifoldness,
UV/material seams, transition stability, and displacement bounds.

Before freezing the Gate-2 method, use one composite image-space objective:
post-reconstruction RGB and normal terms at multiple scales, a differentiable
coverage or contour-distance term, and explicit edge-length, Laplacian,
neighbor-normal, and displacement regularizers. Set weights on development
assets only, then freeze the complete procedure and report loss-term ablations.
The contour term is a hypothesis, not a presumed dominant signal: the 21-model
source-reference diagnostic found a 16.3% mean squared-error share inside the
silhouette-XOR mask after 4x MSAA. Keep topology fixed for the placement
comparison.

The fixed `lambda=1` contour-frequency QEM control has since been evaluated
on 18 additional-to-preflight Poly Haven assets at exact frozen face targets.
All 18 passed the topology and boundary checks, but mean contour-minus-QEM
LDR-FLIP worsened by 0.00002790 (95% source-family interval
[-0.00000915, +0.00007072]); it missed both the improvement margin and the
interval gate. Mean PSNR rose 0.079 dB with an interval crossing zero. Close
this heuristic configuration and do not score the confirmation pool. This is
development-only validation on assets used by an earlier baseline study; it
does not validate hardware MSAA or compare against meshoptimizer. See the
[result](tools/mmtrain/CONTOUR_PRIORITY_QEM_POLYHAVEN_18_VALIDATION_RESULT_20261128.md),
[protocol](tools/mmtrain/CONTOUR_PRIORITY_QEM_POLYHAVEN_18_VALIDATION_PROTOCOL_20261128.md),
and [all per-view metrics](tools/mmtrain/contour_priority_qem_polyhaven_18_validation_RESULT_20261128.json).

Partition view directions by contiguous spherical regions, with a guard band
between fitting and evaluation regions, and include multiple distance bands.
The currently frozen 30-model camera schedule separates sampled directions
but does not hold out whole regions of the view sphere; it cannot support that
generalization claim. Preserve its manifest and scoring rules, but freeze a
superseding camera manifest before any Gate-2 fitting or scoring.

Compare with QEM, meshoptimizer cluster LOD, the frozen fixed-topology
placement control, an LTM-style fixed-LOD render-guided deformation control,
and progressive-boundary cluster methods. Apply the same authored inputs,
training views, geometry budget, and final reconstruction operator to both
learned/optimized controls. Use both equal-face and equal-complete-frame-time
comparisons. Count optimization, loading, memory,
selection, rendering, AA, and upscaling costs. A differentiable surrogate must
predict outcomes under the actual non-differentiable render pipeline.
For the LTM-style control, optimize vertex offsets on a frozen single-level
mesh with per-view image loss, a source-normal target, Laplacian smoothness, and
adjacent-face normal consistency. Keep the authored appearance fixed so this
control tests geometry optimization rather than a scene-specific appearance
field. Use the candidate's frozen differentiable approximation of the final
reconstruction operator during optimization, then score with the actual
renderer. This is an LTM-inspired control, not a full LTM
reproduction. If the DAG candidate changes topology, add a fixed-budget
split-and-redecimate control before scoring; otherwise topology change and
hierarchy optimization remain confounded.
Also include smoothing-only and equal-magnitude random-displacement controls;
they test whether any gain comes from image guidance rather than generic
regularization or simply moving vertices. Keep all arms at the same face budget
and report displacement, added storage, offline fitting cost, peak memory, and
complete runtime cost separately.
If TAA or temporal upscaling is the target operator, include a moving-camera
history sequence and compare against that same operator without geometry
optimization; Binary Opacity Grids already reports moving-camera TAA versus
SSAA for thin-geometry meshes. Static-frame or jitter-only scoring cannot
support a temporal-reconstruction claim.

Use a fresh, licensed, category-balanced confirmation set with at least 20
assets from five or more declared categories. A 30-model Poly Haven set is now
frozen across 25 source-family groups and nine categories. The source meshes,
matched-face exports, cameras, renderer, reference, metrics, and project-
specific practical margins are hash-pinned in the
[confirmation protocol](tools/mmtrain/POLYHAVEN_CONFIRMATION_PROTOCOL_20261125.md)
and [manifest](tools/mmtrain/polyhaven_confirmation_protocol_20261125.json).
No image scoring has been run; scoring remains disabled until the method
configuration passes Gate 1 and is frozen. Views from each asset stay in one
partition, and paired uncertainty is grouped by source family, not frame. The
candidate-pool selection history is in the
[pool report](tools/mmtrain/POLYHAVEN_CONFIRMATION_POOL_20261125.md) and
[original pool manifest](tools/mmtrain/polyhaven_confirmation_pool_20261125.json).

## Current blockers and stop conditions

BarramundiFish and Corset are frozen for input feasibility at the 50% request,
with 1,932 and 9,162 triangles per comparison arm. All three controls and the
full-source references have audited OBJ exports. The 30% grid supplied no
qualifying sets. [Matched inputs](tools/mmtrain/MATCHED_APPEARANCE_INPUTS_20261124.md)
The reserved-view scorer passed an identity check on a separate development
asset in native sampling and hardware 4× MSAA. The training inputs and camera
schedule are frozen for the [placement-only CUDA control](tools/mmtrain/appearance_cuda_protocol_20261124.json).
Both inputs passed CPU preparation. The NVIDIA extension and full fit still
need a CUDA-capable host. These two assets screen this configuration only. A
[Earlier Poly Haven preflight](tools/mmtrain/POLYHAVEN_CANDIDATE_TOPOLOGY_20261124.md)
adds twelve source topology passes across five categories; three pass the
exact-face check at the 50% request. A subsequent catalog-only expansion
reserved 30 eligible models across nine categories. The final confirmation
split and quality-scoring protocol are now frozen, but scoring remains gated on
a frozen method configuration. Details are in the
[expanded-pool report](tools/mmtrain/POLYHAVEN_CONFIRMATION_POOL_20261125.md)
and [confirmation protocol](tools/mmtrain/POLYHAVEN_CONFIRMATION_PROTOCOL_20261125.md).

A fresh `--prepare-only` repeat on 2026-11-25 reproduced both frozen per-asset
protocol files byte-for-byte and verified their input, script, scorer, and
upstream source hashes. It ran under the base Python environment (NumPy 2.5.4,
SciPy 1.15.3), which emitted SciPy's NumPy-version warning; rerun in the pinned
isolated environment for fitting. No CUDA rendering or quality scoring was
performed. See the [repeat receipt](tools/mmtrain/appearance_cuda_preflight_repeat_20261125.json).

DEODR was checked as a possible CPU-only fitting backend. The public source
could not be fetched and Cython is absent. A later host inventory found a
Microsoft-signed MSVC compiler outside `PATH`, but no extension build or
compatibility test has run. No CPU fit or image scoring was run. This closes
only that local fallback for now, not the frozen CUDA experiment. See the
[CPU-backend preflight](tools/mmtrain/DEODR_CPU_BACKEND_PREFLIGHT_20261125.md).

A second CPU-backend probe found ignored local builds of Mitsuba 3.9.0 and
Dr.Jit 1.4.0. On this Windows host, Mitsuba's native extension is blocked by
Code Integrity; no local render or fit ran. Separately, the Ubuntu hosted
runner completed a Mitsuba `llvm_ad_rgb` projective-silhouette fit on two reused
assets. Its held-out-view image results were mixed and it is not an equivalent
run of the frozen placement protocol. See the [local preflight](tools/mmtrain/MITSUBA_CPU_BACKEND_PREFLIGHT_20261125.md)
and [CPU fit report](tools/mmtrain/PROJECTIVE_SILHOUETTE_CPU_20261124.md).

A separate CPU full-RGB fitting screen is now frozen to test the ordinary-CPU
route without re-labeling silhouette-only evidence. It uses the same two reused
Khronos development assets, fixed topology and exact-face meshoptimizer
initialization, neutral-material direct illumination, 16 fitting views and 24
reserved views. Per-asset advancement requires lower reserved-view mean
LDR-FLIP, no more than 0.10 dB pooled PSNR loss, no more than 0.001 mean SSIM
loss, and valid topology and boundaries. This is only a renderer/optimizer
feasibility screen; even a pass requires a new licensed asset-held-out study.
The [frozen protocol](tools/mmtrain/PROJECTIVE_RGB_CPU_PROTOCOL_20261125.md)
and [Ubuntu workflow](.github/workflows/manymesh-projective-rgb-cpu.yml) are
published. The first two runs failed before rendering because the new script
imported a broken dependency chain from a prior contour experiment; no image
results were produced. The isolated-helper fix completed both assets and
uploaded raw artifacts in [run 45639236184](https://github.com/new-tonAA/ManyMesh/actions/runs/45639236184).
Both artifacts passed the independent source/hash, camera-split, metric,
geometry, boundary, displacement, and frozen-decision verifier. A local D-drive
WSL2 rerun also passed the original meshoptimizer-initializer gate on both
assets, but the exact-face QEM control was mixed: QEM beat the fitted mesh on
the candle holder, while the fit beat QEM on the shoe. The QEM-initialized fit
then lost to the same-face meshoptimizer-initialized fit on the shoe by 5.4214
dB PSNR, 0.001038 SSIM, and 0.001950 LDR-FLIP, failing the stronger-baseline
gate. Close both CPU RGB-fit initializations under these procedures and keep
the reserved 30-model pool unscored. These two reused assets establish local
feasibility only, not asset generalization or a method claim. The CUDA-specific
nvdiffmodeling placement control remains a separate optional comparator; it is
not required to validate these local negative results.
See the [frozen CPU RGB protocol and execution history](tools/mmtrain/PROJECTIVE_RGB_CPU_PROTOCOL_20261125.md),
[QEM development control](tools/mmtrain/PROJECTIVE_RGB_CPU_QEM_CONTROL_DEV_20261126.md),
and [QEM-initialized four-arm result](tools/mmtrain/PROJECTIVE_RGB_QEM_INITIALIZED_FIT_DEV_20261127.md).

Stop if the matched-face baseline loses, if a result depends on tuned views or
assets, if the surrogate fails to rank real-pipeline results, if boundary or
topology checks fail, or if total cost removes the quality gain. A mobile claim
requires a physical phone; a preference claim requires a user study. A benchmark
or silhouette analysis alone is not a SIGGRAPH main-track method contribution.

## Existing evidence

- [13-asset silhouette-fusion report](tools/mmtrain/SILHOUETTE_GUIDE_FUSION_20261122.md)
- [Repeat receipt](tools/mmtrain/silhouette_guide_fusion_720p_repeat_20261123.json)
- [Moving-camera desktop screen](tools/mmtrain/DYNAMIC_INSTANCE_LOD_MOVING_20261123.md)
