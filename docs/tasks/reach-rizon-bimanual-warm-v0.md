# reach/rizon-bimanual-warm-v0

- Suite: `morphology-v0`
- Robot: bimanual Flexiv Rizon 4
- Mode: one-shot warm start
- Role: dual-arm reach from a configuration near the sample.
- Why this task: the warm start separates local tracking from the cold-start basin. Targets are the sample poses shifted by 2 cm along world z, the same construction as the mvp warm starts.
- Frames: `left` (`left_link7`), `right` (`right_link7`)
- Constraints: joint limits, velocity limits
- Success: 1 mm / 0.01 rad on every scored frame, plus the shared `1e-6` limit tolerance
- Problems: `problems/morphology_rizon_warm.yaml`
