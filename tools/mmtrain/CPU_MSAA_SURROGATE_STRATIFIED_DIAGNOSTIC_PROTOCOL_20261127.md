# Deterministic CPU sample-pattern diagnostic

Status: post-hoc renderer diagnostic, not a confirmatory parity gate. The
regional audit found that most disagreement lies on internal flat-shading
edges. This diagnostic changes only the CPU film sampler to Mitsuba's
deterministic 2x2 stratified pattern (`sample_count=4`, `jitter=false`), while
keeping the repaired zero-weight ambient emitter, geometry, views, lights,
resolution, and D3D12 capture unchanged.

Render the pinned source at 1280x1280 and average each 2x2 pixel block to
640x640, then render the 2,286-face candidate at 640x640. Compare both against
the saved D3D12 4x-MSAA captures with the original unchanged thresholds
(Pearson >= 0.99, normalized RMSE <= 0.02). Any improvement can motivate a new
fresh-view protocol, but cannot validate the old gradient run because this
sampler change was selected after observing the parity failures and it reuses
the same views.
