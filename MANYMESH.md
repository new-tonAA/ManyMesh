# ManyMesh Research Status

**Footprint distance LOD + tiny SR policy and third-asset check (2026-12-24).**
Three exposed assets confirm footprint scaling: median `A_px/F_min` is `1.12`
px^2 on torus, `0.113` on Monkey (range 0.056-0.127), and `2.87` on
rounded_cube (range 1.14-6.13). Far/near face ratios are `0.50`, `0.125`, and
`0.339`; rounded_cube's near end is non-monotone (`150` at scale 0.75 vs `112`
at 1.0) due to discrete budgets and 1-spp aliasing. The policy should calibrate
a reference budget `F_ref` per asset and scale with projected area, not assume
a universal footprint constant. High-res torus tiny SR still leads bicubic/FSR1
(`+1.99/+3.21 dB` source; `+2.18/+3.33 dB` at 288 faces) but remains `1.36 dB`
below native and fails cross-asset on Monkey. See the
[policy](tools/mmtrain/FOOTPRINT_ADAPTIVE_DISTANCE_SR_POLICY_20261224.md),
[rounded_cube result](tools/mmtrain/FOOTPRINT_ADAPTIVE_DISTANCE_SR_ROUNDED_CUBE_RESULT_20261224.md),
and [high-res result](tools/mmtrain/FOOTPRINT_ADAPTIVE_DISTANCE_SR_HIGHRES_RESULT_20261224.md).

**Higher-resolution near-field tiny SR on torus (2026-12-24).** On exposed
torus with smooth CPU rendering (`32x32 -> 64x64`, 16 directions, 12 train / 4
val), a 3,060-parameter locally trained 2x SR network gains `+1.993 dB` over
bicubic and `+3.208 dB` over the repository FSR1 CPU transcription on pure
source (`30.108` vs `28.115` vs `26.899 dB`; SSIM `0.9789`, XOR `0.0134`). At
288 QEM faces it gains `+2.183` / `+3.326 dB` over bicubic / FSR1
(`29.705` vs `31.064 dB` native), and at 72 faces `+0.191` / `+0.815 dB`.
CPU inference is `0.82 ms` for `32->64` and `8.86 ms` for 360p on 4 threads
(FSR1 CPU transcription `201 ms` at 360p); training `12.77 s`. Still single
exposed torus, no material/GPU/mobile evidence. See the
[result](tools/mmtrain/FOOTPRINT_ADAPTIVE_DISTANCE_SR_HIGHRES_RESULT_20261224.md).

**Footprint distance LOD + tiny SR second-asset Monkey check (2026-12-24).**
On exposed Monkey (15,744 faces, meshopt LockBorder ladder), fixed 32x32 output
and frame scales `0.25/0.5/0.75/1.0` give projected areas
`27.5/111.4/249.4/443.9 px^2` and minimum budgets `492/984/1968/3936` under
`PSNR>=30 dB` and relative XOR `<=5%`; mean face footprints at threshold are
`0.056/0.113/0.127/0.113 px^2`, validating the footprint scaling on a second
asset. A locally trained 3,060-parameter Monkey 2x SR model gains `+0.835 dB`
on source and `+0.775 dB` at 3,936 faces (16x16->32x32, 7.5 s CPU training,
`9.71 ms` per 360p frame on 4 CPU threads), but the torus-trained model
transfers negatively (`-0.40` to `-0.82 dB`) and low-res SR remains below
native (`20.14` vs `32.69 dB` at 3,936). See the
[Monkey result](tools/mmtrain/FOOTPRINT_ADAPTIVE_DISTANCE_SR_MONKEY_RESULT_20261224.md).

**Footprint-adaptive distance LOD + tiny learned SR prototype (2026-12-24).**
User-directed CPU prototype on exposed torus: at fixed 48x48 output, frame
scale 0.25 (55.8 projected px) meets `PSNR >= 30 dB` and relative XOR `<= 5%`
at 288 QEM faces (mean face footprint 0.19 px^2), while near scale 1.0
(861.2 px) needs 576 faces (far/near ratio 0.50). A locally trained 3,060
parameter 2x residual PixelShuffle SR network improves held-out-view bicubic
upscaling by `+0.40` to `+1.85 dB`; CPU inference is 8.79 ms per
320x180->640x360 frame on 4 threads (5.56 ms / 14 threads), pure source 2x SR
`+1.339 dB` (XOR 11.26% -> 3.45%). Prototype gates `footprintOk/srOk/jointOk`
pass, but there is one exposed fixture, smooth CPU proxy shading, no material,
second asset, or hardware/mobile evidence. See the
[candidate card](tools/mmtrain/FOOTPRINT_ADAPTIVE_DISTANCE_SR_CANDIDATE_CARD_20261224.md)
and [result](tools/mmtrain/FOOTPRINT_ADAPTIVE_DISTANCE_SR_RESULT_20261224.md).

**Surface-constrained exchange repair closure (2026-12-24).** On exposed torus
stage 0-12 view 0 (936 faces), the archived exchange selection had SSE 133,539
vs stock 372,514 but continuous distance 0.000856 vs 0.000550 and normal
0.997257 vs 0.999563. L-BFGS-B on the 31 free added-patch vertices (4
iterations, 5,265 evaluations, 108 s) reduced the combined objective 7.833 ->
7.375, but distance worsened to 0.001088 and normal reached only 0.997641;
image SSE was 130,367 and topology passed. Closed local free-vertex repair at
this configuration. See the [result](tools/mmtrain/SURFACE_CONSTRAINED_EXCHANGE_REPAIR_RESULT_20261224.md).

**Raster-quad-cost simplification prototype (2026-12-24).** The exact
Steiner/Crofton expected-quad formula `E[quads] = 1 + A/(2q^2) + P/(2q)`
(view/roll average) and the isoperimetric bound `E_total >= sqrt(3 sqrt(3) F S)`
were verified numerically (2D max error `0.0189`; 3D Monte Carlo error `0.0030`
against SE `0.0041`). On exposed torus 1,152 -> 768, QEM already has
`edgeGap 1.0844`; RQC (`lambda 0.25`) reached `1.0315` and reduced projected
quads by `3.30%` vs QEM / `4.65%` vs meshopt, but lost `1.751 dB` PSNR with
XOR/normal regression. Tangential relaxation reduced quads `3.47%` but lost
`10.410 dB`; the Dirichlet control shrank the surface (PSNR `10.99 dB`). Closed
without tuning; formula retained as an analytic note. See the
[candidate card](tools/mmtrain/RASTER_QUAD_COST_SIMPLIFICATION_CANDIDATE_CARD_20261224.md)
and [result](tools/mmtrain/RASTER_QUAD_COST_SIMPLIFICATION_RESULT_20261224.md).

**Equal-budget zero-sum cycle exchange preflight (2026-12-24).** On exposed
torus (`1,152 -> 768` faces), 12 deterministic meshopt v1.3 input permutations
gave distinct exact-768 meshes (345-415 changed faces), but only 2/12 pairs
decomposed without sector-rim failures or >128-face peaks under `valid_group`
(2 individual groups sector-rescued; 10/12 pairs remained ineligible). Across
11 valid zero-saving groups and 306 zero-sum pairs,
all 40 tested smallest swaps were legal; only 2 were continuous-surface
non-inferior. Static 8-view pooled SSE changes were `+0.033%` and `-0.009%`
(the latter with per-view regressions up to `+1.43%`); the per-view oracle was
only `-0.23%` pooled SSE (4/8 views). EBCE fails its structural and image gates
and is closed without tuning. See the
[candidate card](tools/mmtrain/EQUAL_BUDGET_CYCLE_EXCHANGE_CANDIDATE_CARD_20261224.md)
and [result](tools/mmtrain/EQUAL_BUDGET_CYCLE_EXCHANGE_RESULT_20261224.md).

**Mechanism search delta after the 12-24 closures (2026-12-24).** A bounded
2026 literature scan (VoroDuce volumetric Voronoi collapse, Intrinsic Meshing,
Structural MAT, microgeometry voxel LoD) and a mechanism-level duplicate
preflight closed the considered seam-lock-minimizing construction,
Jacobian/surface-projected patch re-placement, certified-Hausdorff, and
intrinsic/CVT remeshing directions without opening a candidate. Two open
problems remain: geometry-feasible exchange patch generation and crack-free
cuts without source-position locking. No implementation or evaluation was
run. See the [mechanism search delta](docs/manymesh/MECHANISM_SEARCH_DELTA_20261224.md).

**Refinable Seam Spline Complex high-resolution torus screen (2026-12-24).**
Algebraic and synthetic two-patch prototypes passed; on an analytic 48×48
torus (`4,608 -> 3,072` faces), exact-budget seam levels `12/24/48` passed
closed-torus topology/Euler/source-seam checks, but the quality tradeoff
failed. Relative to locked seam `48` (`33.75 dB`), seam `24` gained only
`+0.176 dB` with normal-consistency regression, and seam `12` lost `1.61 dB`;
global QEM was `34.13 dB`. Closed without post-hoc tuning. See the
[candidate card](tools/mmtrain/REFINABLE_SEAM_SPLINE_COMPLEX_CANDIDATE_CARD_20261224.md)
and [algebraic result](tools/mmtrain/REFINABLE_SEAM_SPLINE_COMPLEX_RESULT_20261224.md)
and [fan mesh result](tools/mmtrain/REFINABLE_SEAM_SPLINE_COMPLEX_MESH_RESULT_20261224.md)
and [interior mesh result](tools/mmtrain/REFINABLE_SEAM_SPLINE_COMPLEX_INTERIOR_MESH_RESULT_20261224.md)
and [real-torus result](tools/mmtrain/REFINABLE_SEAM_SPLINE_COMPLEX_REAL_TORUS_RESULT_20261224.md)
and [high-res torus result](tools/mmtrain/REFINABLE_SEAM_SPLINE_COMPLEX_HIGH_RES_TORUS_RESULT_20261224.md).

**Area-Preserving Quadric Simplification screen (2026-12-24).** On exposed
closed torus 1,152 to 768 faces, exact local area-preserving SQP/KKT placement
matched the source surface area to `2.20e-10` relative error and improved
silhouette XOR, but lost `0.140 dB` PSNR, increased MSE by `3.27%`, and
regressed surface/normal metrics. Closed without post-hoc tuning. See the
[candidate card](tools/mmtrain/AREA_PRESERVING_QUADRIC_SIMPLIFICATION_CANDIDATE_CARD_20261224.md)
and [result](tools/mmtrain/AREA_PRESERVING_QUADRIC_SIMPLIFICATION_RESULT_20261224.md).

**Volume-Preserving Quadric Simplification screen (2026-12-24).** On exposed
closed torus 1,152 to 768 faces, exact local signed-volume-constrained QEM
preserved volume to `1.89e-16` relative error and gave a small image/XOR gain,
but missed the +0.5 dB / 10% MSE quality gate (`+0.042 dB`, `0.96%`) and slightly
regressed normal consistency and maximum sampled distance. Closed without
post-hoc tuning. See the
[candidate card](tools/mmtrain/VOLUME_PRESERVING_QUADRIC_SIMPLIFICATION_CANDIDATE_CARD_20261224.md)
and [result](tools/mmtrain/VOLUME_PRESERVING_QUADRIC_SIMPLIFICATION_RESULT_20261224.md).

**Osculating Patch Simplification screen (2026-12-24).** On exposed torus
1,152 to 768 faces, a second-order quadratic-patch collapse energy (which
reduces exactly to plane QEM on planar input) passed topology/orientation/fold
and time gates but lost 7.06 dB PSNR versus `ProgressiveQEM`, increased image
MSE by 407.8%, and regressed silhouette XOR, surface distance, and normal
agreement. Closed without post-hoc tuning. See the
[candidate card](tools/mmtrain/OSCULATING_PATCH_SIMPLIFICATION_CANDIDATE_CARD_20261224.md)
and [result](tools/mmtrain/OSCULATING_PATCH_SIMPLIFICATION_RESULT_20261224.md).

**Normal-Cycle Local Simplification screen (2026-12-24).** On exposed torus
1,152 to 768 faces, full face-edge-vertex normal-cycle atom energy matched the
exact face count and passed topology/orientation/fold guards, but lost 2.16 dB
PSNR versus `ProgressiveQEM`, increased image MSE by 64.3%, and regressed
silhouette XOR, surface distance, and normal agreement. Closed without
post-hoc kernel or placement tuning. See the
[candidate card](tools/mmtrain/NORMAL_CYCLE_LOCAL_SIMPLIFICATION_CANDIDATE_CARD_20261224.md)
and [result](tools/mmtrain/NORMAL_CYCLE_LOCAL_SIMPLIFICATION_RESULT_20261224.md).

**Normal-Cycle Assignment Placement screen (2026-12-24).** On exposed torus
1,152 to 768 faces, fixed-topology NCAP (two iterations of hard face-atom
nearest assignment plus quadratic centroid/normal-plane placement) lost
5.01 dB PSNR versus `ProgressiveQEM`, increased image MSE by 217.1%, and
regressed silhouette XOR, surface distance, and normal agreement. Legal
topology and zero folds did not pass the image/surface gate. Closed without
post-hoc weight or iteration tuning. See the
[candidate card](tools/mmtrain/NORMAL_CYCLE_ASSIGNMENT_PLACEMENT_CANDIDATE_CARD_20261224.md)
and [result](tools/mmtrain/NORMAL_CYCLE_ASSIGNMENT_PLACEMENT_RESULT_20261224.md).

**Cut-Factorized Quadric LOD screen (2026-12-24).** The node-level boundary
Schur-complement/interior-response identity was verified to machine precision
on the exposed Monkey 7,872-face cut (seam vs direct relative position error
`<= 1.46e-15`), but no tested coarse shape-regularization setting met the
pre-registered guard and quality gate together: weak regularization produced
folded faces and normal regression, while strong regularization made seam
relaxation lose to interior-only optimization. CF-QL is closed on this
fixed-correspondence proxy; do not tune it further. See the
[candidate card](tools/mmtrain/CUT_FACTORIZED_QUADRIC_LOD_CANDIDATE_CARD_20261224.md)
and [result](tools/mmtrain/CUT_FACTORIZED_QUADRIC_LOD_RESULT_20261224.md).

**View-Sphere Image-L2 Exchange screen (2026-12-24).** A 32-direction
orthographic flat-shaded patch-image energy over the frozen Monkey trace
ranked exchange groups with mean Spearman 0.4255 (D 0.2114, XYZ 0.2712) and
beat both baselines on 5/5 budgets. Its exact-budget selection/scoring
prototype had large image gains (-67.1%/-34.4%/-12.8% SSE on three budgets)
but passed only 1/5 full budgets because of sampled surface/normal/silhouette
margins; selection not advanced. See the
[candidate card](tools/mmtrain/VIEW_SPHERE_IMAGE_L2_EXCHANGE_CANDIDATE_CARD_20261224.md)
and [result](tools/mmtrain/VIEW_SPHERE_IMAGE_L2_EXCHANGE_RESULT_20261224.md).

**VSIE second-asset replication (2026-12-24).** On exposed torus and
rounded_cube endpoint stages, VSIE mean Spearman was 0.4387 and it beat both
D and N on only 3/5 stages (18-group rounded_cube 6-7 was -0.3934), failing
the fixed 4/5 replication criterion. The general VSIE metric lead is closed;
do not tune directions/grid/weights. See the
[result](tools/mmtrain/VIEW_SPHERE_IMAGE_L2_EXCHANGE_RESULT_20261224.md).

**VSIE local-priority prototype (2026-12-24).** On the exposed torus fixture
(1,152 to 768 faces), a VSIE-ranked edge-collapse priority lost to
`ProgressiveQEM`: PSNR 30.94 vs 31.92 dB, MSE increase 25.5%, worse
silhouette XOR and surface metrics, and 154 s vs 0.68 s. The tested local
configuration is closed; the exchange-metric rank lead remains but no method
is cleared. See the
[candidate card](tools/mmtrain/VSIE_LOCAL_SIMPLIFICATION_CANDIDATE_CARD_20261224.md)
and [result](tools/mmtrain/VSIE_LOCAL_SIMPLIFICATION_RESULT_20261224.md).

**Source-Aware VSIE local prototype (2026-12-24).** On exposed torus
1,152→768 faces, source-referenced VSIE local priority lost 19.53 dB PSNR,
increased MSE about 89.8x, and regressed silhouette/surface metrics versus QEM.
Closed without tuning. See the
[candidate card](tools/mmtrain/SOURCE_AWARE_VSIE_LOCAL_CANDIDATE_CARD_20261224.md)
and [result](tools/mmtrain/SOURCE_AWARE_VSIE_LOCAL_RESULT_20261224.md).

**Normal-Cycle OT Placement screen (2026-12-24).** On exposed torus
1,152→768 faces, fixed-topology NCOTP (three Sinkhorn barycenter + quadratic
placement iterations) lost 20.34 dB PSNR versus QEM, folded 75 faces, and
regressed silhouette/surface metrics. The corrected configuration is closed;
do not tune epsilon/regularization post hoc. See the
[candidate card](tools/mmtrain/NORMAL_CYCLE_OT_PLACEMENT_CANDIDATE_CARD_20261224.md)
and [result](tools/mmtrain/NORMAL_CYCLE_OT_PLACEMENT_RESULT_20261224.md).

**Normal-Cycle Varifold Transport rank screen (2026-12-24).** A face-atom
position-normal kernel discrepancy over all 1,709 groups of the frozen Monkey
exchange trace reached five-budget mean Spearman `0.3421` against the
archived eight-view diagonal SSE terms (gate `> 0.35`) and beat archived
`D` on 3/5 budgets (gate `>= 4/5`), although it led strongly at the
three coarser budgets (up to `0.3916`). The pre-registered face-atom NCVT
metric is closed; do not tune bandwidths or normalize post hoc. See the
[candidate card](tools/mmtrain/NORMAL_CYCLE_VARIFOLD_TRANSPORT_CANDIDATE_CARD_20261224.md)
and [result](tools/mmtrain/NORMAL_CYCLE_VARIFOLD_TRANSPORT_RESULT_20261224.md).

**Stock-verified exchange development test (2026-12-23).** On the eight
weld-audit-passing fresh PolyHaven assets (already exposed), a variant that
uses the offline same-face meshopt stock as a build-time surface reference and
keeps only candidates whose sampled surface statistics are no worse than stock
gives 36 of 86 eligible configurations with a feasible candidate (16 of 36
chosen configs pass the sampled gate). Even-ladder sampled passes rise from 7
to 9 across assets (Ottoman_01 and SchoolChair_01 1 -> 2), but no asset reaches
the five-of-seven threshold; the variant is closed as a rescue of the static
exchange line on this cohort. See the
[result](tools/mmtrain/ENDPOINT_FRESH_STOCK_VERIFIED_RESULT_20261223.md).

**Pre-registered fresh CC0 cohort result (2026-12-23).** A protocol frozen
before acquisition selected 12 fresh PolyHaven CC0 models (metadata-only rule
from 376 unexposed fresh models). Four failed extraction/weld/audit; eight
weld-and-audit-passing assets were scored with the frozen selector, even-level
seven-budget ladder and source-only max-sampled-normal span rule. **Zero of
eight assets pass** the sampled-binding gate (maximum GreenChair_01 3/7;
even-ladder passes equal the oracle even-level ceiling on every asset);
transfer clearance requires at least 4 of 8, so cleared = false. The static
exchange-knapsack candidate fails its pre-registered transfer gate on this
cohort; negative result recorded without rule modification. See the
[result](tools/mmtrain/FRESH_COHORT_RESULT_20261223.md) and
[protocol](tools/mmtrain/FRESH_COHORT_PROTOCOL_20261223.md).

**Endpoint exchange-knapsack close-out (2026-12-22).** Consolidates the day's
positive findings (rounded_cube even-ladder 7/7 sampled gate with source-only
span rule on an exposed fixture; Monkey 5/5 sampled; Lucy top stages 7/8 and
6/8 views; max-sampled-normal span rule matching oracle on 4/5 assets; sector
and positive-only group rules; theory note), negative results and closed
hypotheses (22-asset welded cohort 76/95 eligible budgets, 8 sampled / 17
continuous / 6 both passes, max 2 per asset; selector variants and resolution/
linearization explanations closed; metric disagreement), and the proposed
pre-registered gate on a fresh licensed cohort that would clear or close the
candidate. Candidate not cleared. See the
[close-out](tools/mmtrain/ENDPOINT_CLOSEOUT_20261222.md).

**Repo-fixture bracket scan and source-only span rules (2026-12-22).** Across
five assets (croissant, sweet_potato, crowbar_01, rounded_cube, torus), oracle
sampled-pass target ceilings are 6, 2, 3, 8 and 3 of 15 targets; the source-only
max-sampled-normal span rule recovers the oracle count on 4/5 assets
(rounded_cube 8/8, torus 3/3, crowbar 3/3, sweet_potato 2/2; croissant 4/6). On
a natural even-level seven-budget ladder rounded_cube passes the sampled gate
7/7 (continuous 2/7), but croissant 1/7, sweet_potato 2/7, crowbar 2/7 and
torus 0/7. Exposed-fixture positive result, not a transfer pass; candidate not
cleared. See the
[result](tools/mmtrain/ENDPOINT_REPO_BRACKET_FEATURES_RESULT_20261222.md).

**Exchange-lattice theory note (2026-12-22).** States and proves the rim-parity
lemma (even group savings), the cycle-space characterization of
boundary-preserving changes (forced components via shared directed/unique
edges), sector-normalized disk legality and commuting exchange, exact-savings
reachability as a 0-1 knapsack, and its relation to the seam-lock Euler
identity, with the computational verification record (9,162 croissant groups
all even; all selected meshes audited; boulder positive-only reachability;
sector rescues; naive-merge rim invalidity). No method gate is claimed. See the
[theory note](tools/mmtrain/ENDPOINT_EXCHANGE_THEORY_20261222.md).

**Larger welded assets and positive-only exchange groups (2026-12-22).** Eight
new audit-eligible PolyHaven models above 8,000 faces were screened. Under the
v4 positive-only group rule (use positive raw sector-valid parts when target
saving is reachable; otherwise merge with rim validity), chinese_cabinet 2-4
passes both gates; ceramic_vase_02 2-4 passes continuous only; WoodenChair_01
(2 eligible stages) fails normals; namaqualand_boulder_04 (59,066 faces, four
eligible stages, 1,457-2,423 groups) passes no gate (pooled +1.3/+0.7/+0.1/
-3.6%, 3-6/8 wins); ceramic_vase_03 and strawberry_chocolate_cake have no
eligible stages. Even-savings parity verified on 9,162 croissant groups (0
exceptions). Candidate not cleared. See the
[result](tools/mmtrain/ENDPOINT_LARGER_WELDED_COHORT_RESULT_20261222.md).

**Raster resolution sensitivity on welded assets (2026-12-22).** At 96x96 on
croissant and sweet_potato (10 budgets), strict wins rise (32->36 and 28->32
of 40) and the +51.7% pooled regression disappears, but sampled budget-gate
passes stay 1/5 on both and continuous passes are 1/5 and 2/5 (versus 2/5 and
2/5 at 48x48); passing stages shift. Low 48x48 resolution is not the dominant
cause of welded-asset gate failures. Candidate not cleared. See the
[result](tools/mmtrain/ENDPOINT_WELDED_RESOLUTION_RESULT_20261222.md).

