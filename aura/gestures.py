"""Local allowlisted gestures; no model-supplied joint positions."""
GESTURES = {
    'nod': [(.65, {'head_pitch': .65}), (.65, {'head_pitch': .35}), (.65, {'head_pitch': .5})],
    'look-left': [(.9, {'head_yaw': .25, 'eyes_x': .3}), (.5, {'head_yaw': .25}), (.9, {'head_yaw': .5, 'eyes_x': .5})],
    'look-right': [(.9, {'head_yaw': .75, 'eyes_x': .7}), (.5, {'head_yaw': .75}), (.9, {'head_yaw': .5, 'eyes_x': .5})],
    'wave': [(1.4, {'right_shoulder': .7, 'right_elbow': .65}), (.7, {'right_wrist': .7}), (.7, {'right_wrist': .3}), (.7, {'right_wrist': .7}), (1.4, {'right_shoulder': .5, 'right_elbow': .5, 'right_wrist': .5})],
    'grip': [(1.0, {'right_thumb': .75, 'right_index': .75, 'right_middle': .75, 'right_ring': .75, 'right_pinky': .75}), (1.0, {'right_thumb': .5, 'right_index': .5, 'right_middle': .5, 'right_ring': .5, 'right_pinky': .5})],
    'idle': [(.5, {'eyes_x': .6, 'head_yaw': .55}), (.5, {'eyes_x': .4, 'head_yaw': .45}), (.5, {'eyes_x': .5, 'head_yaw': .5})],
}


def perform(motion, name):
    if name == 'neutral':
        motion.pose({n: j.neutral for n, j in motion.joints.items()}, 2.0)
        return
    if name not in GESTURES:
        raise ValueError('Unknown gesture')
    # Reject incomplete gestures before any movement (rather than silently dropping joints).
    required = {n for _, targets in GESTURES[name] for n in targets}
    if not required.issubset(motion.joints):
        raise ValueError('Gesture requires missing joints: ' + ', '.join(sorted(required - set(motion.joints))))
    for duration, targets in GESTURES[name]:
        motion.pose(targets, duration)
