# wholebody/rby1m-cold-v0

- Suite: `morphology-v0`
- Robot: `rby1m`
- Mode: one_shot
- Frames: left, right
- Success: 1 mm / 0.01 rad on every scored frame, plus the shared `1e-6` limit tolerance
- Problems: `problems/morphology_rby1m_cold.yaml`
- The base is fixed. RB-Y1 A is not modeled as a holonomic drive.
- PyRoki is machine-sensitive on `rby1m_cold_001`: success on the Xeon round 3 run, failure on the P16 reference run. See `docs/morphology.md`.