**Source-only span selection on three welded assets (2026-12-22).** Over
all span-2/4 bracket configs on croissant, sweet_potato and crowbar_01 (15
target levels each), oracle sampled-gate ceilings are 6, 2 and 3 targets
(11/45); the source-only rule "minimum continuous distance to source" picks
5, 2 and 2 of those (9/11 of oracle; span-2-only 8/11), with other source-only
criteria no better. Passing targets are sparse and depend on stock-relative
rendered outcomes, so no source-only ladder reaches four of five budgets. No
candidate cleared. See the
[result](tools/mmtrain/ENDPOINT_BRACKET_FEATURES_RESULT_20261222.md).

**Oracle stage/bracket ceiling scan on croissant (2026-12-22).** Across all
28 exchange-eligible snapshot pairs of span 2 or 4 grid steps on croissant
(17-level grid), the frozen selector passes the sampled budget gate at 6
distinct targets (1,866/1,804/1,680/1,370/1,308/1,246 faces) and the
continuous gate in 14/28 configs; the fixed Monkey path passes only 1/5. The
oracle ceiling exceeds 4/5, so transfer failure is partly stage/bracket
selection, not mechanism infeasibility; a source-only selection rule remains
open. Candidate not cleared. See the
[result](tools/mmtrain/ENDPOINT_BRACKET_CEILING_RESULT_20261222.md).

**Baseline-anchored directional rebalancing (2026-12-22).** Guiding the static
knapsack against same-face stock's per-direction rendered SSE on the 12
selection directions degrades scoring outcomes on three welded assets (15
budgets): wins 88 -> 74, pooled pass 11 -> 6, image pass 7 -> 5, sampled gate
3 -> 2, continuous gate 6 -> 2. Close the hypothesis. See the
[result](tools/mmtrain/ENDPOINT_ANCHOR_SELECTION_RESULT_20261222.md).

**Linear prediction audit and portfolio re-ranking (2026-12-22).** On
croissant and sweet_potato the additive rendered-SSE deltas preserve direction
rank (correlation 0.71-0.97) but overestimate pooled change by 1.30-1.64x. A
20-31 candidate exact-budget portfolio re-ranked by exact 12-direction SSE
gives no material scoring improvement over the frozen mean (10 budgets: wins
60 vs 57, sampled gate 2 vs 2, continuous gate 4 vs 5; two stages trade
passes). Linearization error is not the primary blocker. See the
[result](tools/mmtrain/ENDPOINT_LINEAR_PREDICTION_RERANK_RESULT_20261222.md).

**Larger welded organic assets under protocol gate (2026-12-22).**
yellow_onion (5,444 faces) has 2/5 eligible stages that fail (pooled SSE
+42.0%/+15.0%, sampled surface checks fail); long_life_food (4,712) has zero
eligible stages (snapshots 10-16 fail audit after pillow repair; remaining
stages sector-fail or exceed the 128 bound). With sector eligibility the
21-asset welded cohort reaches 76/95 eligible budgets, 608 cells, 368 strict
SSE wins (61%), and 8 sampled / 17 continuous / 6 both gate passes (max 2 per
asset; none reach 4/5). Candidate not cleared. See the
[result](tools/mmtrain/ENDPOINT_WELDED_LARGER_ORGANIC_RESULT_20261222.md).

**Direction reweighting scan on welded assets (2026-12-22).** Iteratively
upweighting poorly performing icosahedral directions in the static selector
reduces scoring-view wins from 88 to 71/70 of 120 and gate passes from 3/6
(sampled/continuous) to 2/2 and 1/2 on croissant, sweet_potato and crowbar_01
(15 budgets). The isotropic mean plus N(0.01) remains the better rule. See the
[result](tools/mmtrain/ENDPOINT_WELDED_VIEW_BALANCE_RESULT_20261222.md).

**Sector-normalized exchange eligibility on welded cohort (2026-12-22).**
Classifying 80 stage slots of 16 welded assets gives 51 clean, 10 valid only
under the endpoint protocol's sector-normalized rim equality (rescued), 15
sector-fail and 4 over the 128-face bound. Re-running the protocol gate with
sector eligibility adds 9 rescued stages (all chosen meshes pass strict
audits) and raises the 19-asset cohort to 74/95 eligible budgets, 592 cells,
361 strict SSE wins (61%), and budget-gate passes 8 sampled, 17 continuous,
6 both (max 2 per asset, chinese_screen_panels; none reach 4/5). The candidate
remains not cleared. See the
[result](tools/mmtrain/ENDPOINT_WELDED_COHORT_V2_RESULT_20261222.md).

**Expanded welded PolyHaven cohort under split-metric gate (2026-12-22).**
Nineteen welded CC0 assets (65 of 95 stage slots exchange-eligible; 520 view
cells) under the frozen static selector: 317 strict SSE wins (61%), but the
protocol budget gate passes 6/65 budgets sampled, 15/65 continuous and 5/65
both; no asset reaches 4/5 (max 1). Thirty stage slots are exchange-ineligible
(peaks >128 or non-disk patches), chinese_armchair has none, and one stage has
zero stock SSE at 48x48. The candidate remains not cleared. See the
[result](tools/mmtrain/ENDPOINT_WELDED_COHORT_PROTOCOL_RESULT_20261222.md).

**Exchange-knapsack line synthesis (2026-12-22).** A consolidated report
covers the snapshot ladder, pillow repair, forced exchange decomposition,
knapsack selectors (in-view linear, static ico12+N, relative penalties),
results across Monkey, torus, rounded_cube, Lucy, three welded PolyHaven
assets and ceramic_vase_01, feasibility sampling, bracket-width scan, runtime
account, prior-art boundary and a proposed pre-registered next gate (three
independently licensed assets, five budgets, frozen selector, binding sampled
surface statistic). No candidate is cleared. See the
[synthesis](tools/mmtrain/ENDPOINT_EXCHANGE_SYNTHESIS_20261222.md).

**Bracketing half-width scan on torus (2026-12-22).** Scanning five targets
(1,116-828 faces) x Delta in {18, 36, 72} gives 14 valid configurations of the
frozen static selector; only target 828 with Delta 72 (fine 900 -> coarse 756,
59 groups) passes the budget gate under both sampled and continuous surface
definitions (pooled SSE -35.3%, 8/8 wins). All Delta 18 configurations fail;
the other 13 fail mostly on wins/pooled SSE. Bracket width and target strongly
affect transfer; the single pass is post-hoc on an exposed asset, not a rule.
See the [result](tools/mmtrain/ENDPOINT_BRACKET_WIDTH_RESULT_20261222.md).

**Protocol budget-gate split-metric evaluation on welded assets (2026-12-22).**
Under the original budget-level gate with sampled and continuous surface
statistics recorded separately across croissant, sweet_potato and
carved_wooden_elephant (15 budgets): sampled-surface gate passes 2/15,
continuous-surface 6/15, both 2/15; no asset reaches 4/5 (per asset: 1/5 and
2/5, 1/5 and 2/5, 0/5 and 2/5). Per-view all checks: 18/120 sampled, 33/120
continuous, 14/120 both. The two surface definitions disagree on several
budgets; the candidate remains not cleared. See the
[result](tools/mmtrain/ENDPOINT_WELDED_PROTOCOL_GATE_RESULT_20261222.md).

**Normal-penalty weight scan on welded PolyHaven assets (2026-12-22).**
Scanning lambda_N in {0.01, 0.03, 0.1, 0.3} across 120 welded-asset cells gives
all-check totals 14, 14, 7, 9 (distance 56/56/40/40, normal 72/72/64/64,
strict SSE 86/87/87/92). Heavier normal regularization does not raise joint
passes; the frozen 0.01 is already best or tied. Close the weight-scan
hypothesis. See the
[result](tools/mmtrain/ENDPOINT_WELDED_WEIGHTS_RESULT_20261222.md).

**Frozen static selector on welded PolyHaven assets (2026-12-22).** After
exact-position welding, croissant (1,990 faces), sweet_potato (2,042) and
carved_wooden_elephant (2,752; three pillows) gave 120 eligible cells with the
frozen ico12 + N(0.01) rule: 86 strict SSE wins, 72 at <=95% SSE, SSIM 75, FLIP
84, XOR 90, surface distance 56, normal 72 and 14 all-check cells (croissant
2-4 and sweet_potato 4-8 pass 5/8 all-check views each);
ceramic_vase_01 (10,296 faces) has no eligible exchange stage (peaks 208-421,
failed disks 1-5). Transfer remains partial and asset/stage dependent; no
candidate cleared. See the
[result](tools/mmtrain/ENDPOINT_WELDED_POLYHAVEN_RESULT_20261222.md).

**Frozen static selector on independent Lucy stages (2026-12-22).** On the
independent Stanford Lucy model (33,446 faces, closed), the frozen ico12 +
N(0.01) rule with pillow repair and merge gives 27/40 strict SSE wins, 23/40
at <=95% SSE, and 14/40 all-check cells across five valid stages (indices
1-3-5-8-10-12). The two highest-budget stages transfer: targets 31,358
(93.8% of source) and 29,270 (87.5%) faces pass all six checks on 7/8 and 6/8
views with 8/8 and 7/8 strict SSE wins under both surface definitions; lower
targets (79.7%, 71.9%, 65.7%) drop to 1, 0, 0 all-check views. Partial
transfer to a new larger asset; no candidate cleared. See the
[result](tools/mmtrain/ENDPOINT_LUCY_RESULT_20261222.md).

**Dense Fibonacci-direction transfer probe (2026-12-22).** Replacing 12
icosahedral directions by 48 Fibonacci-sphere directions (excluding directions
within 2 degrees of the scoring diagonals), same frozen normal penalty and
Monkey-pattern stages, gives 64 eligible cells with 47 strict SSE wins, 44 at
<=95% SSE, 48 distance, 40 normal and 14 all-check cells (vs 48/45/40/24/16);
torus surface passes rise but torus 4-8 wins only 1/8 SSE views and
rounded_cube 4-8 fails continuous distance. Transfer remains partial; no
candidate cleared. See the
[result](tools/mmtrain/ENDPOINT_STATIC_FIBONACCI_TRANSFER_RESULT_20261222.md).

**Monkey-pattern stage transfer probe (2026-12-22).** On stage paths matched to
the Monkey construction (grid indices 0-2-4-8-11-15), the frozen static ico12
+ N(0.01) rule gives 48/64 strict SSE wins, 45/64 at <=95% SSE and 16/64
all-check cells across torus and rounded_cube (rounded_cube 4-8 and 8-11 pass
7/8 all-check views each; torus stages and rounded_cube 0-2 pass 0-2/8;
rounded_cube 2-4 and 11-15 are exchange-ineligible). Transfer is partial on two
middle stages and absent overall; no candidate is cleared. See the
[result](tools/mmtrain/ENDPOINT_STATIC_MULTIVIEW_TRANSFER_PATTERN_RESULT_20261222.md).

**Second-asset surface feasibility sampling (2026-12-22).** Over 250 random
exact-savings subsets per stage, joint continuous-surface feasibility against
the stock snapshot is 0/250 on torus 0-12, 1/250 on torus 12-16 and
rounded_cube 6-7, 10/250 on rounded_cube 0-6 and 15/250 on rounded_cube 7-16;
only rounded_cube 6-7 had a sampled feasible subset with image gain (-11.7%
SSE, 7/8 wins). The transfer failure is dominated by exchange-lattice surface
feasibility relative to stock, not only selector quality. No candidate cleared.
See the
[feasibility result](tools/mmtrain/ENDPOINT_SECOND_ASSET_FEASIBILITY_RESULT_20261222.md).

**Exchange-knapsack candidate card (2026-12-22).** The strongest current
mechanism (commuting-exchange decomposition + exact-savings knapsack) is
recorded as a candidate card with state/operation, invariants, prior-art
boundary (Hoppe 1997, Lindstrom-Turk 2000, Lambert 2018), baselines and a
falsification gate. The static ico12 + N(0.01) rule passes the original frozen
gate under the binding sampled surface tests on 5/5 Monkey budgets but not the
post-hoc continuous diagnostic (3/5), and fails transfer (0/40 all-check cells
on torus and rounded_cube); not cleared. See the
[card](tools/mmtrain/EXCHANGE_KNAPSACK_CANDIDATE_CARD_20261222.md).

**Frozen static multi-view rule on torus and rounded_cube (2026-12-22).** The
static ico12 + N(0.01) rule applied unchanged to the five second-asset stages
wins strict SSE in 21/40 cells, meets the 5% pooled-SSE margin in 18/40, and
passes all six per-cell checks in 0/40 (distance 8/40, normal 16/40); torus
0-12 loses on all eight views. The Monkey 5/5 sampled-gate pass is
fixture-specific; the static exchange selector has no demonstrated
generalization. See the
[transfer result](tools/mmtrain/ENDPOINT_STATIC_MULTIVIEW_TRANSFER_RESULT_20261222.md).

**Static multi-view exact-budget selection (2026-12-22).** Scoring each
independent exchange by rendered error averaged over 12 fixed icosahedral
directions (disjoint from the eight scoring diagonals) plus a small
stage-relative normal penalty (`N` 0.01 or `D+N` 0.02) passes the original
frozen sampled-surface transfer gate on 5/5 budgets on Monkey (pooled oblique
SSE -10.3% to -77.7%, 6-8 view wins, exact faces and boundary audit), but
passes the stricter continuous-surface diagnostic on 3/5 (continuous normal
fails narrowly at 15,252 and 9,348 faces). The weights were inspected on this
fixture; fixed-view rendered scoring is close to Lindstrom-Turk; no held-out,
hardware or novelty claim. See the
[result](tools/mmtrain/ENDPOINT_STATIC_MULTIVIEW_SELECTION_RESULT_20261222.md).

**Static regularized exchange selection (2026-12-31).** Scanning the
view-independent cost `D/Dmin + beta*(N/Nmin)` over beta 0-0.08 on the frozen
exchange decomposition passes at best three of five budgets under continuous
surface checks (beta 0.01-0.06: 15,252, 14,268, 11,316 faces) and at most one
under the original sampled checks; the 12,792-face budget fails SSE/wins for
every beta. Close this fixed-beta static form; no candidate cleared. See the
[result](tools/mmtrain/ENDPOINT_STATIC_REGULARIZED_RESULT_20261231.md).

**View-dependent exchange selection prior-art review (2026-12-31).** Source
checks confirm Hoppe 1997 (screen-space geometric error, frame-rate
regulation, progressive-mesh selective refinement) and Lindstrom-Turk 2000
(static greedy edge-collapse sequence with RMS rendered-luminance cost over 20
fixed views); Lambert et al. 2018 source access remained blocked. Only the
exact-budget knapsack over a commuting exchange decomposition remains
provisionally distinct, and the large gain is confined to the 50-100% face
regime. No candidate is opened or cleared. See the
[review](docs/manymesh/VIEW_DEPENDENT_EXCHANGE_SELECTION_PRIOR_ART_REVIEW_20261231.md).

**Coarse-budget Monkey endpoint stages after pillow repair (2026-12-31).**
Removing the reversed-orientation duplicate-face pillow in 43 of 132
meshoptimizer snapshots makes the whole Monkey grid from 7,872 to 3,942 faces
valid (132/132 audited, 131/131 consecutive transitions eligible). On six
clean coarse stage pairs (7,240-4,332 fine faces, 48 cells) the in-view
exact-budget selection still beats repaired same-face stock on strict SSE in
41/48 cells (plain linear) and 37/48 (relative penalty), but mean SSE change
is only -1.05% to -3.46% and -0.88% to -2.46% by stage and the <=95% SSE check
passes 7/48 and 4/48 cells (all checks 19/48 and 20/48). The large headroom of
the 50-100% grid does not carry into coarse LOD budgets. See the
[result](tools/mmtrain/ENDPOINT_COARSE_STAGE_RESULT_20261231.md).

**Lower-budget exchange-lattice probe (2026-12-31).** The commuting-exchange
decomposition extends to 25% faces on torus and rounded_cube (17 valid
snapshots each, 16/16 eligible transitions, max side 13/16) but on Monkey
stops at 7,362 faces (46.8% of source): meshoptimizer LockBorder snapshots at
7,332-5,952 faces fail the audit with duplicate faces and every bridge to
valid snapshots below has three non-disk patches. The in-view selection
evidence therefore covers only the upper budget half on the primary fixture.
See the [result](tools/mmtrain/ENDPOINT_LOWER_BUDGET_RESULT_20261231.md).
This blocker was later found to be a removable two-face pillow; see the
pillow-repair coarse-budget entry above.

**Relative-scaled geometric penalty for in-view selection (2026-12-31).** A
stage-relative rule `lin/max|lin| + 5*(D/Dmin) + 0.5*(N/Nmin)` reproduces the
Monkey regularization result without max-scale constants: 40/40 strict SSE
wins (39/40 at <=95%), continuous normal 40/40, distance 34/40, all checks
32/40 (8, 8, 7, 7, 2 by budget), mean SSE -44.4%. On torus and rounded_cube it
gives 0/40 all checks (distance 6, normal 20) and at rounded_cube 0-6 the
penalty overwhelms the linear terms (mean SSE +270.6%). Exploratory only; no
candidate cleared. See the
[result](tools/mmtrain/ENDPOINT_RELATIVE_PENALTY_RESULT_20261231.md).

**Relative geometric-cost cap for in-view selection (2026-12-31).** A
scale-free cap `G <= (1+eps) G_min` on `G = Dsum/Dmin + Nsum/Nmin` is feasible
in 40/40 Monkey cells for eps 0.05-0.4 and keeps 38-40/40 strict SSE wins, but
continuous normal passes 39-40/40 while continuous distance passes only
16-17/40 (all checks 16/40). The individual D and N minima are not jointly
attainable (`G_min` 2.39-2.86). On the two small assets the minimum-D subset
passes continuous distance in only 2/5 stages and normal in 2/5 (both on
rounded_cube 7-16 only), a lattice-feasibility limit relative to stock. See the
[result](tools/mmtrain/ENDPOINT_RELATIVE_CAP_RESULT_20261231.md).

**Geometry-regularized view-dependent endpoint selection (2026-12-31).** An
exploratory grid adding normalized D/N penalties to the in-view selection cost
reached 33/40 cells passing all six image and continuous-surface checks on
Monkey at D=0.5, N=0.25 (8/8 at 15,252, 14,268 and 12,792 faces; 7/8 at
11,316; 2/8 at 9,348), with 39/40 strict SSE wins and mean SSE change -44.9%.
The fixed weights do not transfer to torus and rounded_cube: there continuous
surface checks fail in most stages even for geometry-only subsets, and the
penalty can suppress image gains. The weights were chosen after inspecting
Monkey; no candidate is cleared. See the
[result](tools/mmtrain/ENDPOINT_REGULARIZED_SELECTION_RESULT_20261231.md).

**Continuous-surface diagnostic of view-dependent selections (2026-12-30).**
Under the deterministic continuous-triangle quadrature the 2026-12-28 in-view
selected meshes beat same-face stock on surface distance in 12/40 cells and
normal agreement in 6/40 (both 0/40), versus 17/40 and 21/40 under sampled
statistics; sampled/continuous sign agreement is roughly half the cells. The
surface regressions are not just sampling noise; constraint-preserving
selection remains required. See the [diagnostic](tools/mmtrain/ENDPOINT_VIEW_DEPENDENT_SURFACE_20261230.md).

**Endpoint exchange structure and in-view selection on two more assets
(2026-12-30).** On torus (1,152 faces) and rounded_cube (1,200 faces), 17
meshoptimizer snapshots per asset gave valid commuting-exchange decompositions
on all five frozen stage pairs (zero reversed-winding reuse, every side <=128,
all patch disks valid). In-view exact-budget knapsack selection beat the
same-face meshopt snapshot on strict SSE in 39/40 cells (mean change -16.0% to
-72.6% by stage), 37/40 at <=95% SSE, with SSIM/FLIP/XOR no worse in 38/36/38
cells; sampled distance and normal checks passed in only 16 and 14 cells (all
six checks 6/40). The structural decomposition and image signal are therefore
not Monkey-specific; the constraint and deployment gaps remain. No candidate is
cleared. See the [protocol and result](tools/mmtrain/ENDPOINT_SECOND_ASSET_RESULT_20261230.md).

**Runtime shape of per-view stage selection (2026-12-29).** Per-view selection
of one stage rasters the fine snapshot plus added patch faces (1.09–1.24× one
fine snapshot) and a source reference (1×), 2.09–2.77× total at selection
resolution; knapsack costs 0.002–0.003 s in Python. Selections reproduce the
2026-12-28 choices exactly. This removes a per-operation rendering objection
but supplies no GPU timing or implementation. See the
[cost account](tools/mmtrain/ENDPOINT_RUNTIME_SELECTION_COST_20261229.md).

**Constrained view-dependent endpoint selection (2026-12-29).** An exploratory
eight-configuration grid added a normalized linear geometric penalty (N or D,
lambda 0.02-0.2) to the in-view selection cost. All 40 (budget, view) cells
retained strict SSE, SSIM, FLIP and XOR wins, but sampled distance and normal
checks passed in only 15-24 cells and all six checks in 9-12 of 40; only
penalty D at 9,348 faces passed all eight views. Close this fixed linear
penalty form; explicit inequality budgets or a nonlinear surface term would be
a different mechanism. No candidate is opened. See the
[result](tools/mmtrain/ENDPOINT_CONSTRAINED_SELECTION_RESULT_20261229.md).

**View-dependent rendered-error LOD prior-art update (2026-12-29).** A bounded
check places the 2026-12-28 view-dependent proxy next to Hoppe's view-dependent
progressive-mesh refinement (SIGGRAPH 1997), Lindstrom and Turk's image-driven
simplification (2000), Zhou et al.'s rendering-error metrics (2002) and
Lambert et al.'s direction-evaluable view-dependent patch metric (PACMCGIT
2018). The only provisional distinction is the exact-budget knapsack over an
offline commuting-exchange decomposition; source-level full-text review, a
bounded-cost evaluator and hardware evidence remain required. No candidate is
opened or cleared. See the [prior-art delta](docs/manymesh/VIEW_DEPENDENT_IMAGE_ERROR_LOD_PRIOR_ART_DELTA_20261229.md).

**View-dependent exact-budget endpoint selection (2026-12-28).** An in-view
oracle proxy on the frozen Monkey trace selects the exact-saving subset of each
stage's independent exchanges using that view's own additive SSE terms. It beat
the same-face stock snapshot on SSE in 40/40 (budget, view) cells (mean
−38.7% to −99.5% by budget; all ≤95% of stock) and on SSIM, FLIP and XOR in
40/40, with all 40 meshes exact-face and boundary-eligible. Sampled mean surface
distance was no worse in 17/40 cells and normal agreement in 21/40 (all checks
9/40). Per-operation terms are unstable under 1–5° view rotation (Spearman
0.19–0.87; one 1°-rotated selection regressed +137.7%), so a coarse direction
table is not a safe deployment path. This is a strong image-quality lead for a
runtime view-dependent selector with an explicit deployment gap (per-view
evaluation cost, surface-constraint handling, prior-art review), not a method.
See the [protocol and result](tools/mmtrain/ENDPOINT_VIEW_DEPENDENT_SELECTION_RESULT_20261228.md).

