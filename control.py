"""Discrete, resumable Cartesian and Allegro controls for DexJoCo."""
from collections import deque
from copy import deepcopy

import mujoco as mj
import numpy as np
from scipy.spatial.transform import Rotation

from tasks import DEFAULT, make_env
from dexjoco.common import CONTROL_TIMESTEP

VISUAL_FIELDS = ("geom_matid", "geom_rgba", "geom_size", "geom_pos", "geom_quat",
                 "mat_rgba", "body_pos", "body_quat", "site_rgba")
SIDES = ("left", "right")
FINGERS = ("ff", "mf", "rf", "th")
# Translation (mm), rotation (degrees), curl fraction, finger trim (rad).
STEPS = {"4": (10, 5, .05, .10), "5": (30, 15, .20, .30), "6": (100, 30, .50, .50)}
# World XY aligned to the overhead image. Rotation pairs are negative/positive.
MOVE = ("sw", "da", "qe")
TURN = ("jl", "ki", "uo")
OPEN = np.array([[0., 0, 0, 0]] * 3 + [[.263, 0, 0, 0]])
# Canonical right-hand targets in radians, mirrored and reordered at output.
POSES = {
    "7": np.array([[-.29, 1.46, 1.53, .45], [0,.2,.2,.1], [0,.2,.2,.1], [1.39,.10,1.31,.5]]),
    "8": np.array([[-.25,1.28,1.36,.5], [.12,1.28,1.36,.5], [0,.3,.2,.1], [1.39,.25,1.23,.5]]),
    "9": np.array([[0,1.26,1.35,1.05]] * 3 + [[1.28,.5,1.05,.7]]),
    "0": np.array([[0,.34,1.56,1.3]] * 3 + [[.55,.1,.25,.15]]),
}
KEYS = "1234567890wasdqejlikuozxcvbnfg rtymp"


class Hand:
    def __init__(self, env, side, dual):
        self.suffix = '_' + side if dual else ''
        self.side = side
        self.mirror = -1 if side == "left" else 1
        self.pos = env.data.sensor("franka/flange_pos" + self.suffix).data.copy()
        self.rot = Rotation.from_quat(np.roll(env.data.sensor("franka/flange_quat" + self.suffix).data, -1))
        self.mode = "9"
        self.amount = 0.
        self.q = OPEN.copy()
        # Derive action order from the actual actuator-to-joint bindings.
        model = env.model
        names = [model.joint(model.actuator_trnid[i, 0]).name for i in env.finger_actuator_ids]
        names = [name for name in names if name.endswith(self.suffix)]
        if len(names) != 16:
            raise ValueError(f"Unexpected {side} Allegro joints: {names}")
        self.order = [FINGERS.index(name[:2])*4 + int(name[3]) for name in names]
        self.limits = np.array([env.model.joint(name).range for name in names])

    def action(self):
        q = self.q.copy()
        q[:3, 0] *= self.mirror
        joints = np.clip(q.ravel()[self.order], *self.limits.T)
        return np.r_[self.pos, np.roll(self.rot.as_quat(), 1), joints]

    def adjust(self, key, step, digit, local):
        mm, deg, curl, trim = STEPS[step]
        for axis, pair in enumerate(MOVE + TURN):
            if key in pair:
                vec = np.eye(3)[axis % 3] * (1 if key == pair[1] else -1)
                if axis < 3:
                    self.pos += (self.rot.apply(vec) if local else vec) * mm / 1000
                    self.pos = np.clip(self.pos, [-.85,-.85,.84], [.35,.85,1.85])
                else:
                    dr = Rotation.from_rotvec(np.deg2rad(deg) * vec)
                    self.rot = self.rot * dr if local else dr * self.rot
                return
        if key in POSES:
            self.mode = key
            self.amount = .35
            self.q = OPEN + self.amount * (POSES[key] - OPEN)
        elif key in "zx":
            new = float(np.clip(self.amount + (curl if key == "x" else -curl), 0, 1))
            self.q += (new - self.amount) * (POSES[self.mode] - OPEN)
            self.amount = new
            if new == 0:
                self.q = OPEN.copy()
        elif key in "fg":
            self.q[digit,1:] += (trim if key == "g" else -trim) * np.array([1,1,.75])
        elif key in "rt":
            self.q[digit,0] += trim if key == "t" else -trim
        elif key == "y":
            self.q = OPEN.copy()
            self.amount = 0.
        limits = self.limits[np.argsort(self.order)].reshape(4,4,2)
        self.q = np.clip(self.q, limits[:,:,0], limits[:,:,1])


DEMO = "5wwwwwaaaau96qqq5qqqqq  xxx  5eeeee  "


