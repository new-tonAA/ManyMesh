# Bracketing half-width scan for the frozen static selector on torus, 2026-12-22

**Decision.** On the torus (1,152 faces) the frozen static selector (ico12 +
N 0.01) was evaluated at five target face counts (1,116, 1,044, 972, 900, 828;
1,116 is the 50% grid point) with bracketing half-widths Delta in {18, 36,
72}: fine and coarse snapshots at T + Delta and T - Delta, exchange groups
decomposed, exact saving Delta selected. Fourteen valid configurations were
scored. Only one configuration passes the budget-level gate under both the
sampled and continuous surface definitions: target 828 faces with Delta 72
(fine 900, coarse 756, 59 exchange groups, pooled SSE change -35.3%, 8/8 view
wins, all image and both surface checks pass). Every Delta 18 configuration
fails (best pooled -6.7% with 4/8 wins at 828). The other 13 configurations
fail mostly on view wins below six or pooled SSE. Bracket width and target
choice strongly affect transfer; this single pass is a post-hoc configuration
on an exposed asset, not a selection rule.

## All fourteen configurations

| Target | Delta | Fine -> coarse faces | Pooled SSE change | View wins | Sampled gate | Continuous gate |
|---:|---:|---|---:|---:|---|---|
| 1,116 | 18 | 1,134 -> 1,098 | +14.6% | 3 | fail | fail |
| 1,116 | 36 | 1,152 -> 1,080 | -13.2% | 4 | fail | fail |
| 1,044 | 18 | 1,062 -> 1,026 | -1.4% | 5 | fail | fail |
| 1,044 | 36 | 1,080 -> 1,008 | +0.6% | 4 | fail | fail |
| 1,044 | 72 | 1,116 -> 972 | +0.4% | 4 | fail | fail |
| 972 | 18 | 990 -> 954 | +1.8% | 2 | fail | fail |
| 972 | 36 | 1,008 -> 936 | +1.2% | 4 | fail | fail |
| 972 | 72 | 1,044 -> 900 | +2.5% | 2 | fail | fail |
| 900 | 18 | 918 -> 882 | +0.8% | 4 | fail | fail |
| 900 | 36 | 936 -> 864 | -7.2% | 5 | fail | fail |
| 900 | 72 | 972 -> 828 | +12.9% | 3 | fail | fail |
| 828 | 18 | 846 -> 810 | -6.7% | 4 | fail | fail |
| 828 | 36 | 864 -> 792 | -21.0% | 7 | fail | fail |
| 828 | 72 | 900 -> 756 | **-35.3%** | **8** | **pass** | **pass** |

At target 828 and Delta 36 (864 -> 792), 7/8 views win and pooled SSE falls
21%, but the budget gate fails on one of the mean/XOR/surface conditions; at
Delta 72 everything passes.

## Scope and limits

Single small closed asset, one post-hoc configuration scan on exposed
geometry; weights frozen at 0.01; target choices and bracket widths were
scanned, so the single passing configuration is not a pre-registered rule.
48x48 four-sample CPU rasterizer, eight oblique views, deterministic three-point
quadrature and 20,000-sample surface statistics. No hardware timing, complete
cost, independent licensed confirmation, or novelty claim. Receipt:
`out/endpoint-bracket-width-20261222.json` (create-only, 115.0 s). Reproduction
from the repository root:

```powershell
python -I tools/mmtrain/probe_endpoint_bracket_width.py
```