**Seam-lock structure audit (2026-12-27).** The exact general Euler identity
`F = 2I + 2V_b - B - 2 chi` held on all 417 Monkey hierarchy nodes, and
`F >= B - 2` held with minimum slack 26, so no stored node sits at the
face-boundary floor. The frozen 79-node 7,872-face cut has 1,740 internal seam
edges and 1,821 locked vertices, 45.28% of its 4,022 vertices (the 124-leaf
partition has 2,253 seam edges and 28.71%). The balanced-region scale model
`L ~ c sqrt(k/F)` predicts 0.478 against the measured 0.453. This is a
structural measurement and derivation, not a method or quality result; it
quantifies how much of a locked-boundary mixed cut is frozen by construction.
See the [protocol and result](tools/mmtrain/SEAM_LOCK_ISOPERIMETRY_RESULT_20261227.md).

**Certified Hausdorff simplification prior-art update (2026-12-27).** SIGGRAPH
2026 TOG work already provides exact GPU Hausdorff verification and
Hausdorff-bounded QEM simplification (PQ-Free HD, Hu and Chen, DOI
10.1145/3811324; certified GPU Hausdorff distance, Fan et al., Article 47).
The Alfrink/Roßmann clustered simplification with quantifiable error is
confirmed in ACM TOPC 13(3-4), DOI 10.1145/3821431; its full text remains
unfetched (HTTP 403). Any future error-bound or guarantee claim must clear
these baselines. See the [prior-art delta](docs/manymesh/CERTIFIED_HAUSDORFF_SIMPLIFICATION_PRIOR_ART_DELTA_20261227.md).

**View-independent geometric selection on the endpoint trace (2026-12-26).**
Five pre-registered source-geometry selectors (symmetric surface distance D,
normal disagreement N, relative area change A, combined C, uniform U) were
tested on the frozen six-stage Monkey exchange trace at all five budgets. No
selector advances: D passes the frozen full gate at 1/5 budgets (9,348 faces,
−12.8% pooled SSE, 6/8 strict wins, all surface checks clear); N, A, C and U
pass 0/5. D improves pooled SSE on 4/5 budgets but misses the sampled
distance or normal floors there. Per-operation rank correlation between
geometry costs and the diagonal additive SSE term is weak (0.39 at the finest
budget, ≤0.10 by 11,316 faces), and the archived XYZ view-fitted cost decays
similarly; local per-exchange impact becomes context-dependent. A post-hoc
split-half audit finds that two disjoint 4-view halves of the scoring
directions rank operations at only median Spearman 0.20–0.38, so independent
directional scoring transfers weakly. Close this view-independent selection
configuration; the representation and diagonal-view oracle remain development
fixtures. See the [protocol and
result](tools/mmtrain/ENDPOINT_GEOMETRIC_SELECTION_RESULT_20261226.md).

**Independent endpoint exchanges (2026-12-21).** One direct independent
stage needs a patch of at least 7,600 faces on Monkey. Six stages through
stock snapshots give 1,908 strictly decreasing operations of at most
123 faces and reach every even budget from 7,872 to 15,744. The index
and dependency stream costs 104,622 bytes. XYZ selection passed zero of
five transfer gates. Exact diagonal-view optima lower SSE by 31.48–91.50%
against stock with access to those views. Four optimal witnesses regress
on sampled geometry. See the [bounds, replays and limits](tools/mmtrain/ENDPOINT_REFINEMENT_RESULT_20261221.md).

**Forest limit at matched faces (2026-12-21).** On the 417-node Monkey
forest, keeping observable refinements reduced XY coverage width from
78–80 to 2. Three-view shaded width was 23. At 7,872 faces an integer
audit of 232 certificate leaves proved a minimum gray SSE of 1,635,861
versus 369,888 for whole-mesh meshoptimizer v1.3 at identical faces
and directed boundary. Every cut loses at least 6.4567 dB pooled PSNR
for that fit objective. Close selector-only work on this configuration.
Keeping the same three root quotas and rebuilding inside each root gave
405,036 SSE, removing 97.22% of the gap. Even with all 71 selected region
quotas and oriented boundaries fixed, stock replacement yielded 676,015
SSE, removing 75.82% of the gap. This isolates a payload limitation.
See the [proof, controls and limits](tools/mmtrain/REFINEMENT_SUPPORT_RESULT_20261221.md).

**Auxiliary raster-circuit screen (2026-12-21):** replacing dense pixel
scopes with local sample-coverage OR chains removed the explicit `K_36`, but
minimum-degree elimination still reached width 31 and a 32 GiB table after
1.18 s. Close this standard auxiliary-variable encoding under the frozen
8 GiB gate; the result does not reopen CVR-DP/VFJCS/CCRFES or establish a
method. See the [protocol, result, and receipt]
(tools/mmtrain/AUXILIARY_RASTER_CIRCUIT_SCOPE_RESULT_20261221.md).

**Cut-raster separator feasibility (2026-12-21):** the parent-child-only
Monkey graph had width 1, but the frozen 48x48, four-sample opaque raster
scopes raised heuristic induced width to 78–80. One 36-variable pixel scope
induces a `K_36`, proving treewidth at least 35 for every elimination order;
its optimistic binary table is 512 GiB. Close this exact separator
representation before writing a solver. This is
a structural screen only; it does not close other mechanisms or establish an
algorithm result. See the [result and receipt]
(tools/mmtrain/CUT_RASTER_SEPARATOR_SCOPE_RESULT_20261221.md).

**Shared-ID private-reuse cache floor (2026-12-21):** after fixing the
possible-prior set to union all other bundle traces, the lower bound passed
55,440 exhaustive tiny prefix/completion checks but equaled the compulsory
visible-index floor on all 1,536 real fit views. Its route-prefix values rose
monotonically but never exceeded that floor; it adds no pruning. Close this
bound configuration. The earlier v2 receipt is invalid due to an incorrect set
subtraction; use the corrected [result and v3 receipt]
(tools/mmtrain/RESET_BUNDLE_PRIVATE_REUSE_FLOOR_RESULT_20261223.md). The fixed
partition route search remains closed; continue with a distinct algorithm
mechanism. No SIGGRAPH candidate is cleared.

**Shared-order deletion bound (2026-12-21):** the two-range LRU route bound
passed 576 tiny deletion checks and 24 combined global-route checks. On the
exact 9-bundle 73858 search it raised the compulsory-ID floor by only 1,766
misses and did not prune any fit-legal route; the paired control stayed below
its compulsory floor. On the 47-bundle 104559 cases the assignment-relaxed
bounds reached 81.3% and 81.4% of the P incumbents, with no route search
justified. Close this lower-bound configuration as a solver aid; it does not
open an algorithm candidate or clear another fixed-partition scale search. See
the [derivation and result](tools/mmtrain/RESET_BUNDLE_SHARED_ORDER_DELETION_BOUND_RESULT_20261221.md).

Updated 2026-12-25. **No SIGGRAPH-ready method has been established, and no algorithm candidate is cleared for implementation.** The objective remains to reduce measured rendering cost while preserving a predeclared image-quality and topology floor. Current geometry methods have not shown a repeatable quality-and-cost improvement over strong matched baselines.

**Exact LRU-state quotient audit (2026-12-21):** any two distinct full LRU
recency states admit a future access suffix with different miss counts. A
constructive proof passed 4,592,914 exhaustive unordered-pair checks for
capacities 1–4. This closes generic exact compression of arbitrary LRU order;
it does not test whether concrete reset-bundle terminal states can be merged.
See the [proof and verifier](tools/mmtrain/LRU_STATE_DISTINGUISHABILITY_RESULT_20261221.md).

**Reset-bundle equivalence audit (2026-12-21):** the exact K=128 audit found
zero duplicate terminal cache states and zero interchangeable bundle pairs
among 366 bundles from 14 variants. It requires identical full index traces,
per-face fit/test visibility sequences, and directed transition signatures,
so partial two-range boundary behavior is preserved. Close exact duplicate
bundle merging under this rule on this cohort; an abstract or approximate
quotient remains untested. See the
[protocol and result](tools/mmtrain/RESET_BUNDLE_EXACT_EQUIVALENCE_RESULT_20261221.md).

**Two-root forest lower bound (2026-12-25):** the metric-conditional forest
passed 18,480 exhaustive tiny prefix/completion checks, but its raw term was
below the existing compulsory visible-index floor on all 1,536 real fit views.
It pruned zero of the ten exact legal 73858 routes and is closed as redundant
on this cohort. See the
[protocol and result](tools/mmtrain/RESET_BUNDLE_TWO_ROOT_FOREST_RESULT_20261225.md).

