# Mitsuba ambient-emitter diagnostic protocol

Status: frozen for a post-hoc implementation diagnostic. This follows the
failed CPU/D3D12 image-parity audit and must not retroactively validate its
directional-gradient result.

## Question

Does the area emitter used to imitate the D3D12 shader's constant 0.20 ambient
term make the Mitsuba surface randomly illuminate itself, and does setting its
emitter `sampling_weight` to zero preserve directly visible emission while
removing that random direct-light contribution?

First use a large, front-facing two-triangle plane with a known +Z normal and a
directional light whose expected diffuse term is 0.36. Render it at 4 and 64
spp with the area emitter enabled and with it omitted. Also render the
area-emitter case with `sampling_weight: 0.0`. Record mean and standard
deviation over a central image crop. This is a synthetic smoke test, not a
quality score.

Then recapture CPU images for the pinned source and 2,286-face geometry using
the same six views and 4-spp protocol as the previous parity audit, but set
the area emitter sampling weight to zero. Reuse the already captured D3D12
images byte-for-byte. Apply the original, unchanged parity thresholds
(Pearson >= 0.99 and normalized RMSE <= 0.02) as a diagnostic only. The
existing scorer records all twelve pairs.

## Frozen scope and limits

This experiment was conceived after reviewing the old parity statistics. Its
result is exploratory. It may identify a concrete renderer-modeling confound,
but even a parity pass would not rehabilitate the old gradient statistic,
because its gradients and finite differences used the previous scene. Any new
gradient comparison requires a newly frozen protocol and fresh perturbation
directions. No quality, performance, mobile, generalization, or novelty claim
may be drawn from this diagnostic.

Inputs are pinned by the source, geometry, and prior-fit hashes already
validated by `probe_cpu_msaa_surrogate_fidelity.py`. The old D3D12 parity
capture and scorer are retained unchanged.