class Session:
    def __init__(self, seed, task=DEFAULT):
        self.task = task
        self.dual = task.startswith("bimanual_")
        self.sides = SIDES if self.dual else ("right",)
        self.env = make_env(task, seed)
        self.control_dt = CONTROL_TIMESTEP
        self.history = deque(maxlen=100)
        self.seed = seed
        try:
            self.reset()
        except Exception:
            self.env.close()
            raise

    def reset(self):
        self.env.reset(seed=self.seed)
        self.ticks = 0
        self.hands = {s: Hand(self.env, s, self.dual) for s in self.sides}
        self.active, self.step, self.digit, self.local = "2", "5", 0, False
        self.success = False
        self.outcome = None
        self.history.clear()
        self.keys = ""
        self.timeline = []
        self.demo_until = None
        self.update_targets()

    def update_targets(self):
        targets = {s: hand.action() for s, hand in self.hands.items()}
        self.actions = (np.concatenate((targets["right"], targets["left"]))
                        if self.dual else targets["right"])

    def tick(self):
        # Interactive mode stays live past the benchmark's task-specific horizon.
        while self.demo_until is not None and self.ticks >= self.demo_until:
            if len(self.keys) == len(DEMO):
                self.demo_until = None
                break
            key = DEMO[len(self.keys)]
            self.press(key)
            self.demo_until += 30 if key == " " else 0 if key in "123456cvbnm" else 12
        # In the pinned DexJoCo release step_count only drives the episode
        # deadline. iPad latches a failure inside update(), so ignoring the
        # returned truncation alone would still lock it out. Keep the session
        # clock and all contact, progress and animation counters independent.
        machine = self.env.state_machine
        if machine.step_count + 1 >= self.env._max_episode_steps:
            machine.step_count = 0
        _, _, terminated, _, info = self.env.step(self.actions)
        self.ticks += 1
        if self.outcome is None and (terminated or info["is_success"]):
            self.success = bool(info["is_success"])
            self.outcome = "success" if self.success else "failed"

    def save(self):
        e = self.env
        spec = mj.mjtState.mjSTATE_INTEGRATION
        state = np.empty(mj.mj_stateSize(e.model, spec))
        mj.mj_getState(e.model, e.data, state, spec)
        # Several tasks maintain debounce counters and visual state outside mjData.
        flags = {name: deepcopy(value) for name, value in vars(e).items()
                 if name in ("state_machine", "velocity_history", "previous_pressed") or
                 isinstance(value, (bool, int, float, str, np.number))}
        visual = {name: getattr(e.model, name).copy() for name in VISUAL_FIELDS}
        self.history.append((state, self.ticks, deepcopy(self.hands), flags, visual,
                             self.active, self.step, self.digit, self.local, self.success, self.outcome, self.keys))

    def undo(self):
        if self.history:
            e = self.env
            (state, self.ticks, self.hands, flags, visual, self.active, self.step, self.digit,
             self.local, self.success, self.outcome, self.keys) = self.history.pop()
            vars(e).update(flags)
            for name, values in visual.items():
                getattr(e.model, name)[:] = values
            mj.mj_setState(e.model, e.data, state, mj.mjtState.mjSTATE_INTEGRATION)
            mj.mj_forward(e.model, e.data)
            self.timeline = self.timeline[:len(self.keys)]
            self.update_targets()

    def press(self, key):
        if key == "p":
            self.undo()
            return
        if key in "123":
            self.active = key if self.dual else "2"
        elif key in STEPS:
            self.step = key
        elif key in "cvbn":
            self.digit = "cvbn".index(key)
        elif key == "m":
            self.local = not self.local
        else:
            self.save()
            for side in (self.sides if self.active == "3" else [SIDES[int(self.active)-1]]):
                self.hands[side].adjust(key, self.step, self.digit, self.local)
            self.update_targets()
        self.timeline.append(self.ticks)
        self.keys += key

    def status(self):
        d, m = self.env.data, self.env.model
        touches = set()
        for contact in d.contact:
            bodies = [m.body(m.geom_bodyid[g]).name for g in contact.geom]
            for i, body in enumerate(bodies):
                if body[:2] not in FINGERS:
                    continue
                other = bodies[1-i]
                side = body.split("_")[-1] if self.dual else "right"
                if other[:2] in FINGERS or "palm" in other:
                    if not self.dual or other.endswith("_" + side):
                        continue
                touches.add((body[:2], side))
        hands = {}
        for side, hand in self.hands.items():
            pos = d.sensor("franka/flange_pos" + hand.suffix).data
            rot = Rotation.from_quat(np.roll(d.sensor("franka/flange_quat" + hand.suffix).data, -1))
            angles = np.array([[d.joint(f"{f}j{i}{hand.suffix}").qpos[0] for i in range(4)] for f in FINGERS])
            hands[side] = dict(pos=np.rint(pos*1000).astype(int).tolist(),
                rpy=np.rint(rot.as_euler("xyz", degrees=True)).astype(int).tolist(),
                error=round(np.linalg.norm(pos-hand.pos)*1000),
                angle=round(np.rad2deg((rot.inv()*hand.rot).magnitude())),
                mode=hand.mode, amount=round(hand.amount*100),
                curl=np.clip(np.rint(angles[:,1:].mean(axis=1)*70),0,100).astype(int).tolist(),
                touch=[(f,side) in touches for f in FINGERS])
        return dict(task=self.task, dual=self.dual, hands=hands, step=self.step, steps=STEPS, demo=DEMO, active=self.active, digit=self.digit,
                    local=self.local, ticks=self.ticks, success=self.success, outcome=self.outcome,
                    playing=self.demo_until is not None, keys=self.keys, seed=self.seed)
