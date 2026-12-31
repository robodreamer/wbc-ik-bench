# reach/panda-v0

- Suite: `core-v0`
- Robot: Franka Panda
- Mode: one-shot cold start from home
- Role: basin test. The target is reachable, and the headline is distance to the offline best achievable pose.
- Frames: `ee` (`panda_hand` / `hand`)
- Constraints: joint limits, velocity limits
- Success: 1 mm / 0.01 rad, judge FK
- Problems: seeded reachable FK samples in `problems/t1_panda_reach.yaml`
