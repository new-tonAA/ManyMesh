# CPU/MSAA shading sidedness diagnostic

Status: post-hoc synthetic diagnostic with no quality gate. It follows the
failed regional parity audit and probes Mitsuba's visible-surface semantics
against the existing D3D12 shader.

## Question

The D3D12 benchmark pipeline disables face culling and shades each triangle
using its stored geometric normal, regardless of whether the rasterized face
is front- or back-facing. Does Mitsuba's area-emission plus diffuse-BSDF scene
produce the same result when a known +Z triangle is viewed from both sides?

## Frozen variants

Use a large two-triangle +Z plane, a directional light giving a known `0.36`
diffuse term, and the area-emitter ambient term `0.20` with
`sampling_weight=0`. Render from +Z and -Z at 4 spp. Compare a one-sided diffuse
BSDF with Mitsuba's `twosided` wrapper. For both views the raster shader's
expected value is `0.56`, since its normal attribute remains +Z and its shader
has no front-facing branch. The installed Mitsuba plugin rejects an area
emitter `two_sided` property; this test does not assume one exists.

Report the center crop mean and standard deviation. This only checks a synthetic
shader semantic; any asset rerender or gradient experiment needs a separate
protocol. In particular, a synthetic match is not a CPU/MSAA parity pass and
does not validate the old gradient directions.
