# reach/rizon-bimanual-cold-v0

- Suite: `morphology-v0`
- Robot: bimanual Flexiv Rizon 4
- Mode: one-shot cold start from the zero configuration
- Role: dual-arm reach. Both `left_link7` and `right_link7` must meet the shared success band.
- Why this task: two arms on one mount must solve two independent reachable poses at once. The targets are forward-kinematics samples, so reachability does not depend on a solver.
- Frames: `left` (`left_link7`), `right` (`right_link7`)
- Constraints: joint limits, velocity limits
- Success: 1 mm / 0.01 rad on every scored frame, plus the shared `1e-6` limit tolerance
- Problems: `problems/morphology_rizon_cold.yaml`
