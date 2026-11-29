# FSR1 perturbation serialized-geometry audit

Status: retrospective integrity audit of the frozen FSR1 derivative screen.
This audit reads geometry and receipts only; it does not open any rendered
image, compute image quality, or change the original experiment's recorded
observations.

For every signed perturbation in the frozen 32-direction derivative receipt:

1. Verify the saved OBJ SHA-256 against the derivative receipt.
2. Parse the saved OBJ and compare its face list and locked coordinates with
   the frozen base geometry.
3. Recompute the oriented face-normal ratio from the serialized base and
   serialized candidate coordinates, requiring `>= 0.20`.
4. Require maximum vertex displacement `<= 0.001001` in the normalized source
   frame.
5. A direction pair is eligible only if both signs pass. The shared MMLG pool
   is eligible only when both signs pass on all three cuts.

Report eligible signed candidates, valid direction pairs per arm, the shared
MMLG intersection, and the minimum common direction count available for a
budget-matched follow-up. Do not use the counts to retune the prior derivative
gate or to score held-out images. This audit determines whether the prior
in-memory geometry eligibility statement survives OBJ serialization.

The runner is
[`audit_fsr1_serialized_geometry.py`](audit_fsr1_serialized_geometry.py); its
machine-readable receipt is written to the ignored local `out/` directory.
