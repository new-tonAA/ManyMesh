# Mitsuba principal-point offset calibration

This synthetic local calibration tests the sign and scale of perspective
sensor principal-point offsets before they are used to reproduce the Iris Xe
4x-MSAA pattern. Black half-planes with vertical and horizontal edges on the
camera axes are rendered against a constant white environment at 64x64, 1 spp,
with jitter disabled. Pixel transitions are recorded for both axes at offsets
from -0.1 to +0.1.

The official Mitsuba sensor documentation describes these parameters as the
principal point's position relative to the film center but does not specify a
pixel conversion in that table. Treat this as a renderer calibration only; it
does not measure parity on an asset or validate the CPU surrogate. Run with the
pinned WSL `projective-rgb-venv` using
`probe_mitsuba_principal_point_offset.py` and retain the JSON receipt.
