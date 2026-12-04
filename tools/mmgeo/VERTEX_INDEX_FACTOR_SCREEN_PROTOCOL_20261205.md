# Vertex/index width interaction screen (frozen protocol)

This is a single desktop engineering screen inside the active performance
investigation. It asks whether the two already measured lossless bandwidth
controls have a useful interaction when applied together:

| vertex payload | index payload |
|---|---|
| float32 position/normal | uint32 |
| float32 position/normal | uint16 |
| affine-packed u16 position/normal | uint32 |
| affine-packed u16 position/normal | uint16 |

The topology, camera eyes, lighting shader, 4x MSAA, instance grid, and draw
count are identical. The first arm is the image and timing reference. A useful
engineering result requires a stable reduction in mean GPU p50 at every tested
asset with no image-quality regression against that reference. The existing
5% cost gate remains the practical threshold; a sub-5% result is recorded but
does not reopen a method claim.

Development inputs are the existing q12 Chinese armchair and bronze-ray PLYs.
The long run is 22,500 instances (150x150), 256x256, 48 timestamped frames and
five batches per eye on the pinned Iris Xe/D3D12 adapter. This screen is not a
phone, complete-frame, power, format, or SIGGRAPH result.
