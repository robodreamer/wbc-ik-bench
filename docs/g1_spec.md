# Unitree G1 MVP specification

This is the frozen G1 contract for `mvp`.

## Model

- URDF: `robots/g1/urdf/g1_29dof_rev_1_0.urdf` from `unitree_ros` @ `267182b8521c8d6a631bab1fe63836873237a525`
- MJCF: `robots/g1/mjcf/g1.xml` from MuJoCo Menagerie @ `75baad4273c9baa79bbafd158a96098831a96b3a`
- The URDF floating-base joint is commented upstream. Loaders add a Pinocchio free-flyer.

## Base and quaternion

- Base is free, not fixed.
- Pinocchio configuration: `[x, y, z, qx, qy, qz, qw, joints...]`
- MuJoCo configuration: `[x, y, z, qw, qx, qy, qz, joints...]`
- `nq = 36`, `nv = 35`

## Active joints

All 29 actuated joints are active, in this order:

left hip pitch/roll/yaw, left knee, left ankle pitch/roll,
right hip pitch/roll/yaw, right knee, right ankle pitch/roll,
waist yaw/roll/pitch,
left shoulder pitch/roll/yaw, left elbow, left wrist roll/pitch/yaw,
right shoulder pitch/roll/yaw, right elbow, right wrist roll/pitch/yaw.

## Frames

- Hands: `left_wrist_yaw_link`, `right_wrist_yaw_link`
- Feet: `left_ankle_roll_link`, `right_ankle_roll_link`
- Rubber-hand links exist on the URDF only and are not scoring frames.

## How feet are held on T2

- Weighted solvers: high-weight foot pose tasks, not hard equalities.
- PlaCo recommended setting: feet as hard constraints, hands and posture as soft tasks.
- The judge scores foot pose error and CoM support margin for every solver.

## Stand configuration

MuJoCo `stand` keyframe, converted to Pinocchio layout by the loader.
