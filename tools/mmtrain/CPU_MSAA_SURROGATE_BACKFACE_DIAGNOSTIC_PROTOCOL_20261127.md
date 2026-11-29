# D3D12 back-facing coverage diagnostic

Status: post-hoc local renderer diagnostic, not a quality gate. It tests
whether the D3D12 no-culling shader shows a substantial fraction of back-facing
triangles that the CPU Mitsuba diffuse/emissive scene treats differently.

## Frozen setup

Use the existing pinned Thingi10K source, 2,286-face fitted meshoptimizer
control, and six camera bases. On the Intel Iris Xe/D3D12 adapter, render each
geometry at 640x640 with the same vertex transforms, face normals, depth test,
and `cull_mode=none` as the existing shader. Replace the fragment color with a
front-facing diagnostic: green for front-facing fragments and red for
back-facing fragments; clear remains black. Report back-facing pixel fraction
over the visible object and over a 5x5-eroded interior. Store all captures and
per-view counts.

This only measures the D3D12 rasterizer's facing classification. A back-facing
fragment does not itself prove it caused the CPU/GPU intensity mismatch, and
zero back-facing coverage would not clear other raster differences. No
gradient, quality, generalization, or performance claim follows.