**Dynamic topology prior-art follow-up (2026-12-25):** SIGGRAPH Asia 2026
ToCo-Mesh propagates canonical-template split/merge edits across dynamic frames,
so adaptive shared-topology refinement is established for temporal
reconstruction. The work does not optimize a static authored asset's render-cost
hierarchy or legal mixed cuts, and it opens no ManyMesh candidate. See the
[full-text comparison](docs/manymesh/recent-mesh-rendering-prior-art-20261217.md#follow-up-canonical-splitmerge-for-temporally-coherent-meshes-2026-12-25).

**Statistical geometry-prior follow-up (2026-12-25):** SIGGRAPH 2026
Statistical Gradient Filtering uses a PCA shape/expression basis to regularize
vertex updates under sparse observations. It adds no topology transition or
legal-cut/render-cost solver; ManyMesh's earlier reduced-basis and response-basis
screens already reject a basis-only successor. See the [prior-art comparison](MANYMESH_LEARNED_LOD_RESEARCH.md#late-2026-prior-art-correction-2026-12-17).

**Exact reset-bundle prefix-cap pruning (2026-12-24):** the monotone two-range face-cap prune matched the independent nine-bundle exhaustive route counts and optimum. On both 47-bundle 104559 variants, a deterministic exact DFS hit five million generated prefixes without reaching a complete route. It therefore produced no scale-case score; close this plain prefix-pruning implementation, not the broader joint route problem. A successor needs a stronger exact lower bound or a solver state with a proved compression. See the [frozen protocol and result](tools/mmtrain/RESET_BUNDLE_PREFIX_CAP_PRUNE_RESULT_20261224.md).

**Compulsory-miss bound follow-up (2026-12-24):** the safe sum of per-view distinct visible vertex IDs preserved both exact nine-bundle route optima but pruned zero prefixes. Both 47-bundle searches hit the five-million-prefix limit without scoring a complete route; the feasible incumbent remained P, with +16.92% exposed misses versus A and +0.36% versus Z. Close this lower bound and fixed-partition search path. A successor needs a stronger admissible transition-cost bound or a proved state compression, first validated against exact tiny instances. See the [protocol and result](tools/mmtrain/RESET_BUNDLE_COMPULSORY_MISS_BOUND_RESULT_20261224.md).

**Two-range mandatory-core bound (2026-12-24):** an exhaustive tiny verifier passed 1,440 prefix/completion checks. On each 73858 nine-bundle P route, the complete-prefix lower bound is within 0.0172% / 0.00475% of P's exact fit misses. This is a promising safe bound, but its update cost and pruning on competing routes are unknown. Next implement a composable reset-bundle update, verify exact nine-bundle optimum parity, then reconsider the 47-bundle scale gate. No novelty or GPU claim. See the [derivation and strength result](tools/mmtrain/RESET_BUNDLE_MANDATORY_CORE_BOUND_RESULT_20261224.md).

**Reset-bundle transition relaxation (2026-12-24):** its exhaustive toy verifier passed 29,376 per-view prefix/completion checks, and incremental evaluation matched the direct bound at every whole-bundle prefix on four P routes. The 47-bundle traversals took about 2.2 seconds each, around 17x faster than direct interval scanning. Two Python exact-search prototypes were manually stopped before reaching their first progress report; neither produced a result. Exact nine-bundle parity is still required before another 47-bundle search. No novelty or GPU claim. See the [transition result](tools/mmtrain/RESET_BUNDLE_TRANSITION_LOWER_BOUND_RESULT_20261224.md).

**Exact-adjacency reset-bundle bound (2026-12-25):** using the known adjacent full-bundle transition instead of a minimum incoming arc passed 29,376 tiny completion checks and raised the 47-bundle P-prefix bound to 92.3–92.6% of P's exact score. It matched the exhaustive nine-bundle oracle optimum on both 73858 cases, but pruned zero of the ten fit-legal leaves. This remains a solver aid, not an algorithm contribution. See the [exact-adjacency result](tools/mmtrain/RESET_BUNDLE_EXACT_ARC_BOUND_RESULT_20261225.md).

**Reset-bundle metric structure (2026-12-25):** raw arcs are not metric in general (K=2 counterexample: 6 > 1 + 4), but all four frozen 73858/104559 P transition matrices satisfy raw directed bundle and cold-source triangle inequalities, with at least 108 misses of worst-case slack. Thus these instances need no K*n repair; the universal repair is 1,152 misses on nine bundles, 94.27% / 96.89% of the 73858 P objectives. This instance property does not cover the two-range face-cap objective or establish a solver gain. See the [counterexample](tools/mmtrain/RESET_BUNDLE_ARC_NONMETRIC_RESULT_20261225.md) and [proof, scale check, and empirical metric receipt](tools/mmtrain/RESET_BUNDLE_SHIFTED_METRIC_RESULT_20261225.md).
**Future-bundle fragment floor (2026-12-25):** a safe per-bundle `max(0, visibleDistinctVertices - 2K)` suffix floor passed 4,320 tiny checks and strengthened 500, but was zero on every real 73858/104559 P view and pruned zero exhaustive legal leaves. Close this bound configuration. See the [result](tools/mmtrain/RESET_BUNDLE_SUFFIX_FRAGMENT_FLOOR_RESULT_20261225.md).

**Four-boundary reset-bundle floor (2026-12-21):** dropping the four largest
possible partial-bundle costs yielded a safe aggregate suffix floor on
1,887,840 exhaustive toy prefix/completion checks and the ten exact 73858
fit-legal leaves. It strictly strengthened ten leaf-prefix checks, but exceeded
the P incumbent at zero prefixes and pruned zero leaves. Close this bound
configuration; do not promote it as a method. The 104559 floor arrays remain
diagnostics, not combined route bounds. See the [protocol and result](tools/mmtrain/RESET_BUNDLE_FOUR_BOUNDARY_FLOOR_RESULT_20261221.md).

**Two-path assignment bound (2026-12-21):** an assignment relaxation over
complete active bundles, after minimizing over up to four partial boundaries,
passed 1,887,840 tiny checks and all ten exact 73858 leaves. It strengthened
50/100 leaf-prefix checks, but its root bound was only 33.0–33.4% of P and it
pruned zero leaves. Close this solver-bound configuration; a further route
bound needs a materially stronger state or guarantee. See the [result and protocol](tools/mmtrain/RESET_BUNDLE_TWO_PATH_ASSIGNMENT_RESULT_20261221.md).

**Exact nine-bundle cache oracle (2026-12-22).** Held-Karp solved the
whole-stream LRU-128 route exactly for both 73858 development variants, but
the resulting orders violated P's per-view fit face cap and
improved exact test two-range misses by only 0.95% aggregate versus P, while
increasing submitted faces by 1.95%. Close this cache-only oracle; it does not
solve the joint objective or establish an algorithm result. See the
[protocol and result](tools/mmtrain/RESET_BUNDLE_HELD_KARP_ORACLE_RESULT_20261222.md)
and [independently checked receipt](out/reset-bundle-held-karp-73858-20261222.json).
The follow-up exactly enumerated the fit-legal routes: only 4/362,880 and
6/362,880 survived the per-view P face cap. The constrained cache optimum
was P for ManyMesh and only 7 full-stream misses better for control; exact
test two-range misses improved 0.29% versus P and regressed 0.52% versus Z.
Close this fixed-partition cache-only line. See the
[constrained-oracle result](tools/mmtrain/RESET_BUNDLE_FACE_CAP_ORACLE_RESULT_20261222.md).
The follow-up fit-only oracle directly optimized carried LRU-128 misses on
the actual per-view two-range traces for every fit-cap-legal route. It selected
4/6 legal routes, but exposed-direction misses improved only 0.289% over P and
regressed 0.523% against Z at 0.727% more faces. Close this exact joint
objective on the fixed partition; it has no GPU, confirmation, or novelty
result. See the [protocol and verified result](tools/mmtrain/RESET_BUNDLE_TWO_RANGE_JOINT_ORACLE_RESULT_20261223.md).
An exposed-direction oracle over all 10 fit-cap-legal routes found no hidden
route with a 5% cache-miss win: the fit-selected routes already attain the
per-variant exposed minima. This closes selector variants on this partition;
it remains development-only evidence. See the
[oracle audit](tools/mmtrain/RESET_BUNDLE_TWO_RANGE_EXPOSED_ORACLE_RESULT_20261223.md).

**Fixed-order three-range LRU oracle (2026-12-23).** On the 73858 ManyMesh
variant's 384 fit views, an exact per-view DP that could skip two invisible
gaps reduced LRU-128 misses by 3.026% and submitted faces by 2.639% versus the
same P order's two-range rule. Since this oracle sees each true fit mask, it
upper-bounds any shared selector on these views; it misses the 5% gate. Close
this fixed-order gap-set line. Peak state count was 443 and runtime was 326 s.
This is modeled fit-only evidence, with no GPU, holdout, or novelty result. See
the [result](tools/mmtrain/LRU_AWARE_MULTI_RANGE_SELECTION_RESULT_20261223.md)
and [hypothesis](tools/mmtrain/LRU_AWARE_MULTI_RANGE_SELECTION_HYPOTHESIS_20261223.md).

**FORCE hypergraph-order baseline (2026-12-22).** A paper-level FORCE port
reduced holdout two-range submissions 5.42% against P, but increased
carried LRU-128 misses 74.31%; it reduced submissions 4.73% against Z while
increasing misses 75.44%. Direct visible-face filtering A also had fewer
misses. This closes span-only FORCE under the frozen setup: view-hyperedge
compactness does not preserve the cache order of the provoking stream. The
result is a software screen, not a hardware speedup or novelty claim. See the
[protocol and replay](tools/mmtrain/FORCE_FACE_ORDER_PROTOCOL_20261222.md) and
[hash-bound receipt](out/force-face-order-20261222-v2.json).

**Exact LRU reset-bundle factorization (2026-12-22).** Merging adjacent P
packets until each bundle contains at least 128 distinct IDs yielded 9–47
bundles per variant. Directed full-bundle transition costs plus direct
boundary-fragment simulation exactly reconstructed carried LRU-128 misses on
5,712 P fit/test masks and 2,688 randomized bundle routes. This is a compact
exact score representation, not an optimizer or performance win. Cache-aware
view-dependent ordering is close prior art; any solver must pass source review
and the existing hardware gate. See the
[derivation and replay](tools/mmtrain/CACHE_RESET_BUNDLE_RESULT_20261222.md).
The first exact-cache shared-order screen then enumerated every rotation,
prefix reversal, and suffix reversal of those bundles under P's per-view fit
face cap. It accepted zero moves on all 14 variants and failed the held-out
5% miss-reduction gate. This closes only that fixed neighborhood; see the
[result](tools/mmtrain/RESET_BUNDLE_ORDER_SCREEN_RESULT_20261222.md).
The follow-up derived an exact reset-prefix identity for each directed bundle
transition and verified 11,796 transitions plus 448 arbitrary incoming cache
states. Incoming LRU order matters: a set-intersection shortcut is false. The
prefix contains most current bundle streams, so this is a mathematical
representation result without a runtime win or route solver. See the
[derivation and receipt](tools/mmtrain/RESET_BUNDLE_PREFIX_IDENTITY_RESULT_20261222.md).
The two-range endpoint rule now also has an associative per-view block summary.
It matched 51,408 exact endpoints and 5,000 random associativity checks. With
nine routes, cached vectorized queries were 3.49x faster but preprocessing made
the total 3.5% slower; the setup amortized after about ten routes. This is a
CPU search primitive, not a route-quality or GPU result. See the
[protocol and result](tools/mmtrain/TWO_RANGE_SUMMARY_MONOID_RESULT_20261222.md).
An abstract reduction now shows that choosing a reset-bundle route with a
tight LRU-128 miss threshold is NP-hard, and its coded stream has a
topological completion to a closed connected combinatorial 2-manifold. Six
named and 120 deterministic random completions, plus all 1,699 degree-bounded
loopless four-vertex digraphs, are orientable 2-spheres. The max-degree-two
face-incidence construction proves the general completion has genus zero, so
Steinitz implies an intersection-free convex R3 realization. No coordinates
or physical-camera visibility witness are constructed.
This is no practical solver and does not reopen the closed local neighborhood.
See the
[route proof](tools/mmtrain/RESET_BUNDLE_HAMILTONIAN_REDUCTION_RESULT_20261220.md)
and [manifold extension](tools/mmtrain/RESET_BUNDLE_MANIFOLD_REDUCTION_RESULT_20261221.md).
The convex realization cannot supply the missing camera witness: all coded
triangles are isolated in edge adjacency, whereas a generic convex single-view
visible patch is edge-connected. Nonconvex realization remains unverified; see
the [visibility limit](tools/mmtrain/RESET_BUNDLE_CONVEX_VISIBILITY_LIMIT_20261222.md).

**Exact draw-aware packet frontier (2026-12-22).** An exact Pareto prefix DP
completed for all fourteen existing parents, exposing 56,147 points that the
integer-λ scalarization did not select. The exposed-test per-parent oracle is
only 0.74% better on average, every route still uses two draws, and the
test-selected points do not define a deployable selector. The protocol's
fit-dominance pass condition was impossible for unsupported points; the result
is diagnostic and clears no candidate. See the [result and validity audit](tools/mmtrain/PACKET_PARTITION_PARETO_FRONTIER_RESULT_20261222.md).
The follow-up fit-only selector scored every retained point by exact submitted
faces on 384 fit views. It chose an integer-λ-unsupported point for 13/14
parents; exposed test replay improved 0.318% across seven paired assets, well
below the 5% hardware trigger. This remains development evidence with no
independent cohort or measured speedup; close this selector screen. See the
[protocol and result](tools/mmtrain/PACKET_PARTITION_FIT_FACE_SELECTOR_RESULT_20261222.md).
An exact carried LRU-128 replay then found 1.228% fewer test misses and 0.338%
fewer submitted faces than the λ-supported fit selector, with all seven paired
asset means improving. The 5% miss gate still fails, so no GPU run follows and
this selector branch is closed. See the
[LRU replay result](tools/mmtrain/PACKET_PARTITION_FIT_SELECTOR_LRU_REPLAY_RESULT_20261222.md).

**Joint packet optimization (2026-12-20).** [Exact independent
packet costs](tools/mmtrain/PACKET_RANK_RESULT_20261220.md) saved
14.36% in a cold vertex model and 5.76% over optimal cuts with fixed
indices. All fourteen optima fit within 77 records per packet.
[Optimizing the two-range order](tools/mmtrain/PACKET_SPLICE_RESULT_20261220.md)
saved 5.54% of measured Vulkan vertex invocations against full cache
order but only 2.84% against direct cache culling and 0.74% against
the earlier packet tour on the same cameras. Close the tested orders.
The effect of accounting for the draw limit during partitioning remains
open. No draw-time gain is established.

**Two-range objective decomposition (2026-12-21).** For a fixed shared face
order, exact submitted-face cost equals the total view-hyperedge cut area
minus each view's largest internal invisible gap, plus the fixed view count.
This identity matched the exact endpoints on 5,712 fit/test masks from the
14 exposed variants. It exposes the terms a joint order solver must handle;
it is not a new solver or GPU gain. See the
[derivation and receipt](tools/mmtrain/PACKET_TWO_RANGE_CUT_IDENTITY_20261221.md).
The post-hoc [P/Z attribution](tools/mmtrain/PACKET_SPLICE_CUT_DECOMPOSITION_RESULT_20261221.md)
assigns the 6,655-face reduction over 336 test views to 9,309 fewer cut-area
units, offset by 2,654 fewer gap-rebate units; cache misses remain separate.

**Timed packet order (2026-12-20).** The [D3D12 replay](tools/mmtrain/PACKET_SPLICE_TIMING_RESULT_20261220.md)
matched all 84 saved camera and parent images to full cache order.
Z was 4.03% faster than direct cache culling on the measured passes,
with a paired interval from 1.14% to 7.04% faster. The mean misses the
5% timing gate. Z was 0.51% faster than the packet tour, with uncertainty
including zero. Close the tested signed edits. General packet ordering
and draw-aware partitioning remain open.

**Active-packet price (2026-12-20).** The [exact scalarized frontier](tools/mmtrain/PACKET_DRAW_COST_RESULT_20261220.md)
reduces mean packets from 217.5 at zero penalty to 108.4 at λ=1,
while test submissions rise from 93.13% to 94.27%. Higher penalties
show no consistent face-count gain. Close this scalarization. A useful
objective must price the interaction between packet order, adjacent
cache reuse and draw limits.

**Exact packet relocation (2026-12-20).** A bounded whole-packet move
search improved its fit objective by 0.20% in aggregate, then regressed
two-range submitted faces on all fourteen exposed mesh variants. Test
counts rose 5.66% against packet tour P and 6.51% against signed route
Z. Close this neighborhood before hardware work. See the
[protocol and result](tools/mmtrain/PACKET_RELOCATE_RESULT_20261220.md).

**Cache-scored gap selection (2026-12-21).** An exact LRU substring
formula and offline dominance sweep were used to choose the skipped gap
per view on the fixed cache order. Across capacities 16–128, modeled
misses improved by less than 0.009% on exposed test views, far below the
5% hardware gate. Close the cold-cache gap rule before GPU testing. See
the [derivation and result](tools/mmtrain/PACKET_CACHE_GAP_RESULT_20261221.md).

**Carried-cache gap selection (2026-12-21).** Extending the exact scorer
to carry LRU state across the two draw ranges gives only 0.00782% fewer
modeled test misses than largest-gap selection at K=32 (paired 95% asset
interval [−0.01477%, −0.00235%]); submitted faces rise 0.00472%. Capacities
16, 64 and 128 show the same sub-0.009% scale. Close this selector before
GPU work. Its state-transfer assumption is conditional and no hardware
counter was triggered. See the [proof, exhaustive checks and receipt](tools/mmtrain/PACKET_WARM_CACHE_GAP_RESULT_20261221.md).

**Per-view index floor (2026-12-21).** The current `N` stream's guarded
two-range routes remain 32.05% above the per-view distinct-index floor in
the LRU-128 model (paired 95% asset interval [28.78%, 35.16%]). This does
not predict an attainable GPU gain, but shows that closing shared face-order
optimization from the fixed-order gap result would be premature. Cache-order
reordering is well-established prior art; no solver candidate is cleared.
See the [bound and receipt](tools/mmtrain/PACKET_VIEW_CACHE_FLOOR_RESULT_20261221.md).

**Per-view cache-order oracle (2026-12-21).** Applying vendored meshoptimizer
0.18.1 separately to each required view reaches the unique-index floor in
336/336 test views at LRU-128, reducing modeled misses by 32.05% versus the
shared `N` two-range route (paired 95% interval [28.78%, 35.16%]). This needs
separate per-view order data and is not a deployable shared-order result.
Cache/view-dependent order is established prior art; the unresolved algorithm
question is whether one shared order can retain a useful part of this gain.
See the [oracle protocol and result](tools/mmtrain/PACKET_PER_VIEW_MESHOPT_ORACLE_RESULT_20261221.md).

**Shared-order Borda control (2026-12-21).** A single shared permutation
aggregated from 384 view-local cache orders per variant regressed modeled
misses on all 14 variants: +145.7% at LRU-32, +113.5% at LRU-64, and +73.8%
at LRU-128 (paired asset intervals all above zero). Submitted faces rose
1.59%. Close this fixed equal-weight rank consensus; no GPU test was warranted.
This does not close the shared-order research question. See the
[frozen protocol and result](tools/mmtrain/PACKET_BORDA_SHARED_ORDER_RESULT_20261221.md).
The subsequent [prior-art check](docs/manymesh/PACKET_VIEW_CACHE_ORDER_PRIOR_ART_DELTA_20261221.md)
found that view/keyframe-clustered cache-efficient index-buffer banks are
already established. Rank-weight, medoid and representative-view variants are
not cleared as follow-ups; a successor needs a materially different solver or
representation with a stated guarantee.
Kerbl et al.'s 2018 batch-aware face order is another relevant comparison for
any future cache-order claim; the current packet GPU screens did not run that
published orderer. Details and source links are in the
[prior-art delta](docs/manymesh/PACKET_VIEW_CACHE_ORDER_PRIOR_ART_DELTA_20261221.md).
The frozen paper-level low-cost port has now been screened: it regressed
LRU-128 misses by 8.59% versus meshoptimizer (paired 95% asset interval
+6.42% to +10.97%) and was not advanced to hardware. It is not an exact
`gbatch.intel` reproduction. A browser check could read the public repository
README but not its nested source tree; the README documents a Windows 10 /
Visual Studio 2017 build, which cannot be run locally under machine policy.
See the [dated result](tools/mmtrain/KERBL_PAPER_PORT_RESULT_20261221.md) and
[source access audit](docs/manymesh/PACKET_VIEW_CACHE_ORDER_PRIOR_ART_DELTA_20261221.md).

**Joint ordering and vertex reuse (2026-12-20).** A [stable ordering
cut](tools/mmtrain/STABLE_CUT_RESULT_20261220.md) reduced Vulkan vertex
invocations by 3.38% against full cache order and 0.48% against directly
culling that order. Integer witnesses certify all fourteen optima for
the fixed camera masks and LRU upper bound. They improve that objective
by only 0.0602% over the cut. Close this configuration. The packet
study above allows the camera sets to change with placement.

**Two indexed draws (2026-12-20).** The [four-pole order](tools/mmtrain/TWO_RANGE_RESULT_20261220.md)
saved 2.04% of submitted triangles against a fitted two-range control
on 768 fresh directions. It took 20.69% more D3D12 pass time than
full cache order on Iris Xe. Vulkan measured 70.22% more vertex
invocations. A [conditional lower bound](tools/mmtrain/TWO_RANGE_CAPACITY_RESULT_20261220.md)
rules out a 5% mean miss reduction by reassigning owners alone on
this guarded order under cold FIFO-128 and LRU-128. Close these
orders. The stable ordering test above follows up on vertex reuse.

**Noncircular culling (2026-12-20).** Independent radial thresholds
in 32 sectors per end certified 17.46% mean face savings after aligning
the order with the poles. The incremental gain was 0.33% against strong
controls. With free endpoints the new order submitted 1.13% more faces
on 768 new views. At 880 auxiliary bytes [optimal run tables](tools/mmtrain/SECTOR_MERGE_RESULT_20261220.md)
certified 14.51% versus 15.30% for the previous cap lookup. Close
these configurations. No hardware draw was measured.

**Continuous perspective culling (2026-12-20).** On the earlier 144
directions, a single order per parent raised achieved face savings
from 15.19% to 18.33% when exact endpoints are free. On 384 new
directions the gain over stronger static controls was only 1.41%.
For uniform directions, [nested caps](tools/mmtrain/NESTED_CAP_RESULT_20261220.md)
certified 15.30% fewer faces. A numerical bound limits the benefit of
arbitrary refinement to 4.69% over a similarly refined fixed pair on
this cohort, or 4.74% allowing one certificate per row at each end.
Both incremental gates fail. No GPU result follows.

**One draw per camera (2026-12-20).** A subset dynamic program
certified minimum submitted face counts on 14 meshes for twelve
covering camera caps and their twelve centers. Cap savings were only
6.87% versus full and 0.58% versus local search. On 144 new directions
the center layout saved 13.75% with free endpoint lookup. The best
cheap order per mesh saved 15.19%. A grouped bound permits at most
29.10% savings on those directions. The [one-range screen](tools/mmtrain/ONE_RANGE_RESULT_20261220.md)
fails its gates. No GPU or continuous raster result follows.

**Hardware counts and exact flat sharing (2026-12-20).** Separate
[Vulkan measurements](tools/mmtrain/PROVOKING_COUNTER_RESULT_20261220.md)
showed 5.80% fewer typical vertex invocations but only 0.48% faster
draws at 64 instances. Some duplicate counters varied. The nested
stream was within six calls of the unique-index floor across 41,256
faces under the one-call-per-index assumption. Allowing identical flat
normals to share a record saved at most 0.76% over greedy on average.
[Integer certificates](tools/mmtrain/FLAT_RECORD_BOUND_RESULT_20261220.md)
close all fourteen inputs. Neither configuration passes its gate.

**Provoking vertex reuse (2026-12-20).** One stream can minimize
distinct indexed records at every nested batch. A separate construction
minimizes expected references for all uniformly offset widths. At 32
faces per aligned batch, the nested stream saved 21.34% of references
over meshoptimizer v1.1. Two 64-instance Iris Xe runs saved only 0.07%
and 0.24% of draw time, with both intervals spanning zero. All tested
images were identical across methods. See the [proofs, tests and
timings](tools/mmtrain/PROVOKING_BATCH_RESULT_20261220.md).

**Bounded vertex removal (2026-12-20).** Exact surface preservation
allows at most 0.193% average face reduction on seven eligible ManyMesh
cuts. A continuous two-sided distance certificate with crease-aligned
diagonals permits 2.58% mean reduction in one round. Iris Xe draw time
fell only 0.32% with an interval spanning zero. On 97859 PSNR fell
0.282 dB, beyond the 0.25 dB margin. Full triangulation search added
little over endpoint fans. [Optimal packing](tools/mmtrain/STAR_PACKING_BOUND_20261220.md)
could save at most 0.069 additional percentage points of ManyMesh faces.
Close this configuration. See the
[derivation](tools/mmtrain/STAR_DISTANCE_PROTOCOL_20261220.md) and
[geometry and GPU results](tools/mmtrain/STAR_CHORD_RESULT_20261220.md).

**Embedding repair and new hardware measurements (2026-12-20).**
One round of face-disjoint flips recovered three comparisons. Greedy
found the same repairs. At matched faces ManyMesh gained 0.854 dB mean
PSNR but drew 2.43% slower against the repaired controls. None reached
5% savings. Keep the [recapture](tools/mmtrain/EMBEDDED_FLIP_RESULT_20261220.md)
separate from historical comparisons. [Exact pair separation](tools/mmtrain/PAIR_SEPARATION_20261220.md)
raises 104559's motion bound by 16.24%. A [weighted implication graph](tools/mmtrain/PAIR_CHOICE_CLOSURE_20261220.md)
matches enumeration for 1,002 conditional queries. These are feasibility
checks. They do not provide a faster rendering method.

**Displacement and embedding bounds (2026-12-19).** At a maximum motion
of 0.001 source diagonal the frozen defect swaps cannot satisfy both
the projected area margins and an intersection-free surface on any of
three stress outputs. On 104559 and 84757 a crossing certificate requires
changing at least four additional face rows each. On 32770 even an
independent box relaxation fails. [Collinear motion](tools/mmtrain/PARALLEL_VERTEX_MOTION_20261219.md)
halved the optimal radius for the local area subproblem on all three.
The global obstruction remains. Two independent intersection checks
agree. Under this stricter post-hoc gate three stock GPU pairs and one
repaired pair survive. ManyMesh drew slower on all four. See the
[proof, per-asset exclusions and replay](tools/mmtrain/SWAP_EMBEDDING_BOUND_20261219.md).

**Shared-vertex repair checks (2026-12-19).** A parity equation per
vertex reduces possible transition vectors to at most two to the power
of the defect graph's cycle rank. Each survivor still needs a single-cycle
check. This matched exhaustive enumeration on 19,872 abstract cases and
three real meshes. All three failed the additional geometric test.
See the [derivation and counterexample](tools/mmtrain/SHARED_VERTEX_PAIRING_20261219.md)
and [isolated edge test](tools/mmtrain/SWAP_LINK_FACTORIZATION_20261219.md).

**Separate repaired-control screen (2026-12-19).** Two previously excluded
meshoptimizer controls qualified after fixed-position diagonal exchanges.
ManyMesh gained 2.339 and 0.576 dB PSNR at equal faces on 97859 and 94990
but drew 6.80% and 1.07% slower on Iris Xe. Keep the five stock pairs
separate. The selected 84757 control failed two vertex links. See the
[protocol, per-view data and locality test](tools/mmtrain/SOURCE_FLOOR_SWAP_CONTROL_20261219.md).

**CWF repair bound (2026-12-19).** A closed surface preserving the original
Euler characteristic at the target face count requires at least 7 triangles
outside the 741525 export and 58 outside the 383021 export, with site IDs
fixed. Deleting faces alone cannot qualify either output. The eligible 84736
control gives a zero bound. No new CWF image pairs qualified. A separate
vertex-link check retained all five prior source-floor image pairs. See the
[proof, checks and failure records](tools/mmtrain/CWF_DEFICIT_FOLLOWUP_20261219.md).

**Local WSL tests (2026-12-19):** `test_manymesh` ran 117 tests: 116 passed, the optional HTTP Range integration test was skipped because `MANYMESH_HTTP_RANGE_TEST_URL` was unset, and 0 failed. `compute_test --api=opengl` passed 6/7; its Vulkan-only compute-to-graphics barrier test was skipped. Explicit `compute_test --api=vulkan` passed 7/7 on Mesa llvmpipe (LLVM 21.1.8, Mesa 26.0.8-1ubuntu0.3). This verifies CPU/software-backend functionality only; llvmpipe is not Iris Xe hardware-GPU performance evidence. Reproduction commands are listed in `AGENTS.md` for ManyMesh and in [the local verification receipt](tools/mmtrain/LOCAL_WORKSTATION_VERIFICATION_20261214.md) for both compute APIs.

**Current-source geometry recheck (2026-12-19):** rebuilt candidates on 84736
and 383021 matched the previously measured PLY hashes exactly. The WSL
`test_manymesh` suite again passed 116/117 with the optional HTTP Range test
skipped. This verifies source/output consistency for those two comparisons;
their image captures were not rerun. See the [recheck receipt](tools/mmgeo/CURRENT_SOURCE_QUALITY_RECHECK_20261219.md).

**Generated-vertex export correctness (2026-12-19):** repaired chain and
cluster-level export so generated-vertex indices are retained and remapped.
The 88566 integration output now passes the strict topology/boundary audit,
but reached only 4,552 of the 5,344 source faces, not the frozen 2,672-face
budget. At the realized count, exploratory matched-face rendering favored
meshoptimizer on PSNR and FLIP and was 1.77% slower for ManyMesh; SSIM differed
slightly in the other direction and silhouette XOR tied. It does not pass a
quality-cost gate. See the [reproduction receipt](tools/mmgeo/GENERATED_VERTEX_EXPORT_FIX_20261219.md).

**Three-way 1,024-face geometry and raster screen (2026-12-19):** on reused
Thingi10K 84736, the current ManyMesh chain, CWF, and meshoptimizer were
compared against the original 10,580-face source. ManyMesh led PSNR (+2.37 dB
over meshoptimizer), LDR-FLIP, and silhouette XOR on three fixed 512-square
4x-MSAA views; meshoptimizer led SSIM by 0.00161. Their measured offscreen GPU
p50 differed by 0.53% (ManyMesh slower). Geometry-distance metrics were also
close. This is a promising single-asset diagnostic, not a held-out or
repeatable quality-cost win, and it does not establish a new algorithm. See
the [full protocol and receipts](docs/manymesh/CWF_STRONG_BASELINE_PREFLIGHT_20261219.md).

**24-view direction-sensitivity follow-up (2026-12-19):** the same 84736
1,024-face pair was checked over a fixed orbit of 24 directions. ManyMesh
retained higher PSNR (+2.88 dB), lower LDR-FLIP (-20.5%) and lower silhouette
XOR (-50.9%); SSIM was effectively tied. The measured offscreen GPU pass was
0.74% slower, and 22/24 views were slower. This remains one post-hoc
development asset, not an independent confirmation or complete-frame cost
win. The [runner and detailed receipt](tools/mmtrain/MMGEO_84736_ORBIT24_QUALITY_RESULT_20261219.md)
preserve the exact comparison and limits.

**Six-model matched-face screen (2026-12-19):** on six topology-eligible
Thingi10K development assets, the current ManyMesh chain averaged -3.21 dB
PSNR versus meshoptimizer at each asset's realized face count (paired
asset-bootstrap 95% CI [-8.55, -0.02] dB); ManyMesh was higher on only 2/6
assets. Its narrow Iris Xe draw pass was 2.53% faster on average, but the 95%
interval crossed zero. SSIM, LDR-FLIP, and silhouette XOR were mixed. This
rejects the tested chain setting as a general quality-cost advantage, not all
future methods. Two more assets were excluded before image scoring for
meshoptimizer topology failures. See the [protocol, per-view data, and limits](tools/mmtrain/THINGI10K_8_MODEL_MATCHED_BUDGET_RESULT_20261219.md).
**97859 budget follow-up:** its 1,612-face pair was correctly matched, but
represented only 5.33% retention. Ratio-only Linux rebuilds confirm that the
requested 0.11182 ratio reproduces this output; nearby 9.94% and 10.98% outputs
were ManyMesh-topology-valid, while exact-face meshoptimizer controls failed
the strict topology gate and were not scored. This is a budget-response and
control-eligibility diagnostic, not evidence for or against image quality at
those retentions. See the [follow-up receipt](tools/mmtrain/THINGI10K_97859_RATIO_RESPONSE_DIAGNOSTIC_20261219.md).
Its subsequent quality-path ablation found a source-derived minimum-quality
setting that emits the nominal 3,384 faces and passes topology/boundary and
the original final triangle-quality floor. The stock exact-face control is
topologically ineligible, so image superiority remains unmeasured. This is a
single-asset engineering diagnostic, not a new algorithm or reopened method.

**Eight-asset source-quality-floor follow-up (2026-12-19):** the frozen source-
derived setting restores the requested budget within one face on all eight
development assets while passing audited topology, boundary and source minimum
triangle-quality checks. Five controls are topology-eligible: ManyMesh wins
PSNR on 2/5, with mean -0.270 dB (paired asset-bootstrap 95% CI [-1.036,
+0.533]); all image-metric intervals and the draw-time interval cross zero.
Supported-environment replay reproduced all 240 scored image metrics within
1e-10. Keep the setting as an engineering control; it does not establish a new
method or stable quality/cost advantage. See the [full result and raw receipts](tools/mmtrain/SOURCE_QUALITY_FLOOR_COHORT_RESULT_20261219.md).
Its matched-budget error attribution shows that a fixed 2-pixel source contour
band explains 97.4% of excess SSE on 32770, 68.9% on 741525, but only 39.3%
on 73858 (42.0% source interior, 18.8% farther background). The 1/2/4-pixel
sensitivity and every asset remain in the receipt. This is spatial localization;
it does not identify placement/connectivity causes or reopen a closed method.

**Temporal LOD jitter novelty check (2026-12-19):** choosing between adjacent
LODs stochastically and accumulating samples over frames is established
stochastic LOD; Nanite's published SIGGRAPH course also describes TAA absorbing
subpixel parent/child changes. Treat this as a possible evaluation baseline,
not a new ManyMesh algorithm. The existing moving-camera TAAU screen tested
fixed cuts and does not test stochastic selection. See the [source-level
comparison](docs/manymesh/STOCHASTIC_TEMPORAL_LOD_PRIOR_ART_SCREEN_20261219.md).

**Lower-face equal-quality screen (2026-12-19):** a 726-face ManyMesh cut used
29.1% fewer faces than the 1,024-face meshoptimizer reference, but failed the
PSNR, SSIM, and LDR-FLIP margins; silhouette XOR improved. Its Iris Xe draw
pass was only 2.07% faster, below the frozen 5% practical threshold. The
candidate passed topology/boundary checks. Close this ratio configuration;
this one-asset result does not establish the general frontier or a new method.
See the [protocol and rejection receipt](tools/mmtrain/MMGEO_84736_EQUAL_QUALITY_FACE_BUDGET_RESULT_20261219.md).

**Validation-asset transfer screen (2026-12-19):** on Thingi10K 383021,
24-view matched 1,516-face screening did not reproduce 84736's PSNR/silhouette
lead. ManyMesh improved mean LDR-FLIP and SSIM, but lost 0.46 dB PSNR, tied
silhouette XOR, and took 2.81% longer on Iris Xe/D3D12. This is one model, not
asset-level evidence or a quality-cost win; the asset was selected after the
84736 result and is only a post-hoc transfer probe. Two other validation
candidates were excluded before scoring because the meshoptimizer controls
failed strict topology eligibility or the ManyMesh face budget was infeasible.
See the [transfer report and receipts](docs/manymesh/TRANSFER_SCREEN_383021_20261219.md).

**Moving-camera TAAU screen (2026-12-18):** on the 1,844-face Bronze source
and matched 922-face cuts, 48 camera-path samples found ManyMesh behind
meshoptimizer under both native 4x MSAA and TAAU at 0.75 scale. ManyMesh TAAU
scored 36.79 dB / 0.98813 SSIM / 0.00894 LDR-FLIP and CGVQM-5 96.12 against
source TAAU; meshoptimizer scored 48.86 dB / 0.99366 / 0.00506 and CGVQM-5
98.39. The single-path GPU timings are exploratory, and the CGVQM difference
between ManyMesh operators is mixed and too small to establish a gain. This
closes only this TAAU configuration; it is not mobile evidence or a new
algorithm. See the [dated screen and limits](tools/mmtrain/FILAMENT_TAAU_MOTION_SCREEN_20261218.md).

**Image-loss architecture prior-art check (2026-12-18):** full-text review confirms that differentiable rendered-image fitting for mesh decimation/LOD, image-guided topology edits, and differentiable split/merge mesh optimization are established. A new loss, neural module, or DAG wrapper alone is not a defensible novelty claim. ManyMesh's prior multi-cut fitting also failed its quality gates. No new algorithm or quality result was produced in this review; see the [full-text audit](docs/manymesh/cluster-dag-image-loss-prior-art-audit-20261215.md#follow-up-full-text-check-of-image-loss-simplification-architectures-2026-12-18).

**Continuous-view silhouette-bound candidate closed at prior-art gate (2026-12-19):** exact viewcell validity regions already bound simplification error over continuous viewpoint regions and explicitly handle silhouettes at the face level; FastMesh also has view-conditioned silhouette-collapse tests and projected-area bounds. The proposed move from sampled contour weights to a continuous-view hard bound is therefore not a new mechanism. No prototype or quality test was run. A final-renderer error certificate composed across every legal mixed cluster-DAG cut remains a comparison question only; the bound-plus-DAG combination alone is not a novelty claim. See the [prior-art screen](docs/manymesh/VIEWCELL_SILHOUETTE_BOUND_NOVELTY_SCREEN_20261219.md).

**MDD partition coordination checked against mixed-cut LOD (2026-12-19):** the full MDD paper coordinates local-minimum QEM collapses through overlapping two-ring domains, then merges patches into one simplified mesh; it does not encode independently selectable mixed-cut boundary transitions. HLOD ASAP already describes neighbor-indexed boundary progressive meshes for crack-free mixed-resolution cuts. “MDD inside the ManyMesh DAG” is therefore a combination of known mechanisms, not a new algorithm claim. No implementation or quality run was justified. Reopen only with a solver operation or guarantee beyond both representations; see the [mechanism-level comparison](tools/mmgeo/HLOD_ASAP_PRIOR_ART_DELTA_20261205.md#2026-12-19-mechanism-comparison-and-decision).

**Mobile supersampling source audit (2026-12-19):** SIGGRAPH Asia 2025 Mob-SS already combines depth-classified edge handling, a brightness-conditioned directional LUT, and temporal history accumulation; SIGGRAPH 2024 Mob-FGSR reports Snapdragon 8 Gen 3 tests. Mob-SS's public Python/Torch script is CUDA-oriented and its repository is CC BY-NC 4.0, so it is not a drop-in Filament/Iris Xe baseline. A geometry-simplification operation beyond these reconstruction methods remains unidentified. No algorithm or quality result follows from this literature audit; see the [source-level prior-art update](docs/manymesh/recent-mesh-rendering-prior-art-20261217.md#follow-up-mobile-supersampling-is-an-established-baseline-2026-12-19).

**Perception-aware simplification challenge preflight (2026-12-19):** two public Huawei IMC 2026 entries describe QEM systems with six-view normal/depth SSIM checks and topology/Hausdorff constraints. Their reported components also include silhouette/coverage reasoning, planar simplification, endpoint welding, segment-constrained QEM placement, and local refinement. These are engineering challenge entries, not peer-reviewed methods or evidence of held-out generalization. Do not claim the combination or a DAG wrapper alone as novel. The full reports and implementation code still need review; see the [scoped prior-art note](docs/manymesh/IMC_2026_PERCEPTION_SIMPLIFIER_PRIOR_ART_20261219.md).

**IMC cluster-normal artifact manuscript audit (2026-12-19):** the complete indexed manuscript confirms that its described solver also includes renderer-ranked flips, fan deletion/retriangulation, coordinate fitting, and fail-closed replay around the additive original-incidence normal state. This closes broad proposals that merely combine persistent source-normal evidence with renderer-guided local topology edits. Its fixed six-view challenge objective does not transfer as ManyMesh quality evidence; implementation-source equivalence remains unaudited because the source page was unavailable. No new candidate or quality result was produced. See the [expanded prior-art note](docs/manymesh/IMC_2026_PERCEPTION_SIMPLIFIER_PRIOR_ART_20261219.md#follow-up-complete-manuscript-review-2026-12-19).

**Camera-envelope triangle elimination prior-art check (2026-12-19):** ACSCull samples camera/pose tuples for a bounded gameplay envelope, removes triangles never visible in those samples, and exports ordinary glTF; its paper reports 27–55% triangle reduction on eight skinned-character bundles with finite held-out SSIM checks. This closes camera-sampled triangle deletion as a standalone ManyMesh novelty claim. It does not solve free-view cluster-DAG simplification or provide a continuous-camera certificate. No ManyMesh experiment or result follows. See the [source-level note](docs/manymesh/recent-mesh-rendering-prior-art-20261217.md#follow-up-acscull-and-camera-envelope-triangle-elimination-2026-12-19).

**Topology-changing LOD prior-art check (2026-12-18):** genus-reducing simplification hierarchies and selective progressive-mesh refinement that allows genus/manifold changes are established. Topology surgery plus an image loss is not sufficient novelty. See the [full-text source audit](docs/manymesh/cluster-dag-image-loss-prior-art-audit-20261215.md#follow-up-topology-changing-lod-is-also-established-2026-12-18).

**Patch exchange render check (2026-12-17)** — Replacing parts of a
meshoptimizer cut with ManyMesh geometry at fixed total faces improved
PSNR, SSIM and FLIP without worse silhouette XOR on 6/14 development
assets. Mean PSNR rose 0.119 dB, falling to 0.010 dB without crowbar.
One pixel accounted for 86% of crowbar's squared error reduction. At 512
square the pool gained 0.053 dB and all paired intervals still crossed zero.
See the [view split and measurements](tools/mmtrain/COMMON_PATCH_20261217.md#rendered-exchange-control).

**Patch-exchange phase sensitivity (2026-12-17)** — Replaying frozen patch
choices under four subpixel phases kept the average deltas small and uncertain:
the asset-clustered 95% intervals all included zero for PSNR, SSIM, FLIP and
silhouette XOR. Only 5–7 of 14 assets met all four metric directions at each
phase, below the 10/14 gate. The control remains closed; see the [protocol and
raw results](tools/mmtrain/PATCH_PHASE_SENSITIVITY_20261217.md).

**Patch exchange feasibility (2026-12-17)** — At fixed total faces,
matching the normalized coordinate arrays directly missed shared source
positions. Matching before normalization recovered 989 potential replacement
faces. ManyMesh reached 5% coverage on 4/14 assets and QEM reached it on
3/14 using exact normalized coordinates. See the [screen and limits](tools/mmtrain/COMMON_PATCH_20261217.md).

**Shading reuse (2026-12-17)** — Exact normal sharing across visible
triangles in 2x2 blocks saved zero groups for ManyMesh. Equal brightness
appeared to save 21.79%, but a constant ambient term alone explained
21.40 percentage points. See the [work estimates and limits](tools/mmtrain/LOCAL_RANGE_FLOOR_20261217.md#shading-reuse).

**Coverage mask control (2026-12-17)** — Across 14 development assets,
reconstructing ManyMesh with four coverage bits improved average PSNR by
0.227 dB over direct single-sample rendering at identical sample locations.
LDR-FLIP worsened on 13 assets. The [CPU comparison](tools/mmtrain/LOCAL_RANGE_FLOOR_20261217.md#coverage-mask-control)
closes this reconstruction rule.

**Spatial reconstruction limit (2026-12-17)** — After box reduction from
256 to 128 pixels, even reference-assisted reconstruction constrained to
the four nearest input colors' channel ranges exceeded native meshoptimizer
SSE on 5/14 ManyMesh assets. Direct 128-square software rasterization at
four samples per pixel reproduced the same five failures. Three also failed
with full geometry. At 16 samples per pixel, four ManyMesh failures remained.
See the [bound and per-asset results](tools/mmtrain/LOCAL_RANGE_FLOOR_20261217.md).
Requiring identical patches to produce identical outputs increased the
four-sample failure count to 11/14 for a clamped 2x2 map. With one camera
excluded at a time, both unrestricted exact lookup controls improved on
bilinear yet missed native meshoptimizer SSE on all 14 ManyMesh cuts.
See the [patch comparison](tools/mmtrain/LOCAL_RANGE_FLOOR_20261217.md#identical-input-patches).

**Meshlet codec partition sensitivity (2026-12-17):** a 128-candidate
triangle-order/cone-weight sweep on four reused CC0 assets selected a smaller
position-and-topology payload than the stock meshoptimizer builder by 0.9–8.2%
(3.3% mean), with unchanged oriented triangles. This is a partial payload
model and per-asset best-of-search result, not a new method, full compression
result, or runtime gain; the 128-candidate CPU search cost 117–135× the stock
build-and-encode path. A deterministic one-triangle local transfer follow-up
saved 0.48–1.12%, meeting the 1% threshold on 1/4 assets, and was slower than
the 128-candidate screen on three assets. That heuristic is closed; neither
screen defines a novel algorithm. A subsequent exact-rate agglomerative build
increased the partial payload by 1.42% on average, improving only Corset, and
ran 66–116× slower than stock construction; it is also closed. See the [full
exploratory screen and
limits](tools/mmgeo/MESHLET_CODEC_PARTITION_SCREEN_20261217.md).
STRIDE/MeshPress's public repository also documents a joint-learned
meshlet partitioner and partition portfolio in a GPU-decodable mesh codec;
generic learned or encoder-in-the-loop partitioning is therefore closed as a
novelty claim. The associated paper is marked under review, and its full text
was not audited in this pass. See the [bounded prior-art delta](docs/manymesh/stride-meshpress-prior-art-delta-20261217.md).

**Wild Mesh virtual-edge follow-up (2026-12-17):** from 12 license- and
component-stratified Thingi10K meshes, only three community-port outputs both
generated virtual edges and passed exact-face, topology, and source-boundary
checks. On those three equal-face pairs, Wild Mesh had lower mean FLIP on two
assets but breached all frozen regression margins on the third; its geometric
mean Iris Xe/D3D12 offscreen GPU p50 was 0.63% slower than meshoptimizer. This
does not advance a ManyMesh method or establish generalization. See the
[protocol, raw receipts, and audit](tools/mmtrain/THINGI10K_VIRTUAL_EDGE_QUALITY_RESULT_20261217.md).

**Residual-guided parent feasibility screen (2026-12-17):** source-leaf
attribution completed on all 14 exposed Poly Haven development assets, with
zero face-mapping failures. Only 4/14 met the predeclared concentration and
connectivity gate (required 10/14), so do not advance this regrouping
heuristic. This is a diagnostic, not a quality or novelty result. See the
[dated receipt](tools/mmtrain/LEAF_RESIDUAL_PARENT_FEASIBILITY_20261217.md).

**Multi-view AA-coupled batch screen (2026-12-17):** on 48 frozen Monkey
edits and 16,076 legal vertex-disjoint triples, pairwise residual coupling did
not change the best batch and tied exact greedy on image loss. Candidate render
work was 2.96x faster, but this CPU-only timing excludes ranking and final
validation, and the required ranking change did not occur. The screen is
closed; its image signal was nearly all a tiny depth residual. See the
[protocol and result](tools/mmtrain/VFJCS_MULTIVIEW_SHADED_BATCH_RESULT_20261217.md).

**Coverage-state search is closed (2026-12-17):** a hard source-coverage
constraint backed by reachable joint MSAA masks duplicates the repository's
Discrete Visibility-State Search and Joint-Coverage State Search hypotheses;
legal-cut propagation was already screened by CVR-DP, whose tile-coupling
oracle enumerated the full tested cut set without reducing work. Do not reopen
this as a coverage-certificate variant. See the [closed hypothesis and
dependency records](tools/mmtrain/JOINT_COVERAGE_STATE_SEARCH_HYPOTHESIS_20261214.md).

**Candidate premise correction (2026-12-16):** node-specific free vertex
positions are already represented by `GeneratedVertex` and appended to the
shared DAG vertex buffer. The proposed new-node-vertex operation is therefore
not a new ManyMesh mechanism. Image-loss fitting over those positions remains
an unproven experiment, not a novelty claim. See the [precheck and source
evidence](tools/mmtrain/NODE_SPECIFIC_FREE_PLACEMENT_PRECHECK_20261216.md).

**Local CPU verification (rechecked 2026-12-17):** WSL2
`ManyMesh-Ubuntu-D` rebuilt the modified `CornerSimplifier.cpp` and
`test_manymesh`; 116 tests passed, 1 optional HTTP-range test was skipped, and
0 failed. `test_utils` passed 336/336. The `mmgeo` target also built. The full
desktop debug build did not complete because the configured `/root/ManyMesh`
path resolves to the Windows-mounted `/mnt/e/ManyMesh`, where linking stalled.
The WSL VHDX currently occupies 84.3 GiB on D:, which reports 0 GiB free, so a
second ext4 checkout or larger build is deferred until host space is available.
These CPU tests do not verify image-quality gains, hardware rendering
performance, or the SIGGRAPH method gate. See the [dated verification
receipt](tools/mmtrain/STALE_QUEUE_PRIORITY_CORRECTION_20261217.md).

The same desktop exposes Iris Xe D3D12 for graphics, but Filament's
`compute_test` requires feature level 2; the driver exposes feature level 1, so
all 7 compute tests were skipped. A fresh two-run IridescenceLamp screen on
that GPU reproduced a quality/cost tradeoff: ManyMesh was +0.599 dB PSNR and
-0.000174 FLIP versus equal-face meshoptimizer, but 10.2-13.0% slower. This is
one reused asset, not a new method or a passing performance gate. See the
[local hardware recheck](tools/mmtrain/LOCAL_IRIS_XE_IMAGE_COST_RECHECK_20261215.md).

**Diffuse-texture D3D12 recheck (2026-12-17):** `mm_bench` still cannot import
glTF/GLB, but a shared local WGPU path captured the full 1,844-face source and
three exact 922-face arms on Iris Xe/D3D12. Against meshoptimizer, ManyMesh was
-0.064 dB PSNR, -0.001885 SSIM, -0.000672 LDR-FLIP, and +0.001033 silhouette
XOR; mean offscreen one-draw GPU time was 0.1241 ms vs 0.1228 ms. This one-asset,
three-correlated-view diffuse-only diagnostic is mixed and is not evidence of a
method gain, generalization, mobile performance, or a full-frame speedup. All
meshes passed the original one-float32-ULP source-boundary contract. See the
[dated result and reproduction artifacts](tools/mmtrain/POLYHAVEN_DIFFUSE_TEXTURE_D3D12_RECHECK_20261217.md)
and the [original loader diagnosis](tools/mmtrain/POLYHAVEN_TEXTURE_PROBE_LOADER_BLOCKER_20261217.md).

**Textured asset availability (2026-12-17):** the local Poly Haven cache has
57 UV-mapped glTF assets but only two with cached base-color textures. A
two-asset D3D12 follow-up is possible, but cannot serve as the required
multi-asset confirmation. See the [cache audit](tools/mmtrain/POLYHAVEN_TEXTURED_ASSET_CACHE_AUDIT_20261217.md).

**Fresh current-source quality recheck (2026-12-17):** the rebuilt `mmgeo`
binary produced byte-identical 50% cuts to the previous run, and a fresh
source-relative score plus independent verifier reproduced the same result:
against meshoptimizer, current ManyMesh lost 7.020 dB PSNR on average and lost
all four primary metrics on 14/14 exposed development assets. This confirms
the prior negative result applies to the current workspace source; it does not
validate a new method or held-out generalization. See the [build and quality
receipt](tools/mmtrain/CURRENT_SOURCE_QUALITY_RECHECK_20261217.md). A post-hoc
LPIPS supplement likewise found worse scores than meshoptimizer on 14/14 assets
(asset-bootstrap 95% CI for ManyMesh minus meshoptimizer
`[+0.00479, +0.01784]`); the QEM interval crossed zero. See the [protocol and
result](tools/mmtrain/CURRENT_SOURCE_LPIPS_SUPPLEMENT_20261217_RESULT.md).

The follow-up queue-correction build also audited the emitted graph structure:
across 14 assets, 1,637 nodes, and 1,596 child references, no child was shared
by multiple parents. These generated structures are forests, so they do not
provide evidence for a multi-parent DAG contribution. See the [graph audit]
(tools/mmtrain/STALE_QUEUE_PRIORITY_CORRECTION_20261217.md#hierarchy-structure-audit).

**Collapse-queue priority correction (2026-12-17):** stale priorities were
requeued after re-evaluation when neighboring triangle updates changed their
scores. The correction changed all seven exact-face meshes in the eligible
subset, but its paired 95% intervals crossed zero for PSNR, SSIM, FLIP, and
silhouette XOR; the corrected cut also remained behind meshoptimizer on all
reported primary image metrics. This is a queue correctness fix, not a quality
win or novel method. See the [paired result and reproduction
details](tools/mmtrain/STALE_QUEUE_PRIORITY_CORRECTION_20261217.md).

**Existing meshoptimizer-preference control (2026-12-17):** enabling the
already implemented `--prefer-meshopt 1` option preserved topology and source
boundaries on all 14 development assets, but only 4/14 reached the frozen exact
face budgets. Those four were worse than same-face meshoptimizer on PSNR, SSIM,
silhouette XOR, and coverage MAE. The all-asset eligibility gate failed, so
this option is closed without tuning; LDR-FLIP and GPU timing were not run.
The raw receipt audit independently confirmed the 4/14 eligible set and metric
means. See the [frozen protocol, result, and audit procedure](tools/mmtrain/PREFER_MESHOPT_MMGeo_SCREEN_20261217.md).

**Recent mesh-method prior-art recheck (2026-12-17):** SIGGRAPH Asia 2026's
ADELE combines adaptive Delaunay topology with differentiable mesh rendering;
SIGGRAPH 2026's DJM guides coarse base meshes with displacement-Jacobian
constraints. T2-Splat was already fully screened in the November prior-art
audit; its public implementation and reported 236 FPS standard-OpenGL export
on an M3 laptop sharpen the deployment comparison, but do not change the
novelty decision. The earlier full-text audit also found that DiffSimp already
propagates gradients through fixed-history QEM collapses to optimize the final
simplified mesh, so this is not a new architecture either. Geometry-plus-image-
recovery alone is occupied; no candidate is cleared. See the [bounded source
recheck](docs/manymesh/recent-mesh-rendering-prior-art-20261217.md) and the
[DiffSimp prior-art audit](docs/manymesh/siggraph-prior-art-screen-20261123.md#differentiable-simplification-and-deployed-mesh-objectives).
The full-text recheck also covers GTR-Mesh's adaptive SDF-shell reconstruction
and differentiable antialiased rasterizer; it narrows reconstruction-style
image-supervised topology claims but does not directly target source-mesh LOD.

**Error-region follow-up (2026-12-17):** on the same cached 14-asset renders,
50.2% of ManyMesh's excess RGB squared error over meshoptimizer lies in pixels
covered by both meshes, and 43.7% lies in source-covered pixels omitted by
ManyMesh. The deficit therefore includes both within-silhouette appearance or
geometry and missing source coverage; it is not explained by silhouette edges
alone. PNG coverage and PSNR were checked against every original per-view
receipt. This is a descriptive development-pool diagnostic, not a new method
or held-out result. See the [regional attribution](tools/mmtrain/CURRENT_SOURCE_ERROR_REGION_ATTRIBUTION_20261217.md).

**DAG interface error screen (2026-12-17):** on the corrected build's seven
exact-face assets, source-only coverage was not reliably concentrated near
visible internal cut interfaces: area-normalized enrichment averaged 1.54, but
its asset-bootstrap 95% interval `[0.89, 2.31]` crossed 1. The two-pixel band
covered 4.44% of image area and contained 3.35% of source-only RGB SSE. This
does not justify a boundary-specific method. See the [protocol and raw
receipt](tools/mmtrain/CURRENT_SOURCE_DAG_INTERFACE_ERROR_RESULT_20261217.md)
and the earlier [binary-mismatch preflight](tools/mmtrain/CURRENT_SOURCE_BOUNDARY_INTERFACE_PREFLIGHT_20261217.md).

**Source-only contour localization (2026-12-17):** within those seven cuts,
99.56% of source-only RGB SSE was within two pixels of the filled source
silhouette's outer contour (asset-bootstrap 95% interval `[99.15%, 99.90%]`);
no omissions were deeper than four pixels from either outer or enclosed-hole
contours. This localizes the missing-coverage component; it does not clear a
silhouette algorithm. Existing contour-weighted simplification remains closed
after losing its matched quality/cost gate. See the [attribution result](tools/mmtrain/CURRENT_SOURCE_ONLY_CONTOUR_ATTRIBUTION_20261217.md)
and [contour control](tools/mmgeo/CONTOUR_AWARE_SIMPLIFICATION_SCREEN_20261205.md).
The source-led novelty recheck records why image-driven collapse and exact
silhouette correction are not new claims by themselves
([prior-art decision](tools/mmtrain/SOURCE_ONLY_CONTOUR_NOVELTY_RECHECK_20261217.md)).

**Shared-coverage geometry follow-up (2026-12-17):** across the same 14 assets,
ManyMesh has higher depth RMSE and face-normal angular error than meshoptimizer
on shared visible samples in 14/14 assets; depth RMSE is also higher than QEM
in 13/14. The depth/normal measurements are from the flat-normal diagnostic,
not Filament PBR, and do not alone explain the PSNR gap. See the [paired
results and limits](tools/mmtrain/CURRENT_SOURCE_SHARED_COVERAGE_GEOMETRY_20261217.md).

**Source-normal transfer counterfactual (2026-12-17):** keeping ManyMesh's
geometry, depth and coverage fixed while substituting the source's visible
face-normal shading at shared samples reduced mean per-asset SSE by 41.68%
(95% asset interval [36.49%, 46.94%]); shared-coverage SSE fell 77.34%.
PSNR/SSIM/FLIP improved on all 14 exposed assets. This is a non-deployable
upper-bound oracle, not a method or performance result. A repository preflight
found prior fixed-geometry source-area normal-moment transfer on three assets
and exact-position source-normal copying in the sidecar audit; those controls
were mixed/negative. Do not repeat transfer as a novelty candidate. The oracle
still bounds the shading opportunity, while a next method must change the mesh
search operation or representation and survive a mechanism-level prior-art
gate. See the [protocol and raw data](tools/mmtrain/CURRENT_SOURCE_NORMAL_TRANSFER_COUNTERFACTUAL_20261217.md),
the [older transfer result](tools/mmgeo/NORMAL_TRANSFER_ATTRIBUTION.md), and
the [sidecar audit](tools/mmtrain/STATIC_SIDECAR_ATTRIBUTE_UPGRADE_20261214.md).

**Oracle versus equal-face meshoptimizer (2026-12-17):** paired auditing shows
the source-normal oracle is **-4.611 dB PSNR** (95% asset interval
[-7.679, -2.253], wins 2/14), but **+0.005104 SSIM** (wins 8/14) and
**-0.004254 LDR-FLIP** (wins 13/14). The reference, face counts, and 12 views
per asset are hash-checked. Metrics disagree, and the oracle is not deployable;
this is a diagnostic, not a normal-transfer win. Any future method needs a
predeclared primary metric plus floors for the others. See the [paired audit
and complete per-asset table](tools/mmtrain/CURRENT_SOURCE_ORACLE_VS_MESHOPTIMIZER_20261217.md).

**Source-surface vertex-normal transfer (2026-12-17):** exact closest-triangle
mapping and barycentric normal interpolation did not recover the oracle's
benefit. Against native ManyMesh normals, FLIP improved on 7/14 assets, while
PSNR fell 0.880 dB and SSIM fell 0.001267 on average; the predeclared gate
failed. Applied equally to ManyMesh and meshoptimizer, the ManyMesh cut still
lost 3.009 dB PSNR and 0.004712 SSIM, with no resolved FLIP win. Close this
known baseline without tuning; it is not a new architecture. See the
[protocol and full result](tools/mmtrain/SOURCE_SURFACE_NORMAL_TRANSFER_20261217_RESULT.md).

**Group-profile follow-up (2026-12-17):** a corrected read of the 14-asset
logs separates successful simplify calls from internal target-backoff attempts.
Their associations with the meshoptimizer PSNR gap are mixed, and rejection
counters are not causal evidence for any one gate. This post-hoc diagnostic
does not clear a new method or justify relaxing topology, boundary, geometry,
or lock constraints. See the
[diagnostic and reproducible extraction](tools/mmtrain/CURRENT_SOURCE_GROUP_REJECTION_ASSOCIATION_20261217.md).

**Resolution-sensitivity recheck (2026-12-17):** the 14-asset matched-face
quality ordering remains unfavorable to ManyMesh at 256, 512, and 1024 square
pixels. Against meshoptimizer, ManyMesh loses 6.823鈥?.191 dB PSNR on average;
asset-bootstrap intervals exclude zero for all five metrics at all three
scales, with 0/14 wins for each metric. The 256-pixel comparison exactly
replayed the prior per-view report. This rules out the low resolution as the
main explanation for the quality gap, but it is still a software-raster
development check and not a new algorithm or GPU result. See the [resolution
screen](tools/mmtrain/CURRENT_SOURCE_RESOLUTION_SENSITIVITY_20261217.md).

**Silhouette-topology persistence screen (2026-12-17):** adding persistence
descriptors for multi-view silhouette components to image-loss simplification
does not currently define a new solver operation or guarantee. *Silhouette
Mapping* already samples view space adaptively and handles silhouette topology
changes; FastMesh already uses view-dependent silhouette preservation during
simplification. This metric/constraint substitution is not cleared as a new
algorithm. See the [prior-art screen](tools/mmtrain/SILHOUETTE_TOPOLOGY_PERSISTENCE_NOVELTY_SCREEN_20261217.md).

**Image-loss plus cluster-DAG simplification prior-art check (2026-12-15):**
the image objective, differentiable fixed-history simplification, topology
updates, and legal cluster DAGs all have direct prior art. The searched sources
did not settle whether a specific solver operation over locked-boundary legal
cuts is new; that gap alone is not a novelty claim. No candidate is cleared.
See the [source audit](docs/manymesh/cluster-dag-image-loss-prior-art-audit-20261215.md).
The full text of the newly published Gaussian-splat HLoD paper was also
checked: joint photometric hierarchy optimization and local screen-space
traversal are now direct recent prior art. A mesh-specific contribution must
therefore be a distinct topology mechanism or guarantee, not merely the same
hierarchical training recipe over triangles.

**Fresh candidate screen (2026-12-15):** mesh error diffusion already has a
published application to vertex-subset selection for simplification. The
broader idea of combining image-loss simplification with a super-resolution
prior also overlaps appearance-driven mesh simplification and multi-view
super-resolution texture optimization; simply changing the loss to an
upscaled image is not a new architecture. Joint spatial-temporal mesh
decimation also appears in a pending patent publication, so multi-frame loss
alone does not establish novelty. No candidate passed this screen.
See the [operation-level audit](tools/mmtrain/TOPOLOGY_OPERATION_PRIOR_ART_SCREEN_20261215.md#follow-up-error-diffusion-and-super-resolution-compensation-2026-12-15).

The cluster-level mesh decoder plus neural geometry-image super-resolution is
also not cleared as a new architecture. Gao et al.'s WACV 2026 method already
uses optimal-transport geometry images, mipmapped LOD, and a one-pass CNN to
reconstruct a triangle mesh. Its target is geometric reconstruction rather
than rendered-view loss, but adding ManyMesh cuts or a new loss alone is not a
solver distinction. See the [full-text recheck and limits](tools/mmtrain/CLUSTER_RESIDUAL_DECODER_PRIOR_ART_RECHECK_20261216.md).
The narrower CPU-decoded per-cluster latent proposal also overlaps Neural
Progressive Meshes (SIGGRAPH 2023), which already sends progressive per-face
features to a client-side mesh decoder; ARMesh (NeurIPS 2025) further covers
coarse-to-fine mesh generation. CPU decode is demonstrated in the former, but
its reported 6.93 s for 400-to-25,600 faces does not establish low-resource
latency. See the [decoder prior-art recheck](MANYMESH_LEARNED_LOD_RESEARCH.md#per-cluster-latent-decoder-prior-art-recheck-2026-12-19).

A separate strong baseline for textured assets is Liu, Zhang, and Yuksel's
2025 TOG method for simplifying textured meshes in the wild. It handles
non-manifold/multi-component geometry as a simplicial 2-complex and transfers
surface texture through collapse history, with a no-texture-bleeding guarantee.
It does not optimize rendered-view image loss, so it does not resolve the
algorithm question; a future PBR-quality comparison should include it where
its input/output contract is applicable. A third-party TypeScript port surfaced
in the search, but it is not an author reproduction. See the [paper](https://doi.org/10.1145/3763277)
and [port status](https://github.com/illusioneering/textured-mesh-simplification).

**Virtual-edge compatibility recheck (2026-12-17):** in the port's 14-asset
screen, four inputs generated virtual edges and none passed the exact-face,
topology, and source-boundary gates. The eight image-ranked outputs generated no
virtual edges, so that ranking does not test the paper's defining multi-component
operation. A separately frozen 12-asset Thingi10K follow-up could not start:
Thingiverse returned HTTP 403 and the pinned Hugging Face mirror was unreachable
from WSL. This is a network-blocked experiment, not a negative algorithm result.
See the [compatibility audit](tools/mmtrain/WILD_MESH_BASELINE_RESULT_20261217.md#follow-up-implementation-conformance-audit)
and [frozen follow-up protocol](tools/mmtrain/THINGI10K_VIRTUAL_EDGE_SCREEN_PROTOCOL_20261217.md).

Paired residual bounds and certified upscaler edit evaluation are already
closed in the [paired abstract-render screen](tools/mmtrain/PAIRED_ABSTRACT_RENDER_SIMPLIFICATION_HYPOTHESIS_20261214.md)
and [activation-certified upscaler search](tools/mmtrain/ACTIVATION_CERTIFIED_UPSCALER_EDIT_SEARCH_HYPOTHESIS_20261214.md).
The newly considered fixed-spatial-upscaler variant added no distinct solver
operation, so it has been discarded rather than tracked as a separate
candidate.

Jointly partitioning continuous raster and ReLU upscaler events was closed as
impractical in its direct form. A synthetic integral matched dense sampling to
`7.5e-12`, but the first ReLU layer of the existing 20k-parameter Monkey CNN
had 309,108 distinct threshold crossings on a proxy path between two views.
That is not actual camera-path evidence, but it warns that exact event
enumeration will be too dense without a new aggregation mechanism. See the
[screen and stop decision](tools/mmtrain/JOINT_RASTER_ACTIVATION_EVENT_INTEGRATION_HYPOTHESIS_20261215.md).
Factoring that event set into local CNN receptive fields was also screened: it
reduced the sampled local first-layer event count to a mean of 67 per output,
but only by applying ordinary convolution locality and ReLU line partitioning;
it does not define a new mesh-search algorithm. See the
[local factorization screen](tools/mmtrain/LOCAL_RECEPTIVE_FIELD_EVENT_FACTORIZATION_SCREEN_20261215.md).

**Gate-witness hypergraph partitioning closed (2026-12-15):** the proposal
duplicates the repository's earlier witness-directed repartition candidate;
the hypergraph representation did not establish a new operation or guarantee.
The current-source regroup screen had 0/3 qualifying assets. The synthetic
four-child score probe is not mesh evidence. See the
[closure record](tools/mmgeo/GATE_WITNESS_HYPERGRAPH_PARTITION_HYPOTHESIS_20261215.md)
and the [original screen](tools/mmgeo/QUALITY_GATE_PARTITION_NOVELTY_SCREEN_20261117.md).

**Current-source matched-face quality correction (2026-12-16):** all 14
reused assets are now compared at each ManyMesh cut's realized face count;
fresh preserve-border QEM and meshoptimizer `LockBorder` controls were built at
those exact counts. Every pair passed face-count, topology, and source-boundary
checks. Against meshoptimizer, current ManyMesh lost on all four primary image
metrics: -7.020 dB PSNR (95% asset-bootstrap CI [-9.783, -4.935]), -0.01327
SSIM, +0.005598 LDR-FLIP, and +0.001037 silhouette XOR; each interval excludes
zero in the unfavorable direction, and current ManyMesh was better on 0/14
assets for every metric. Against QEM, mean PSNR was -3.825 dB (CI [-5.356,
-2.023]) and silhouette XOR was +0.000718 (CI [+0.000031, +0.001253]); SSIM
and FLIP intervals cross zero. This is stronger negative development evidence,
not a new method, held-out result, or hardware-performance measurement. See the
[14-asset result and independent audit](tools/mmtrain/CURRENT_SOURCE_ACTUAL_FACE_QUALITY_SCREEN_20261216.md)
and the earlier [coordinate-frame screen](tools/mmtrain/CURRENT_SOURCE_MMGeo_QUALITY_SCREEN_20261215.md).

**Raster-separator DP is not advanced as a new algorithm (2026-12-15).** The
idea of factoring exact rendered cut states across screen-space separators
would need to beat the existing per-pixel cut DP and global render-signature
quotient. The former already propagates per-pixel reachable states; the latter
tested exact joint signatures and exceeded its state cap on a 55-node subtree.
Using variable elimination/tree decomposition as the solver is a generic
factorization and is not, by itself, a new graphics algorithm. Reopen only if a
mesh-specific interface state and ordering rule provide a distinct exact
operation and materially reduce state count on a real graph. No implementation
or image experiment was run. See the [cut-DP results](tools/mmtrain/CUTWISE_VISIBILITY_REACHABILITY_DP_HYPOTHESIS_20261214.md)
and [signature-quotient screen](tools/mmtrain/JOINT_VIEW_RENDER_SIGNATURE_QUOTIENT_SCREEN_20261214.md).

**Generic graph-cut optimization of rendered mesh loss is closed (2026-12-15).**
Even a one-pixel 2x-MSAA coverage example violates the binary submodularity
condition required for the standard s-t-cut global optimum; manifold and
connectivity constraints add further higher-order structure. Reopen only with
a restricted image-loss surrogate whose submodularity is proven and whose
mesh-quality/cost benefit is measured. See the [counterexample and decision]
(tools/mmtrain/RENDER_LOSS_SUBMODULARITY_SCREEN_20261215.md).

**Coincident-position normal merging failed its topology pre-screen
(2026-12-15).** The angle-clustered candidate reached 6,207 referenced vertex
records, but increased boundary edges from 298 to 1,184 and face components
from 15 to 36 versus exact-position welding. It was excluded before rendering;
there is no quality or timing result for it. See the [local hardware and
topology recheck](tools/mmtrain/LOCAL_IRIS_XE_IMAGE_COST_RECHECK_20261215.md).

## Open design question: what should the new algorithm change?

**Image-Optimal Critical-Pair Completion (ICPC) closed at its synthetic
mechanism gate (2026-12-15).** The octahedron and icosahedron screens found 48
and 240 non-commuting ordered collapse pairs, respectively; every one changed
the surviving vertex set, and none had a same-budget edge-flip join. Reintroducing
and removing vertices to join these paths is the established vertex-teleport
operation. No image-quality or performance result exists. Do not reopen ICPC
under another name. See the [preflight result]
(tools/mmtrain/ICPC_CRITICAL_PAIR_PREFLIGHT_20261215.md) and [hypothesis
closure](tools/mmtrain/IMAGE_OPTIMAL_CRITICAL_PAIR_COMPLETION_HYPOTHESIS_20261215.md).

**Image-optimal collapse placement with generic branch-and-bound was closed
before implementation (2026-12-15).** Image-driven collapse scoring and
continuous image-loss vertex optimization are established; the repository also
already has constrained raster placement and a swept-support bound proposal.
No placement-specific useful bound or quality-cost advantage was established.
See the [preflight decision](tools/mmgeo/IMAGE_OPTIMAL_COLLAPSE_PLACEMENT_HYPOTHESIS_20261215.md).

**Exact raster-event search along a collapse edge was also closed as a
standalone novelty claim (2026-12-15).** Its three parts overlap with
time-continuous triangle rasterization, one-dimensional collapse placement,
and image-driven collapse selection. It could be a useful implementation
technique, but no distinct solver guarantee for ManyMesh was identified. See
the [prior-art screen](tools/mmgeo/RASTER_EVENT_COLLAPSE_PLACEMENT_SCREEN_20261215.md).

**Two-dimensional raster-event vertex placement recheck (2026-12-19).** The
2026-12-15 toy result was invalid: it transformed the fan boundary but not the
moving vertex/reference. The corrected complete-strata solver covers 7,538
open cells, 15,295 edges, and 7,724 vertices, with a computed `1.39e-11`
lower/upper objective gap on that toy (conditional on the floating-point
arrangement; not an interval-arithmetic proof). It beats an 81x81 grid's
objective by 7.44%, but takes 20.3x as long. This is not a real-mesh quality
or performance result and does not establish novelty; exact parameter-space rasterization and
image-driven vertex fitting are close prior art. Keep this as an exploratory
mechanism only. See the [corrected protocol and receipt](tools/mmgeo/TWO_DIMENSIONAL_RASTER_EVENT_PLACEMENT_SCREEN_20261215.md#follow-up-corrected-camera-transform-and-complete-strata-2026-12-19).

**Visual-driven global mesh processing is also established prior art.** Chu et
al. (ACM TOG 2019) score patches by rendered depth differences with and
without each patch, remove visually redundant patches iteratively, and then
use an ILP for manifold patch connections. This is targeted at redundant or
intersecting man-made geometry, but rules out broad claims for image-scored
patch deletion plus global connectivity optimization. See the [full-text
prior-art update](docs/manymesh/cluster-dag-image-loss-prior-art-audit-20261215.md#follow-up-visual-driven-global-mesh-processing-2026-12-15).

The missing contribution is a new mesh-search operation or guarantee that improves
the image-quality / geometry-cost frontier on held-out assets. A new perceptual
loss, another collapse ranker, differentiable fitting on a fixed collapse history,
or moving the same optimizer into the cluster DAG is not enough. Those families
overlap with published image-driven simplification, DiffSimp, learned mesh
simplification, and the closed ManyMesh multi-cut, raster-factor, and topology-search
experiments. Cross-asset MLP ranking also failed to transfer reliably in the
existing held-out study ([results](MANYMESH_LEARNED_LOD_RESEARCH.md#10-causal-prediction-with-whole-asset-holdout)). A newly checked Tencent patent publication also describes topology-based regional importance, per-region mesh-reduction budgets, and visual-quality/performance acceptance thresholds. These cannot be presented as ManyMesh's new architecture; the exact solver-level distinction remains unresolved ([prior-art audit](docs/manymesh/differentiable-mesh-prior-art-recheck-20261214.md#patent-family-check-topology-aware-regional-budget-allocation)).

TopoRefine is another direct architecture prior: its public model jointly
predicts local vertex counts and positions before rebuilding connectivity.
Adding image loss to that learned topology-allocation architecture is not by
itself a novelty claim. The paper does not target rendered-image quality or
authored-mesh simplification, so the exact objective/task remains open, but no
solver-level contribution has yet been established
([prior-art analysis](docs/manymesh/differentiable-mesh-prior-art-recheck-20261214.md#toporefine-design-implication)).
The full-text check of SIGGRAPH 2024's Neural Geometry Fields for Meshes also
closes the broad patch-field + coordinate-MLP + image-fitting architecture;
the 2026 NGF follow-up further rules out skip-connected MLPs plus triangle
quality regularizers as a fresh architecture pitch. Transferring the
representation to cluster levels is insufficient by itself.
No solver distinction or SIGGRAPH-ready candidate is established
([audit](docs/manymesh/differentiable-mesh-prior-art-recheck-20261214.md#full-text-check-neural-geometry-fields-already-fit-image-optimized-mesh-patches)).
Rendered-image-guided adaptive remeshing is also established by Palfinger's
per-iteration remeshing and DMesh's differentiable connectivity; 鈥渏ointly fit
images while changing triangles鈥?is not a distinct method
([audit](docs/manymesh/differentiable-mesh-prior-art-recheck-20261214.md#full-text-follow-up-image-loss-driven-remeshing-is-established)).
The explored cross-view optimal-transport variant is also closed for now:
OT-based image matching, 2D mesh simplification, and source-to-output surface
maps are each established, while no distinct joint solver operation was
specified ([audit](docs/manymesh/differentiable-mesh-prior-art-recheck-20261214.md#follow-up-rejection-cross-view-optimal-transport-fitting-is-not-yet-a-distinct-solver)).

The unresolved research task is to identify and test a specific legal mesh
operation or representation that lets exact rendered-image feedback find a
better same-face mesh than QEM and meshoptimizer, without losing topology,
material boundaries, or performance. The project will develop and screen that
algorithmic distinction; it will not rely on the user to supply the design.
**Preliminary node-fission screen (2026-12-17):** duplicating a shared DAG
cluster into parent-context-specific copies is currently only selective DAG
unfolding; no distinct legality rule, solver, or guarantee has been specified.
Recent multiresolution work already relies on shared-child DAG cuts, while
HLOD ASAP gives neighboring clusters separately progressive boundary portions.
This idea is not cleared as a new architecture. Reopen it only with a precise
fission rule that changes the legal search or proves a mesh-specific property,
then test its quality/byte/runtime trade against the unfissioned DAG. See
[multiresolution mesh rendering](https://www.cst.cam.ac.uk/~rkm38/pdfs/pettett2024_multiresolution_mesh_rendering.pdf)
and [HLOD ASAP](https://doi.org/10.1111/cgf.70380).
The proposed cross-LOD "image-error debt" state is also closed as a novelty
candidate: it adds no legal edit, state update, search reduction, or guarantee
beyond established hierarchy-aware image fitting and accumulated mesh error.
See the [mechanism screen](docs/manymesh/cluster-dag-image-loss-prior-art-audit-20261215.md#follow-up-cross-lod-image-error-debt-proposal-2026-12-15).
The view-sphere silhouette-event constraint is also not cleared: view-dependent
silhouette/genus simplification and aspect-graph events are established, while
the proposed persistence-filtered cluster-DAG combination has no new edit rule
or guarantee yet ([source screen](docs/manymesh/cluster-dag-image-loss-prior-art-audit-20261215.md#follow-up-view-sphere-silhouette-event-constraints-2026-12-15)).
The joint topology-edit / collision-safe image-loss candidate was closed before implementation. DMesh++ combines image-supervised topology changes with self-intersection-free mesh construction; ExMesh combines image losses with split/merge updates; Palfinger's 2022 inverse-rendering method remeshes during every optimization iteration; PaMO combines simplification with safe projection. The remaining fixed-budget/source-mesh or cluster-DAG distinction is not enough for a new-architecture claim ([prior-art decision](tools/mmtrain/RENDER_CONSTRAINED_SAFE_EDIT_HYPOTHESIS_20261215.md#prior-art-decision)). The counterfactual render-response edge network was also closed before implementation: Lindstrom鈥揟urk already use local image updates for collapse costs, and the repository has an exact depth-aware local evaluator with no demonstrated unmet scale gap for a learned surrogate ([CRREN decision](tools/mmtrain/COUNTERFACTUAL_RENDER_RESPONSE_EDGE_NETWORK_HYPOTHESIS_20261215.md#follow-up-prior-art-and-feasibility-decision)). No algorithm candidate is currently cleared; continue discovery for a distinct solver operation, representation, or guarantee.

**Transient-Singularity Bridge Simplification closed (2026-12-15).** Its
temporary non-manifold contractions followed by cutting singularities into
manifold components are already present in topology-changing progressive-mesh
work. Adding image-loss ranking does not distinguish the solver. No code or
experiment was run. See the [prior-art decision](tools/mmtrain/TRANSIENT_SINGULARITY_BRIDGE_SIMPLIFICATION_HYPOTHESIS_20261215.md#prior-art-decision).

**VDBE closed at prior-art screen (2026-12-15).** Its core operation, pairing an edge collapse and edge split to move fixed mesh capacity between regions under rendered-image guidance, is Lindstrom-Turk's 2000 "vertex teleport." Source witnesses and DAG legality do not currently establish a distinct solver. No implementation or experiment was run. [Closure and source audit](tools/mmtrain/VISIBILITY_DEFICIT_BUDGET_EXCHANGE_HYPOTHESIS_20261215.md#prior-art-decision-closed). Continue searching for a different solver operation or guarantee; do not reopen VDBE through terminology or constraint changes alone.

**ICBEC was closed at the prior-art gate (2026-12-15).** Pairing image-guided
split/collapse edits into a fixed-budget transaction does not provide a distinct
solver primitive beyond known image-driven edge operations and image-supervised
split/merge optimization. No experiment was run. The [closure record](tools/mmtrain/IMAGE_CONDITIONED_EDIT_CYCLE_HYPOTHESIS_20261215.md)
archives the specific formulation; algorithm discovery remains open.

**Continuation-dominance pruning screen closed as a novelty candidate
(2026-12-15).** A Monkey subtree screen used each state's exact
per-pixel squared-coverage response to every possible future OR mask to prune
states safely. It reduced 19,765 exact root states to 36 and 520,828 candidate
combinations to 140, while preserving all 560 at-most-face-budget silhouette
frontier values. Against the production cut at the same or lower face cap, the
best exact search state improved this restricted two-view binary-silhouette
PSNR by only 0.0625 dB. The pruning rule is a domain-specific instance of
established Bellman-compatible state/Pareto dominance, so it is retained as a
research optimization, not advanced as a new architecture. It is not a
meaningful perceptual win: one development asset, two orthographic views, no
depth/shading/FLIP, and no equal-time baseline. The earlier real-graph
CVR-DP image measurements are superseded because they used the wrong OBJ to
MMB vertex ordering. See the [corrected experiment and prior-art boundary]
(tools/mmtrain/CONTINUATION_DOMINANCE_CUT_DP_SCREEN_20261215.md).

**Recent prior-art boundary:** SIGGRAPH 2026 ALPS already alternates
image/generative-guided 2D mesh optimization with periodic QEM simplification.
It is not 3D authored-asset cluster-DAG simplification, but the generic
"image loss + optimize geometry + simplify to change topology" architecture is
not new ([full-text audit](docs/manymesh/differentiable-mesh-prior-art-recheck-20261214.md#siggraph-2026-full-text-follow-up-alps-and-periodic-image-guided-simplification)).

**Medial-axis image-loss simplification was screened and not advanced
(2026-12-15).** Existing work already removes medial parts, contracts medial
edges with surface correspondence, preserves thin features, and bounds
geometric reconstruction error. Ranking those edits by rendered loss is not a
distinct solver mechanism. No experiment was run; discovery remains open. See
the [prior-art and algorithm screen](tools/mmtrain/MEDIAL_AXIS_IMAGE_LOSS_NOVELTY_SCREEN_20261215.md).

**Candidate-triangle global image selection was closed at the novelty gate
(2026-12-15).** Differentiable Surface Triangulation already optimizes soft
inclusion over candidate triangles with arbitrary differentiable objectives
and 3D boundary-constrained patches; Neural Mesh Simplification predicts
candidate output triangles; image-driven mesh optimization changes
connectivity under rendered loss. Exact face count and ManyMesh DAG legality
do not make their composition a new architecture. No implementation or image
experiment was run. [Screen](tools/mmtrain/CANDIDATE_TRIANGLE_COMPLEX_IMAGE_SELECTION_SCREEN_20261215.md).

**Legal-cut Shapley attribution is not advanced as an algorithm candidate
(2026-12-15).** Averaging rendered marginal gains over legal refinement orders
would add a cooperative-game attribution rule, but the repository already has
both marginal-collapse-error scoring and cumulative exact rendered-delta
selection. No new mesh state transition, representation, or guarantee was
identified. Shapley values are a general contribution-allocation rule, and
view-dependent LOD already ranks hierarchy nodes by their visual error; applying
the attribution rule to those legal cuts is not itself a graphics solver
contribution. Reopen only if it produces a distinct legal-cut search operation
and beats those existing controls at equal evaluation cost. See
[`prepare_collapse_priority.py`](tools/mmtrain/prepare_collapse_priority.py),
the [cumulative-render result](tools/mmgeo/FRAGMENT_TRANSACTION_RESULTS.md#exact-face-meshoptimizer-head-to-head-2026-12-15),
the [FastMesh view-dependent LOD method](https://www.ifi.uzh.ch/dam/jcr%3Affffffff-82b7-d340-ffff-ffffa65fb649/FastMeshIEEE.pdf),
and [current experiment gates](MANYMESH_NEXT_EXPERIMENT_GATE.md).

**AA-coupled collapse batches remain unproven (2026-12-15).** On a frozen
Monkey frame, filtered pairwise loss terms did not change the best legal
three-edit batch across 12,215 vertex-disjoint choices. This is a single-view
coverage/depth proxy screen, not a hardware-AA or quality result. See the
[screen and raw receipts](tools/mmtrain/VFJCS_AA_PAIRWISE_BATCH_SCREEN_20261215.md).

## What the evidence says

| Finding | Scope and limit |
|---|---|
| **The quality gap spans frequency bands** | On the reused 14-asset flat-normal screen, exact residual decomposition found ManyMesh above meshoptimizer in low-frequency (+6.245), high-frequency (+20.658), and cross-term (+7.638) core MSE at equal faces; paired 95% asset-bootstrap intervals excluded zero for all three. A fresh rerender reproduced all 672 PNG hashes and the complete quality report byte for byte. This is exposed development data and does not identify a new algorithm. Frequency weighting alone is not supported as the fix. [Frequency analysis](tools/mmtrain/POLYHAVEN_14_FREQUENCY_CROSS_TERM_20261215.md) and [render replay audit](tools/mmtrain/POLYHAVEN_14_RENDER_REPLAY_AUDIT_20261215.md) |
| **閳?.97 dB vs. QEM; 閳?.15 dB vs. meshoptimizer** | Frozen 50% cuts on 14 Poly Haven assets, exact face counts, full-source reference. All-metric margins passed on 1/14 assets vs. QEM and 0/14 vs. meshoptimizer. LDR-FLIP and post-hoc LPIPS also favor meshoptimizer. Software-raster quality screen; no hardware cost. [Protocol and results](tools/mmtrain/POLYHAVEN_14_ASSET_QUALITY_PRESCREEN_20261213_PROTOCOL.md) 璺?[FLIP](tools/mmtrain/POLYHAVEN_14_ASSET_QUALITY_PRESCREEN_20261213_FLIP_RESULT.md) 璺?[LPIPS](tools/mmtrain/POLYHAVEN_14_LPIPS_SUPPLEMENT_20261213_RESULT.md) |
| **Same-face quality can pass while rendering is slower** | On three development assets, one ManyMesh cut passed the four image margins against meshoptimizer under its emitted normals and gained +0.232 dB mean PSNR. It was 12.9% and 14.0% slower in two Iris Xe/D3D12 repeats; an alternate normal policy failed the quality margin. [Result](tools/mmtrain/SAME_LOADER_MMGEO_MESHOPT_SCREEN_RESULT_20261214.md) |
| **Source-residual exchange is dominated by meshoptimizer** | On the same three calibration views, the 5,290-face exchange improved its ManyMesh cut by +0.097 dB PSNR but trailed same-face meshoptimizer by 21.386 dB; SSIM, gray FLIP and silhouette XOR also favored meshoptimizer. The 7,934-face meshoptimizer control failed strict topology eligibility and was excluded. This closes the tested exchange configuration, not the broader search for a new method. [Protocol, checks and result](tools/mmtrain/NODE_EXCHANGE.md#matched-face-meshoptimizer-diagnostic-2026-12-13) |
| **Cutwise minimax fitting did not improve the image-quality frontier** | On one reused Thingi10K asset, the max-relative-cut objective lowered its training surrogate from 1.0 to 0.784, but its worst held-out LDR-FLIP was 0.008170 versus 0.007970 for the paired equal-mean fit; it also lost to fitted meshoptimizer/QEM controls at all three face budgets. The topology, boundary, displacement and orientation guards passed. This closes the tested objective on this asset; no GPU frame time or asset transfer was measured. [Protocol and paired result](tools/mmtrain/CUTWISE_MINIMAX_FIT_RESULT_20261213.md) |
| **Initial cut gradients agree weakly and are not pairwise opposed** | On 16 training views of Thingi10K 84736, pairwise cosine similarity across three cuts was 0.100閳?.392. The summed-gradient norm was 25% of the sum of norms, with 6.5閳?8.6% of shared vertices showing opposed per-vertex components. PCGrad-style projection would not act on these positive global dot products at initialization. This is one initial point, not an explanation of the failed fit. [Gradient diagnostic](tools/mmtrain/MULTICUT_GRADIENT_CONFLICT_RESULT.md) |
| **Conflict-driven vertex copying failed its image-quality gate** | On one reused development asset, the frozen 16-copy fit slightly improved FLIP over the shared fit on all three cuts, but fitted meshoptimizer/QEM controls won PSNR, SSIM, and FLIP at every matched face count. The candidate is closed; it did not rewrite a shared DAG or establish novelty. [Protocol and result](tools/mmtrain/CUT_CONFLICT_DAG_COPY_FIT_RESULT_20261214.md) 路 [Gradient pre-screen](tools/mmtrain/GRADIENT_CONFLICT_PARTITION_PRESCREEN_20261214.md) |
| **Equal cut-gradient fitting failed** | Recomputed against mean fits using the same seam-pair locks, unit-normalizing each cut's gradient improved held-out FLIP at 1/3 budgets for both independent and joint pairing. Both variants trailed meshoptimizer/QEM on PSNR and FLIP at all budgets. [Result](tools/mmtrain/EQUAL_CUT_GRADIENT_RESULT.md) |
| **PCGrad did not resolve the shared-fit regressions** | Across the eight-step mean fit, only two of twelve cut-pair comparisons had negative global gradient cosine. PCGrad improved held-out FLIP over same-lock mean fitting at only 1/6 budget/layout cells. [Result](tools/mmtrain/PCGRAD_MULTICUT_RESULT.md) |
| **Upscaling has not repaired the tested cuts** | The frozen 0.75-scale FSR1/SGSR1 settings failed image margins on Bronze. On 720p Monkey, FSR1 worsened all four image metrics and was 6.0% slower than native meshoptimizer at the same face count. These results cover only the tested settings and hardware. [Common-color recheck](tools/mmtrain/UPSCALE_COMMON_COLOR_RECHECK_20261213.md) |
| **A narrow exact-image performance signal exists** | With 576 repeated instances, preloaded directional visibility lists saved 10.0閳?8.1% wall time on one fixed camera path and matched all 64 captured frames exactly. A +15鎺?orientation transfer failed the two-asset gate. This is a limited desktop result with substantial prior art, not a general LOD method. [Protocol and results](tools/mmgeo/TEXTURED_SAMPLE_CULL_20261212.md#pixel-lookup-repeated-use-confirmation-2026-12-13) 璺?[Rotated-view screen](tools/mmgeo/TEXTURED_SAMPLE_CULL_20261212.md#rotated-view-transfer-screen-15-degrees-2026-12-13) |
| **Cumulative image scoring beats Corner inside a restricted pool, but costs more** | In a 24-edit continuation, all six Monkey and Pirate fixed-view outputs reached identical 48-face reductions; filtered coverage/depth SSE fell to 0.000535脳 and 0.183脳 the Corner-order means, respectively. Cumulative search took 2.22脳 and 3.24脳 longer. Torus produced no equal-budget pair. Each camera was optimized separately; this is neither full-color perceptual quality nor multi-view/held-out evidence, and image-driven simplification is established prior art. At the same face counts, meshoptimizer beat cumulative scoring on all 12 eligible views, so this restricted-pool gain is not evidence of a new method. [Scope, commands, baseline comparison, hashes, and raw outputs](tools/mmgeo/FRAGMENT_TRANSACTION_RESULTS.md#exact-face-meshoptimizer-head-to-head-2026-12-15) |
| **CPU functionality is verified; hardware/mobile gates are not** | The current WSL ManyMesh suite reports 116 passed, 1 optional HTTP test skipped, and 0 failed of 117. On 2026-12-15, `compute_test` passed 6 OpenGL tests with its Vulkan-only barrier test skipped, and all 7 Vulkan tests passed; both used llvmpipe software rendering. These results do not establish an image-quality win or hardware/mobile performance. [Build and test receipt](tools/mmtrain/LOCAL_WORKSTATION_VERIFICATION_20261214.md) |

**STMW texture-transfer quality-only check (2026-12-15):** the pinned
third-party port's 940-face Bronze output can be raster-scored despite its
source-boundary mismatch, but it is far outside the meshoptimizer image
quality on the three frozen views: -8.820 dB mean PSNR and 6.75x mean LDR-FLIP.
It remains excluded from the legal cluster-DAG comparison; this is not a
finding about the authors' method or evidence for a new algorithm. [Details and
raw receipt](tools/mmgeo/STMW_TEXTURED_QUALITY_ONLY_ADDENDUM_20261215.md).

## How quality and cost are measured

For static rendered images, report LDR-FLIP with PSNR and SSIM; include silhouette/coverage error and sampled surface/normal deviation for geometry. LPIPS is a supplementary learned image metric, not a replacement for the others. For moving cameras, measure temporal stability and report per-frame or video metrics alongside aggregate values. No single metric is a universal pass threshold: every experiment must freeze its margins and references before scoring.

Compare quality first at matched face count, then compare complete GPU frame time at matched quality. Include CPU selection/preparation, upload, memory, and asset bytes when they are part of the method. Report per-asset results and uncertainty across assets, not across correlated frames alone. The current project gate requires a repeatable cost reduction and no violations of the declared image, topology, or boundary constraints.

## Current status

| Works | Does not work | Not measured |
|---|---|---|
| The CPU test suite passes as recorded above. The fixed-path visibility-list result is reproducible on its tested desktop setup. | No geometry or hierarchy candidate has passed both the image-quality and complete-cost gates against the strongest matched baselines. The tested upscalers did not rescue the tested geometry cuts. | Physical-phone performance and power, held-out confirmation of a new method, broad camera-path transfer, user preference, and a direct ManyMesh comparison against [Neural Image Space Tessellation (NIST)](https://arxiv.org/abs/2602.23754). NIST is an existing silhouette-refinement baseline; its paper reports 7.68 ms at 1080p on RTX 5090, while an authentic local comparison is currently unavailable because the checked public materials do not include code or weights. See the [reproducibility screen](tools/mmtrain/NIST_BASELINE_REPRODUCIBILITY_SCREEN_20261215.md). |

**Joint geometry--upscaler allocation was screened and closed (2026-12-14).**
The proposed residual-ownership graph would jointly assign image error to legal
mesh refinements or upscaler work, but *Automatic Mesh and Shader Level of
Detail* (TVCG 2023) already jointly allocates mesh and shader detail, while
neural prefiltering across LODs and geometry-guided super-resolution are also
published. The proposed graph adds generic factor/resource allocation, not a
distinct solver operation. No experiment was run. See the [closure record](tools/mmtrain/GEOMETRY_RECONSTRUCTION_EXCHANGE_HYPOTHESIS_20261214.md).

**Residual attribution (2026-12-14):** on the one `chinese_screen_panels`
408-face cell, matching ManyMesh's face allocation across four connected
components did not reproduce its image quality with meshoptimizer; the control
was strictly topology/boundary eligible but failed the PSNR margin on all three
views and silhouette margin on two. SSIM and gray LDR-FLIP also failed, but are
provisional because this run emitted a NumPy/SciPy compatibility warning. This
closes component-budget-only attribution for that cell. It is not a new
algorithm or generalization result. See the
[protocol and result](tools/mmgeo/PANEL_COMPONENT_BUDGET_ATTRIBUTION_RESULT_20261214.md).

**Fixed-chain transfer diagnostic (2026-12-14): stopped before image scoring.**
On the five Smithsonian assets, only 1/5 chain/control sets passed strict
topology and exact-face eligibility at the frozen 40閳?0% retention band. This is
a topology/budget exclusion; PSNR, SSIM, LDR-FLIP, silhouette error, and GPU time
were not measured. See the
[result](tools/mmgeo/SMITHSONIAN_FIXED_CHAIN_TRANSFER_RESULT_20261214.md).

The former 30-model Poly Haven confirmation pool has been exposed by prior scoring and is not untouched test data. Five newly preflighted Smithsonian meshes remain unscored development candidates, not a confirmation set. See the [asset-source audit](tools/mmgeo/SMITHSONIAN_CC0_ASSET_SOURCE_AUDIT_20261213.md) and [pool-exposure audit](tools/mmtrain/POLYHAVEN_CONFIRMATION_POOL_EXPOSURE_AUDIT_20261213.md).

## Next gate

The shared-tangent version of
[Global-Compensation Image Collapse](tools/mmtrain/GLOBAL_COMPENSATION_IMAGE_COLLAPSE_HYPOTHESIS_20261214.md)
is closed at its synthetic CPU mechanism gate: it tied direct image-delta
ranking against a candidate-specific linearized oracle on four legal edges.
The two-edge microcase ranked worse. This does not resolve image-loss
simplification generally, but no algorithm candidate is currently cleared for
implementation. See the [probe and decision](tools/mmtrain/GCIC_SHARED_TANGENT_PROBE_20261214.md).

The follow-up exact-visible-support screen found no vertex-disjoint triple
whose three edits changed a common sample in the frozen Monkey/frame-0 pool;
the prior six candidates overlapped only in conservative bounding boxes. This
closes that local higher-order VFJCS mechanism, with third-order loss and
ranking effects unmeasured because no triple qualified. See the
[protocol](tools/mmtrain/VFJCS_EXACT_OVERLAP_SCREEN_PROTOCOL_20261214.md) and
[result](tools/mmtrain/VFJCS_EXACT_OVERLAP_SCREEN_RESULT_20261214.md).

The proposed cut-adjoint collapse forest was withdrawn before implementation:
it composes DiffSimp's fixed-history simplification gradients with the
repository's already-tested shared multi-cut fitting and boundary-constrained
DAG work. That combination does not provide a distinct solver operation, and
the fitted variants have not beaten matched controls. No algorithm candidate
is currently cleared. The repository-wide
[prior-art recheck](docs/manymesh/differentiable-mesh-prior-art-recheck-20261214.md)
and [cut-coupled solver audit](tools/mmtrain/CUT_COUPLED_RESPONSE_BASIS_OPTIMIZER_HYPOTHESIS_20261214.md)
record the overlap.

**Learned image-delta ranking is not a new candidate.** The recently suggested
network that predicts image-quality changes for mesh edits overlaps the
repository's existing LOD-swap predictor, which trains an MLP from geometry,
visibility, and measured image-utility features. Published GNN-guided QEM
already predicts edge importance for collapses, while Neural Mesh
Simplification predicts simplified topology. Replacing the candidate type or
the training metric does not establish a new architecture. The proposal is
closed pending a different solver mechanism or guarantee; see the existing
[predictor design](tools/mmtrain/README.md#predicting-stable-swaps),
[GNN-QEM prior-art audit](docs/manymesh/differentiable-mesh-prior-art-recheck-20261214.md),
and [Neural Mesh Simplification](https://openaccess.thecvf.com/content/CVPR2022/papers/Potamias_Neural_Mesh_Simplification_CVPR_2022_paper.pdf).

**Normal-policy robustness is an evaluation requirement, not a new algorithm.**
The local study shows that normal generation can change matched-face rankings,
but appearance-driven simplification already jointly optimizes mesh shape and
shading models, including normal mapping and BRDF representations. Averaging or
taking the worst loss across normal policies would only change the objective;
no distinct solver or quality gain has been demonstrated. Any future method
must fix the normal operator before scoring and report sensitivity separately.
See the [normal-policy evidence](tools/mmgeo/NORMAL_POLICY_SENSITIVITY_20261209.md)
and [Appearance-Driven Simplification](https://research.nvidia.com/labs/rtr/publication/hasselgren2021diffmodeling/).

**REES closed before implementation.** Its strict state-equivalence rule either
reduces to generic memoization of non-conflicting collapse orders, already
covered by parallel progressive-mesh construction, or becomes unsound if it
merges states based only on the current image. No new solver operation or
scalable guarantee was established. The full-text review of SIGGRAPH 2026's
global discrete quad-dominant reduction confirms that global edge selection
alone is not a new contribution. See the [closure audit](tools/mmtrain/RASTER_EQUIVALENCE_CUT_DIAGRAM_HYPOTHESIS_20261214.md). The only
proposed [Cut-Coupled Raster-Factor Edit Solver](tools/mmtrain/CUT_COUPLED_RASTER_FACTOR_EDIT_SOLVER_HYPOTHESIS_20261214.md)
is closed as a duplicate extension of [VFJCS](tools/mmtrain/VISIBILITY_FACTORIZED_JOINT_COLLAPSE_HYPOTHESIS_20261214.md):
both globally solve exact raster factors over legal topology-edit choices, and
the real-mesh VFJCS screen found no tested higher-order signal. The patch
library and added DAG constraints do not justify reopening the same mechanism.
No factorizer prototype or quality experiment is active; continue source-led
discovery outside this closed line.

**Conditional Topology-Gain Simplification (CTGS) closed before implementation.**
Its proposed Jacobian-projected split score is a standard hierarchical-basis
enrichment rule applied to image fitting; adaptive mesh split/merge under
rendered losses is also established. It is not a new architecture and has no
quality result. See the [closure and prior-art audit](docs/manymesh/differentiable-mesh-prior-art-recheck-20261214.md#follow-up-closure-conditional-topology-gain-split-ranking-2026-12-14).
G-buffer-guided real-time super-resolution is established as well, so merely
feeding normals/depth/BRDF to a small reconstruction network is not a method
claim. No algorithm candidate is currently cleared; continue source-led
discovery rather than implementing CTGS.

The follow-up projected-anisotropic-QEM idea is also closed: screen-space
quadrics, anisotropic edge alignment, and camera-dependent mesh sizing already
exist. A multi-view sum of projected metrics needs a distinct solver property
before it can reopen as an algorithm. See the [prior-art comparison](docs/manymesh/differentiable-mesh-prior-art-recheck-20261214.md#follow-up-rejection-projected-anisotropic-qem-is-not-a-new-direction).

The [Temporal-Adjoint Mesh Editing hypothesis](tools/mmtrain/TEMPORAL_ADJOINT_MESH_EDITING_HYPOTHESIS_20261214.md)
is closed as an algorithm claim: image-driven simplification already updates
local affected regions, while temporal filtering, temporal mesh LOD, and
incremental image-tile rerendering are established separately. Propagating local
dirty regions through TAA is not a sufficiently distinct mechanism on current
evidence. CVR-DP and TRCS are also closed by their dated oracle and tail-pressure
screens. No candidate is cleared for implementation. The [continuous-view raster-event hypothesis](tools/mmtrain/CONTINUOUS_VIEW_EVENT_RASTER_SIMPLIFICATION_HYPOTHESIS_20261214.md)
is now closed as a standalone novelty candidate: Popescu et al. (IEEE VR 2025)
already maintain per-pixel coverage/visibility intervals from edge-crossing
events along continuous camera paths. The yaw/MSAA union sweep is a narrow
specialization, not a new architecture. The one-triangle CPU probe reached
50,272 events at 64x64. The full-source Monkey
screen's first event counts were invalid because the orbit framing, screen
center, and projected face-orientation equation were inconsistent. The
corrected 48x48 schedule has 1,536,096 all-edge roots and 80,398
contour-conditioned events; 32 sampled intervals passed direct coverage checks.
A separate 16x16 icosphere representation probe merged 58,704 triangle
intervals into 840 per-sample unions and passed 128 random-angle coverage
checks. On Monkey, a vectorized event sweep compressed 171,796 finite edge
roots to 674 sample intervals in 1.20 s and passed 128 random-angle checks.
The naive per-triangle builder took 25.5 s; event enumeration alone took
0.095 s. This is a faster way to build the compact state, not an end-to-end
efficiency win. No collapse solver or quality result exists. Do not treat this
as an implementation candidate. See
the [mesh scaling screen](tools/mmtrain/CONTINUOUS_VIEW_EVENT_MESH_SCALING_SCREEN_20261214.md).

**Paired Abstract-Render Simplification (PARS) is closed as the current
candidate.** Its one-triangle paired coverage probe numerically agrees with a
dense sweep, but it does not implement a relational abstraction or certify a
mesh edit. Popescu et al. (IEEE VR 2025) already compute per-pixel coverage and
depth-visibility intervals along continuous camera translation, so the event
state exercised by the probe is not a new architecture. A separate paired
source/candidate bound remains unverified prior art and unimplemented here; it
is not a novelty claim. See the [probe decision](tools/mmtrain/PAIRED_ABSTRACT_RENDER_COVERAGE_SCREEN_20261214.md)
and [hypothesis record](tools/mmtrain/PAIRED_ABSTRACT_RENDER_SIMPLIFICATION_HYPOTHESIS_20261214.md).

**A generic LOD-history correspondence architecture is also preempted.** Wang
et al. (SIGGRAPH 2026) map surface points across different LoD topologies using
consistent UV parameterizations and use that mapping for temporal ReSTIR reuse.
Hoppe's Progressive Meshes already record edge-collapse ancestry, map fine
vertices to coarse ancestors, and use the correspondence to build geomorphs.
Therefore, deriving a history map from collapse records is not a new solver
operation. These sources do not settle whether a new projection-stability
constraint inside image-loss simplification can help; that specific method
remains unformulated and untested. See the [TAME prior-art addendum](tools/mmtrain/TEMPORAL_ADJOINT_MESH_EDITING_HYPOTHESIS_20261214.md).

**Correction.** Initial node exchange, single-edge, reduction and six-light captures mixed MMLG and union vertex IDs and are invalid. Corrected reduction runs fail the cross-cut quality gate. Corrected source-residual exchange has a small calibration gain but is dominated by meshoptimizer at 5,290 faces, so this configuration is closed. See the [exchange report](tools/mmtrain/NODE_EXCHANGE.md#matched-face-meshoptimizer-diagnostic-2026-12-13) and [reduction report](tools/mmtrain/NODE_REDUCTION.md#corrected-id-mapping-rerun). These results do not open a method line or support a novelty claim.

**Previously screened method lines remain closed.** The proposed **Shared-DAG Image Adjoint Fitting
(SDIAF)** is closed: its shared-position multi-cut fit and boundary-locked
DAG-interior adjoint pieces already exist in prior ManyMesh experiments, and
the fit lost to its strongest eligible controls. **DAG Rate-Distortion Edit
Search** is also closed because image-driven collapse scoring, incremental
local image updates, triangle-budget simplification, and legal cluster cuts are
established mechanisms. **Certified Metric-Budget Simplification** is closed
before implementation: scalar/vector error accumulation is established prior
art, while requiring every intermediate mesh to pass the final-image floor is
more restrictive than directly checking the delivered endpoint and can reject
edit sequences whose image changes later cancel. No screened algorithm has
passed the novelty screen; no implementation or novelty claim is authorized.
The proposed [Visibility-Transported DAG Fitting](tools/mmtrain/VISIBILITY_TRANSPORTED_DAG_FIT_HYPOTHESIS_20261213.md)
was closed before implementation: its residual transport reduces to standard
image-driven least-squares fitting, and shared-cut variables duplicate the
already-tested multi-cut fit. It does not open a method line or support a
novelty claim. The follow-up C3TO response-hypergraph proposal is also not
cleared: Progressive Meshes and Batched Multi-Triangulation already cover
shared refinement records, DAG cuts, dependencies, and cut updates; image-driven
mesh optimization covers rendered-loss connectivity edits. C3TO's incidence
hypergraph and exact replay remain bookkeeping/evaluation choices rather than a
new solver. The boundary-and-fit co-design variant likewise recombines existing
methods. Keep all of these closed unless a distinct solver mechanism is found; see the
[C3TO prior-art follow-up](tools/mmtrain/CUT_COUPLED_RESPONSE_BASIS_OPTIMIZER_HYPOTHESIS_20261214.md).
See the [closed metric-budget hypothesis](tools/mmtrain/CERTIFIED_METRIC_BUDGET_SIMPLIFICATION_HYPOTHESIS_20261213.md),
[closed DAG edit-search hypothesis](tools/mmtrain/DAG_RATE_DISTORTION_EDIT_SEARCH_HYPOTHESIS_20261213.md),
the [closed SDIAF hypothesis](tools/mmtrain/SHARED_DAG_IMAGE_ADJOINT_HYPOTHESIS_20261214.md),
and the [superseded C3TO record](tools/mmtrain/CUT_COUPLED_RESPONSE_BASIS_OPTIMIZER_HYPOTHESIS_20261214.md).

**Prior-art recheck (2026-12-14): no algorithm candidate reopened.** Full-text
inspection of DiffSimp confirms fixed-collapse-history differentiation through
parallel QEM and upstream optimization of the final simplified mesh. Appendix
D.2 also integrates DiffSimp into ExMesh's photometric split/merge reconstruction:
on 15 DTU scans at a 1,000-vertex budget, it reports lower Chamfer on 15/15 and
higher training-view PSNR on 14/15 versus simplified controls. This is not
authored-asset cluster-DAG LOD, but it preempts the broad "combine differentiable
simplification with image-driven topology updates" architecture. DiffSimp does
not describe a shared cluster DAG or worst-legal-cut constraint
generation, but those omissions alone do not establish novelty. Quick-VDR
(2005) already uses shared-boundary constraints and cluster dependencies to
simplify boundaries while retaining crack-free legal cuts. The Nanite SIGGRAPH
2021 course also documents grouping clusters to unlock shared-edge collapse.
The HLOD-ASAP (2026) publisher abstract further describes internal progressive
meshes plus neighbor-indexed progressive boundary meshes for consistent
mixed-resolution cuts; its full construction details were not independently
reviewed in this pass. Thus legal DAG cuts and crack-free boundary handling do
not establish novelty for image-loss fitting. The
remaining C3TO delta閳ユ攣ctive worst-cut selection plus shared edits閳ユ敃till reduces
to standard constraint generation combined with established image-driven
editing and legal-cut structures. Keep the method gate closed until a new
solver mechanism or guarantee survives full-text and citation review. See
[DiffSimp](https://arxiv.org/abs/2611.31018),
[Quick-VDR](https://techreports.cs.unc.edu/papers/04-011.pdf),
[Nanite course](https://advances.realtimerendering.com/s2021/Karis_Nanite_SIGGRAPH_Advances_2021_final.pdf),
[HLOD-ASAP](https://doi.org/10.1111/cgf.70380), and the
[detailed C3TO screen](tools/mmtrain/CUT_COUPLED_RESPONSE_BASIS_OPTIMIZER_HYPOTHESIS_20261214.md).

**Render-Witness Constraint Generation was rejected as a duplicate (2026-12-15).**
The proposed loop of rendering a candidate, turning its failing pixels into
constraints, and resolving the mesh is standard constraint generation applied
to image-driven simplification. Its active worst-cut variant is already the
closed C3TO formulation; carrying source triangle / barycentric witnesses
through topology edits is already the closed SWET formulation. Keeping those
witnesses or using exact rerenders does not add a distinct solver operation or
guarantee. No code or quality experiment was run. Do not reopen this proposal
under a new name; discovery of a new mesh-specific operation or theorem is
still required.

**Sparse image-residual witnesses do not open a new solver line (2026-12-15).**
The proposed per-edit pixel support, signed image delta, and cumulative residual
are already explicit in `tools/mmgeo/simplify_with_fragment_cache.py`: it queries
the affected raster fragments, scores edits against the accumulated residual,
commits the chosen edit, and verifies the final raster against a full rerender.
The residual-witness idea therefore changes terminology around the existing
exact local evaluator; it supplies no new mesh state, legal edit, selection rule,
or guarantee. Do not implement it as a new architecture. Any successor must
identify a different mesh operation or representation and beat this exact local
image-loss baseline at matched face count and total offline cost.

**Post-simplification image fitting is also established.** Full-text inspection
of Lindstrom and Turk's 2000 *Image-Driven Mesh Optimization* confirms that it
improves an already simplified mesh against rendered source views using edge
swaps, vertex teleports, and local vertex-position optimization. The vertex
count stays fixed, and the report does not study locked cluster-DAG cuts, but
鈥渟implify, then optimize geometry/connectivity with image loss鈥?is not a new
architecture. See the [primary technical report](https://repository.gatech.edu/bitstreams/86062420-b350-49d7-b2b1-1d56c387e2bc/download)
and the [prior-art comparison](docs/manymesh/differentiable-mesh-prior-art-recheck-20261214.md).

**Discrete-policy follow-up (2026-12-14): generic learned collapse selection also
does not open a method line.** Neural Mesh Simplification, GNN-guided QEM, and a
2026 reinforcement-learning topology-optimization paper cover learned point,
edge, or topology-edit selection. Their exact overlap with image-loss legal-cut
optimization is unverified, so this is not a claim that the full ManyMesh task
is solved; it rejects only the generic policy/Gumbel/RL architecture. The
[prior-art recheck](docs/manymesh/differentiable-mesh-prior-art-recheck-20261214.md#follow-up-screen-stochastic-policies-for-discrete-collapse-choices)
records scope and sources.

**Generative topology sequence architectures (2026-12-17):** MeshOctave learns
parallel split-and-rewire mesh transitions with discrete diffusion; Kiln uses
spatially anchored mesh latents and asynchronous flow for local topology
refinement; MeshPad models triangle addition/deletion sequences. These are
generation/editing systems rather than source-preserving rendered-image LOD,
but a new ManyMesh pitch cannot claim novelty for learned topology-operation
sequences or split/rewire diffusion alone. The generic image-reward policy
remains closed; no distinct source-mesh solver operation or guarantee has been
identified. See the [updated prior-art screen](tools/mmtrain/LEARNED_SEQUENTIAL_MESH_EDIT_PRIOR_ART_SCREEN_20261215.md#recent-generative-topology-update-2026-12-17).

**Global topology-path search is not a novelty claim either.** Yi et al. (ACM
TOG 2018) optimize edge split/collapse paths with differential evolution to
minimize final Hausdorff error. Their Delaunay task differs from ManyMesh's
rendered image loss and shared cluster DAG, but changing the path objective or
adding DAG legality alone does not establish a new architecture. No image-loss
cluster-DAG candidate has cleared both prior-art and measured quality-cost
gates. See the [full-text comparison](docs/manymesh/differentiable-mesh-prior-art-recheck-20261214.md#full-text-check-global-optimization-of-topology-operation-paths-2026-12-14).

**CSSS closed before implementation (2026-12-14).** The proposed
[Certified Screen-Space Search](tools/mmtrain/CERTIFIED_SCREEN_SPACE_SEARCH_HYPOTHESIS_20261214.md)
would branch over legal collapse histories and prune with an immutable-pixel
loss bound. This overlaps existing ManyMesh partial-loss candidate pruning,
affected-face support bounds, and exact local redraw; generic branch-and-bound
is not a novelty distinction, while the whole-object bound was too loose. Do not
implement or claim CSSS. The earlier
[upscaler-reachability proposal](tools/mmtrain/UPSCALE_REACHABILITY_GEOMETRY_BUDGET_HYPOTHESIS_20261214.md)
is also closed. A 2026 prior-art recheck finds image-loss fitting, differentiable
mesh simplification, and topology-adaptive reconstruction already represented
by Hasselgren et al., Neural Mesh Simplification, DMesh/DMesh++, ExMesh, ADELE,
DiffSimp, GNN-guided QEM, learned localized refinement, Neural Progressive
Meshes, and Weier et al.'s neural appearance prefiltering across geometry LODs.
Lindstrom--Turk already ranks edge collapses by rendered image error.
Their authored-mesh cluster-DAG constraints are not all the same, but adding
those constraints or changing the representation is not itself an algorithmic
delta. See the
[detailed source screen](docs/manymesh/differentiable-mesh-prior-art-recheck-20261214.md).
Generic continuous-view certification is also prior art: Eisemann and Decoret
derive exact view-cell error bounds that cover silhouettes and textures. A
remaining exact post-AA metric bound must also distinguish itself from
Appearance-Preserving Simplification's display-resolution color/normal-map
deviation bounds, and demonstrate a useful edit-search operation and measured
cost advantage; no such candidate is established. See the
[additional screen](tools/mmtrain/TOPOLOGY_OPERATION_PRIOR_ART_SCREEN_20261215.md#follow-up-continuous-view-image-error-certificates-2026-12-15).
The full SIGGRAPH 2026 DJM paper also already couples QEM collapse to tracked
bijective input/base mappings, displacement-Jacobian distortion guards, and
progressive constraint relaxation for a base-mesh-plus-residual representation.
That representation alone is not a new ManyMesh architecture; DJM's results are
geometric fidelity/compression results, not image-quality or mobile frame-time
evidence. See the [full-text comparison](docs/manymesh/differentiable-mesh-prior-art-recheck-20261214.md#full-text-baseline-update-djm-displacement-jacobian-simplification-2026-12-14).
The full HLoD (2026) method also jointly trains a parent-child Gaussian
hierarchy with stochastic hierarchy-depth traversal under photometric loss;
therefore, jointly supervising hierarchy levels or putting local screen-space
LOD traversal inside the image-loss loop is not a sufficient novelty claim.
Its representation is Gaussian splats, not authored triangle meshes, so a
mesh-specific solver or guarantee would still require separate evidence. See
the [full-text HLoD review](docs/manymesh/differentiable-mesh-prior-art-recheck-20261214.md#full-text-hlod-method-check-2026-12-14).
The conformal view-risk LOD wrapper is also closed as a candidate: QuantileGS
and conformal calibration for multi-view reconstruction already cover the
underlying error-bound mechanism; the max-over-cuts score is not a new solver.
The exact projected-support invalidation queue is also closed at the current
gate: the fixed-pool replay matched the cheaper topology-only stale queue while
dirtying roughly one-quarter to one-third of candidates per event. See the
[selectivity and replay evidence](tools/mmgeo/SIGGRAPH_2027_LITERATURE_DELTA_20261115.md#full-pool-support-selectivity-preflight-2026-11-15).
The small CPU MLP collapse ranker also failed its available view-direction
holdout: its asset-held-out shortlist gain returned to parity with the raster
baseline, which already saturated at higher sample count. CUDA or a larger
network alone would not change that algorithmic result; see the
[hybrid experiment](tools/mmgeo/HYBRID_LEARNED_PATH_LOSS_20261119.md).
**Modern textured-mesh control added to the comparison queue (2026-12-14).**
Liu, Zhang, and Yuksel's 2025 TOG method handles non-manifold, multi-component
textured meshes with virtual edges, a revised quadric accumulation rule, and
successive texture-transfer maps. It reports geometric/texture Chamfer gains
over QEM controls, but not ManyMesh's rendered-image metrics or matched GPU
frame time. Include it where the asset contract applies; its robustness
pipeline is a control, not a new ManyMesh algorithm. See the
[full-text review](docs/manymesh/differentiable-mesh-prior-art-recheck-20261214.md#full-text-baseline-update-textured-meshes-in-the-wild-2026-12-14).

**No implementation candidate has cleared the method gate.** The
[Reachable Appearance-Envelope Search](tools/mmtrain/REACHABLE_APPEARANCE_ENVELOPE_SEARCH_HYPOTHESIS_20261214.md)
was closed before implementation: convexifying possible foreground/background
sample colors makes its silhouette lower bound zero. The last candidate under
triage, [Cutwise Visibility-Reachability DP](tools/mmtrain/CUTWISE_VISIBILITY_REACHABILITY_DP_HYPOTHESIS_20261214.md),
is now closed.
Its synthetic proof and a real Monkey MMLG subtree check match exhaustive
enumeration, including exact budgets, boundaries, and admissible loss bounds.
The real subtree has only 73 cuts. A new exhaustive tile-coupling diagnostic
raises the bound at a 75% face budget from 28.6% to 100% with 16x16 pixel tiles,
but it uses the full cut oracle and shows no search-time gain. This is bound
diagnostic evidence, not an image-quality improvement, scalable algorithm, or
novelty result. See the [real-graph receipt](tools/mmtrain/CUTWISE_VISIBILITY_DP_REAL_GRAPH_SCREEN_20261214.md)
and [tile-coupling screen](tools/mmtrain/CUTWISE_TILE_COUPLING_ORACLE_SCREEN_20261214.md).
The earlier
[generic collapse-state successor](tools/mmtrain/DISCRETE_VISIBILITY_STATE_SEARCH_HYPOTHESIS_20261214.md)
was superseded because it lacked a compositional way to compute descendant
states. CVR-DP is closed: larger tiles tighten this small-case oracle bound, but
the formulation has no measured search advantage or defensible algorithmic
distinction. The broader goal continues.
The tempting MSAA-survival-weighted image loss is also not a new direction:
Hasselgren et al. already optimize prefiltered low-sample appearance with
MSAA-assisted silhouette gradients. See the
[full-text prior-art recheck](docs/manymesh/differentiable-mesh-prior-art-recheck-20261214.md#candidate-decision-allocate-geometry-only-to-error-that-survives-msaa).

The [Tile-Reference-Constrained Simplification hypothesis](tools/mmtrain/TILE_REFERENCE_CONSTRAINED_SIMPLIFICATION_HYPOTHESIS_20261214.md)
is closed in its current form: its proposed solver reduced to a known image-loss
simplifier with a changed cost term. A predeclared follow-up of p99 tile load
showed a >=5% reduction on only 7/14 assets at 16 px and 3/14 at 32 px, below
the 10/14 gate; maximum tile occupancy also failed. The receipt is in the
[tile-tail result](tools/mmgeo/PROJECTED_TILE_TAIL_PRESSURE_PRESCREEN_RESULT_20261214.md).
**AA-Persistent Contour Witness Simplification is closed before implementation.**
Its stability-certificate proposal composes established persistence-based
function simplification with rendered-image persistence losses and image-driven
edge collapse; the synthetic Betti diagnostic is not a mesh-quality result.
No distinct solver primitive or SIGGRAPH novelty delta was established. See the
[closure record and toy diagnostic](tools/mmtrain/AA_PERSISTENT_CONTOUR_WITNESS_HYPOTHESIS_20261214.md).

**Source-Witnessed Edit Transport (SWET) is also closed at the novelty gate.**
Lindstrom--Turk already price edge collapses with rendered multi-view image
differences, while Cohen et al.'s successive mappings and later progressive
correspondence updates already carry source-to-simplified surface mappings
through topology changes; Cohen et al. also locally recompute affected edge
costs after each collapse. Their combination covers SWET's proposed dataflow,
leaving no new solver primitive or guarantee. No implementation or quality
test was run. See the [full-text prior-art decision](tools/mmtrain/SOURCE_WITNESSED_EDIT_TRANSPORT_HYPOTHESIS_20261214.md).

**VFJCS closed at its first real-mesh gate (2026-12-14).** In a frozen Monkey
frame, all six topology-compatible triples screened by common projected support
bounds had third-order image interaction at floating-point zero; joint loss
matched the sum of single-edit losses to reported precision. The screen is
narrow (one 64x64 orthographic frame, coverage and depth only), so this does not
rule out every possible case, but it gives no basis for implementing an exact
higher-order solver. Reopen only with a real-mesh counterexample that changes a
matched-budget legal batch. See the [result](tools/mmtrain/VFJCS_THIRD_ORDER_REAL_MESH_SCREEN_20261214.md),
[reproduction script](tools/mmtrain/probe_vfjcs_third_order.py), and [closed
hypothesis](tools/mmtrain/VISIBILITY_FACTORIZED_JOINT_COLLAPSE_HYPOTHESIS_20261214.md).

The exploratory [Topology-Derivative Collapse Search](tools/mmtrain/TOPOLOGY_DERIVATIVE_COLLAPSE_SEARCH_HYPOTHESIS_20261214.md)
was closed before implementation: in the opaque coverage case its finite-patch
integral reduces to established image-difference collapse scoring; accounting
for occlusion requires the repository's existing exact depth-aware local
rerender. It did not establish a distinct solver mechanism or expected gain.

The separate **cutwise minimax objective** was then tested as a one-asset
development screen and closed: it improved normalized training MSE but failed
the paired held-out worst-cut FLIP gate and remained behind fitted meshoptimizer
and QEM. Minimax optimization is established generally, and this result does
not establish a novel architecture. See the [paired result](tools/mmtrain/CUTWISE_MINIMAX_FIT_RESULT_20261213.md).

The [coverage signature proposal](tools/mmtrain/TEMPORAL_COVERAGE_SIGNATURE_SIMPLIFICATION_HYPOTHESIS_20261214.md)
is closed as an architecture claim. Its squared signature loss reduces to
independent silhouette comparisons. A separate [CPU history experiment](tools/mmtrain/coverage_history_screen.md)
found that optimizing selection for worst temporal blend weights changed
the winning meshes at 0/3 budgets on Thingi10K 84736. This measures sampled
silhouettes at static views. Temporal vertex fitting remains untested.
Epic TSR documentation also describes temporal per-pixel thin-geometry
coverage history and geometry-flicker stabilization. Using such history as
another collapse-score input would not itself supply a new solver; TSR's
internal state is not exposed to ManyMesh. See the [bounded follow-up screen](tools/mmtrain/TEMPORAL_COVERAGE_SIGNATURE_SIMPLIFICATION_HYPOTHESIS_20261214.md#follow-up-screen-temporal-upscaler-coverage-state-2026-12-14).

**Joint-view render-signature quotient DP failed its first scale screen
(2026-12-14).** On a 55-node Monkey MMLG subtree with 63.3 million legal cuts,
the exact two-view 16x16 coverage-signature prototype exceeded its one-million
state cap after 41.7 seconds. It did not finish or produce an optimum. This
closes the current full-signature state representation as a scalable candidate;
it is not an image-quality, GPU-cost, or novelty result. See the
[screen receipt](tools/mmtrain/JOINT_VIEW_RENDER_SIGNATURE_QUOTIENT_SCREEN_20261214.md)
and [probe](tools/mmtrain/probe_joint_render_signature_cut_quotient.py).

[Joint cluster pairing](tools/mmtrain/cluster_pair_capacity.md) freed 6% more
vertices than independent pairing on three development cuts of Thingi10K
84736. It improved FLIP over independent pairing at only one budget and
lost to fitted external controls at all three. This closes the count objective.
At matched pair counts, [gradient-based selection](tools/mmtrain/cluster_pair_gradient_result.md)
also failed. Accounting for neighboring vertex motion beat both internal
FLIP controls at 0/3 budgets and trailed all external fitted controls.
The [DAG transfer audit](tools/mmtrain/CLUSTER_PAIR_TRANSFER_AUDIT.md)
found zero common node pairs between the 5290- and 7934-face plans. The
per-cut fit results therefore do not represent one shared node-pair edit.

Mobile testing remains deferred until a desktop method passes. A normal ARM64 Android phone with a real GPU and USB debugging is sufficient for the first device study. Emulator and software-renderer timings do not count.

## Research links

- [README](README.md) 璺?[娑擃厽鏋冪粻鈧禒濯?README.zh-CN.md) 璺?[dated experiment history](MANYMESH_HISTORY.md) 璺?[research roadmap](MANYMESH_RESEARCH_ROADMAP.md)
- [Prior-art screen](docs/manymesh/siggraph-prior-art-screen-20261123.md) 璺?[benchmark-paper skeleton](docs/manymesh/benchmark-paper-skeleton-20261208.md)
- [Cost-aware image-loss simplification prior-art delta](docs/manymesh/cost-aware-image-simplification-prior-art-20261214.md): generic image-quality versus frame-time optimization is established; adding a measured cost term does not open a new algorithm line.
- [Codec-co-optimized image simplification screen](tools/mmtrain/CODEC_COOPTIMIZED_IMAGE_SIMPLIFICATION_SCREEN_20261214.md): perceptual rate-distortion, rendered-loss simplification, and meshlet coding are established separately; their direct combination does not yet define a new solver.
- **Projected-Jacobian image fitting is not cleared as a new algorithm.** FastMesh already uses projected screen area for view-dependent simplification; image-driven collapse scoring and differentiable rendered-appearance fitting are established. Composing source-to-base Jacobians with camera projection is not enough without a distinct solver operation or guarantee. See the [screen and reopen gate](docs/manymesh/differentiable-mesh-prior-art-recheck-20261214.md#screen-space-jacobian-proposal-not-cleared-2026-12-14).
- [Filament documentation](filament/README.md)


**24-collapse image-loss follow-up (2026-12-15): negative against meshoptimizer.** At the same
near-source face counts and six fixed views, the cumulative image-score policy lost to the pinned
meshoptimizer simplifier on all 12 eligible Monkey/Pirate comparisons (filtered coverage/depth SSE;
geometry-only proxy). Mean errors were 9.36e-6 vs 0 for Monkey and 0.08339 vs 0.000296 for Pirate.
This closes the restricted-pool signal as evidence for a new method; the run does not evaluate deep
simplification, color/perceptual quality, held-out views, or runtime parity. Details:
[per-frame comparison](out/image-loss-depth-24/meshopt-head-to-head.json) and
[protocol and interpretation](tools/mmgeo/FRAGMENT_TRANSACTION_RESULTS.md).
