# bimanual/rizon-carry-v0

- Suite: `morphology-v0`
- Robot: bimanual Flexiv Rizon 4
- Mode: tracking
- Role: coordinated bimanual carry. Both hands translate together while the relative hand pose stays fixed.
- Why this task: a dual-arm carry constrains the hands to move as one object. The path is home forward kinematics translated by 8 cm along world x, so the constraint is geometric and does not depend on a solver.
- Frames: `left` (`left_link7`), `right` (`right_link7`)
- Constraints: joint limits, velocity limits
- Success: 1 mm / 0.01 rad on every scored frame, plus the shared `1e-6` limit tolerance
- Single-shot PyRoki is N/A on this tracking task, the same rule as the mvp tracking rows.
- Problems: `problems/morphology_rizon_carry.yaml`
