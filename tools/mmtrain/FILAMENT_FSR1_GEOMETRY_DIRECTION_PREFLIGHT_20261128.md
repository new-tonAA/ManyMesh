# FSR geometry-direction preflight: eligibility failure

The first frozen 32-direction set stopped before any image rendering or
derivative scoring. The ManyMesh `crystalline_iceplant` mesh has source
bounding-sphere radius 1.052304. Six of 32 directions could not reach the
minimum symmetric perturbation of `0.0001 * radius` while preserving the
minimum oriented face-normal ratio of 0.20:

| Direction | Maximum eligible epsilon / radius |
| ---: | ---: |
| 5 | 0.00006298 |
| 22 | 0.00009492 |
| 24 | 0.00009524 |
| 25 | 0.00006997 |
| 28 | 0.00009400 |
| 29 | 0.00009653 |

The other 26 directions passed geometry eligibility. Since the frozen gate
required every direction to pass, this screen is closed with no image or
quality result. No epsilon or quality threshold was relaxed. The retained
diagnostic contains all 32 bisection results and the original direction array:
[frozen v1 protocol](FILAMENT_FSR1_GEOMETRY_DIRECTION_GRADIENT_20261128_PROTOCOL.md),
[geometry preflight JSON](../../out/filament-fsr1-geometry-direction-gradient-20261128/geometry_preflight.json),
[direction array](../../out/filament-fsr1-geometry-direction-gradient-20261128/directions.npy).

The exact mesh SHA-256 is
`7789583b17436746330cc2b0e639250a464567530afe8f1a35ab4d4e3affb07f`;
the direction array SHA-256 is
`0f9625e6c0c696e271b953563830b83fa3426880bcf7a9467b5dc920ca709747`.
Preflight script SHA-256:
`8b670efa812a8148c27bec41efe9f03750248e88c6275f21da447eed7756ee23`.

A separately frozen follow-up may draw a deterministic pool and select the
first 32 directions that pass only this geometry test. No rendered metric is
used for selection; all rejected candidates and their geometry checks must be
preserved.
