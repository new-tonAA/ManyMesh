# FSR renderer build provenance check

The completed geometry-direction screen used the current WSL benchmark binary
`/root/ManyMesh-build/samples/mm_bench` (SHA-256
`955adc3f4aebe0c2c9765725dc06d44f9ee50bf0304d5554270103809a41ce31`). Its
`samples/mm_bench.cpp`, mobile EASU and RCAS shader/material files, and
`PostProcessManager.cpp` match the corresponding Windows workspace files
byte-for-byte.

The WSL checkout HEAD is `21cef5a92739edd6d1d751417a2c20efe4ec2a2d`; the
workspace HEAD is `825fd6c1dfdf90ae937d0dfafe3e9f308d762d3d`. A full commit diff
could not be obtained because the WSL object database lacks the workspace
commit. Git attempted to fetch it and failed. The WSL repository's `http.proxy`
is `http://127.0.0.1:7890`, but the fetch error reported routing via
`127.0.0.1:9`; no GitHub-specific proxy entry or proxy environment variable
was found. The route discrepancy is unresolved, and no proxy or security
setting was changed. Therefore the specific renderer sources are verified,
but the complete build tree is not proven identical to the workspace revision.
The derivative score receipt's `source_revision` field records the workspace
revision; it must not be read as the WSL build checkout revision.

To check the result directly, the current binary re-rendered the unperturbed
ManyMesh asset at the frozen 12 camera poses. All camera pose rows matched the
prior replay. Seven of 12 FSR PNGs were byte-identical; across the rest, mean
RMSE was 0.000918, maximum RMSE 0.002266, and mean Pearson correlation
0.997788. The existing CPU FSR outputs also passed the same forward thresholds
against this current binary: mean RMSE 0.002214, maximum 0.002590, and mean
correlation 0.994952.

The [machine-readable audit](filament_fsr1_build_provenance_20261128.json)
preserves per-view hashes, camera identity, and both comparisons. The first
capture attempt is marked invalid in its local output directory because that
directory did not exist before capture; the retry used a fresh, pre-created
directory.
