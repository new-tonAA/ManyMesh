# Filament FSR1 midpoint secant-adjoint diagnostic

Status: **exploratory diagnostic; not a pass and not a geometry-quality result.**

The failed base-image derivative screen was reanalyzed using the same 32
eligible geometry directions, twelve views, 8-bit postprocess input captures,
and actual Filament FSR outputs. For each direction and view, the CPU FSR
gradient was sampled at (1) the original base input, (2) the arithmetic
midpoint of the captured positive and negative inputs, and (3) both endpoints,
averaged. Each gradient was projected onto the measured input secant and
compared with the actual Filament loss derivative.

| Estimator | Spearman rho | Sign agreement | Median absolute derivative error |
| --- | ---: | ---: | ---: |
| Original base gradient | 0.0594 | 46.9% (15/32) | 0.05394 |
| Midpoint gradient | 0.7375 | 65.6% (21/32) | 0.002269 |
| Endpoint-average gradient | 0.3321 | 62.5% (20/32) | 0.05863 |
| CPU secant finite difference | 1.0000 | 100% | 0 |

The CPU secant row is an implementation/data-flow check: its loss differences
are the same per-view values used to form the actual renderer finite difference,
so it is not an independent estimator. The midpoint projection improves on the
base and endpoint-average variants in this reused sample, but misses the
existing 70% sign-agreement threshold. Since this analysis reused directions
after their outcomes were known, it is not confirmatory evidence and does not
reopen the failed FSR geometry-gradient gate. No mesh was optimized and no
candidate quality was scored.

The next decision is a fresh, preregistered 32-direction replication of the
midpoint estimator. Its protocol is
[here](FILAMENT_FSR1_SECANT_ADJOINT_CONFIRMATION_20261128_PROTOCOL.md).
Even a pass would validate only directional derivative prediction on one
software-rendered asset; a separate optimizer and held-out geometry-quality
gate would still be required.

Reproduce the post-hoc diagnostic in the approved WSL CPU environment with:

```sh
/root/ManyMesh-build/pytorch3d-cpu-venv/bin/python \
  /mnt/e/ManyMesh/tools/mmtrain/diagnose_fsr1_secant_adjoint.py
```

Machine-readable measurements and input hashes are in
[`filament_fsr1_secant_adjoint_diagnostic_20261128.json`](filament_fsr1_secant_adjoint_diagnostic_20261128.json).
