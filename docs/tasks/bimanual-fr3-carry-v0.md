# bimanual/fr3-carry-v0

- Suite: `morphology-v0`
- Robot: `fr3_duo`
- Mode: tracking
- Frames: left, right
- Success: 1 mm / 0.01 rad on every scored frame, plus the shared `1e-6` limit tolerance
- Problems: `problems/morphology_fr3_carry.yaml`
- The base is fixed. RB-Y1 A is not modeled as a holonomic drive.
- PyRoki is machine-sensitive on `fr3_carry_000`: failure on the Xeon round 3 run, success on the P16 reference run. See `docs/morphology.md`.
