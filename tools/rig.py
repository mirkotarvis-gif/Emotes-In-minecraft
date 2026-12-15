"""Pose rig for Player Animation Library (legacy 'emote' v3 format).

Poses are written in *semantic* terms (fwd/out/elbow/knee, lean/twist...),
converted to the raw channel values PAL expects, and can be rendered as a
stick figure (front + side view) to check the choreography.

Raw conventions (vanilla ModelPart space "M": x = player's left, y = down, front = -z):
  arms/legs/head/torso: pitch/yaw/roll in degrees, ModelPart xRot/yRot/zRot, rotation = Rz*Ry*Rx
  bend: radians (rotX of the lower half)
  body (whole player): x/y/z in blocks, pitch/yaw/roll in degrees, pivot 0.75 blocks above the feet
"""
import math
import numpy as np

SIDES = ("r", "l")
BONE = {"rA": "rightArm", "lA": "leftArm", "rL": "rightLeg", "lL": "leftLeg"}


def Rx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def Ry(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def Rz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def rzyx(p, y, r):  # degrees -> matrix (ModelPart order)
    return Rz(math.radians(r)) @ Ry(math.radians(y)) @ Rx(math.radians(p))


# ---------------------------------------------------------------- semantic pose
# A pose is a flat dict of semantic channels. Missing = 0.
# Per limb (rA, lA, rL, lL): fwd, out, twist, elbow/knee
# head: down, turn (to player's right), tilt (top to player's right)
# torso: bend (forward, deg), turn
# body: lean (top to right), fwdlean, twist (to right), shift (px to right), up (px)

PER_SIDE = ["A.fwd", "A.out", "A.twist", "A.elbow", "L.fwd", "L.out", "L.twist", "L.knee"]
GLOBAL_SIGNED = ["head.turn", "head.tilt", "torso.turn", "body.lean", "body.twist", "body.shift"]


def mirror(p):
    q = {}
    for k, v in p.items():
        if k[0] in "rl" and k[1] in "AL":
            q[("l" if k[0] == "r" else "r") + k[1:]] = v
        elif k in GLOBAL_SIGNED:
            q[k] = -v
        else:
            q[k] = v
    return q


def add(*poses):
    q = {}
    for p in poses:
        for k, v in p.items():
            q[k] = q.get(k, 0.0) + v
    return q


def scale(p, f):
    return {k: v * f for k, v in p.items()}


def squat(theta):
    """Bend both knees so the feet stay planted (thigh fwd theta, knee 2*theta, body drops)."""
    drop = 12 * (1 - math.cos(math.radians(theta)))
    return {"rL.fwd": theta, "lL.fwd": theta, "rL.knee": 2 * theta, "lL.knee": 2 * theta, "body.up": -drop}


def one_squat(side, theta):
    return {f"{side}L.fwd": theta, f"{side}L.knee": 2 * theta}


# ---------------------------------------------------------------- raw conversion
def to_raw(p):
    g = lambda k: p.get(k, 0.0)
    raw = {}
    # body (whole). Signs follow PAL: loader negates pitch&yaw, renderer negates again.
    # In the renderer frame (x right, y up, front = -z):
    #   +pitch leans BACK, +yaw turns LEFT, +roll leans LEFT, +x moves RIGHT, +y moves UP.
    b_pitch = -g("body.fwdlean")
    b_yaw = -g("body.twist")
    b_roll = -g("body.lean")
    shift = g("body.shift")
    raw["body"] = {"x": shift / 16.0, "y": g("body.up") / 16.0, "z": 0.0,
                   "pitch": b_pitch, "yaw": b_yaw, "roll": b_roll}
    # leg compensation so feet stay where they are when the whole body tilts/turns/shifts
    comp = comp_for(b_pitch, b_yaw, b_roll, shift)
    for side in SIDES:
        sg = 1 if side == "r" else -1
        A = side + "A."
        raw[BONE[side + "A"]] = {
            "pitch": -g(A + "fwd"),
            "yaw": sg * g(A + "twist"),
            "roll": sg * g(A + "out"),
            "bend": -math.radians(g(A + "elbow")),
        }
        L = side + "L."
        raw[BONE[side + "L"]] = {
            "pitch": -g(L + "fwd") + comp["pitch"],
            "yaw": sg * g(L + "twist") + comp["yaw"],
            "roll": sg * g(L + "out") + comp["roll"],
            "bend": math.radians(g(L + "knee")),
        }
    raw["head"] = {"pitch": g("head.down"), "yaw": -g("head.turn"), "roll": -g("head.tilt")}
    raw["torso"] = {"pitch": 0.0, "yaw": -g("torso.turn"), "roll": 0.0, "bend": math.radians(g("torso.bend"))}
    return raw


def comp_for(b_pitch, b_yaw, b_roll, shift):
    """Leg angles (ModelPart space) that undo the whole-body rotation for a leg hanging straight down."""
    # whole-body rotation expressed in model space M (x,y flipped vs renderer frame E)
    F = np.diag([-1.0, -1.0, 1.0])
    RE = Rz(math.radians(b_roll)) @ Ry(math.radians(b_yaw)) @ Rx(math.radians(b_pitch))
    RM = F @ RE @ F
    # leg should end up as (shift-compensated) world-vertical: solve R_leg so RM @ R_leg @ down = target
    tgt = np.array([0.0, 1.0, 0.0])
    if shift:
        sx = -shift / 12.0  # feet move back toward the centre (model x is mirrored)
        tgt = np.array([-sx, math.sqrt(max(0.0, 1 - sx * sx)), 0.0])
    toe = np.array([0.0, 0.0, -1.0])
    key = (round(b_pitch, 3), round(b_yaw, 3), round(b_roll, 3), round(shift, 3))
    if key in _COMP_CACHE:
        return _COMP_CACHE[key]
    if not any(key):
        res = {"pitch": 0.0, "yaw": 0.0, "roll": 0.0}
        _COMP_CACHE[key] = res
        return res

    def err(x):
        R = RM @ rzyx(*x)
        return np.concatenate([R @ np.array([0, 1.0, 0]) - tgt, 0.5 * (R @ toe - toe)])

    x = np.zeros(3)
    for _ in range(30):  # Gauss-Newton with numeric Jacobian
        e = err(x)
        J = np.zeros((6, 3))
        for i in range(3):
            d = np.zeros(3); d[i] = 1e-3
            J[:, i] = (err(x + d) - e) / 1e-3
        step = np.linalg.lstsq(J, -e, rcond=None)[0]
        x = x + step
        if np.linalg.norm(step) < 1e-6:
            break
    res = {"pitch": float(x[0]), "yaw": float(x[1]), "roll": float(x[2])}
    _COMP_CACHE[key] = res
    return res


_COMP_CACHE = {}


# ---------------------------------------------------------------- forward kinematics (for previews)
def fk(raw):
    """Return dict of line segments in renderer frame E (x right, y up, z back), units = px."""
    F = np.diag([-1.0, -1.0, 1.0])
    to_E = lambda m: np.array([-m[0], 24 - m[1], m[2]])
    segs = {}
    # model-space points
    def limb(pivot, r, length=12.0):
        R = rzyx(r["pitch"], r["yaw"], r["roll"])
        elbow = np.array(pivot) + R @ np.array([0, length / 2, 0])
        Rb = R @ Rx(r.get("bend", 0.0))
        hand = elbow + Rb @ np.array([0, length / 2, 0])
        return [to_E(np.array(pivot, float)), to_E(elbow), to_E(hand)]

    segs["rA"] = limb((-5, 2, 0), raw["rightArm"])
    segs["lA"] = limb((5, 2, 0), raw["leftArm"])
    segs["rL"] = limb((-1.9, 12, 0), raw["rightLeg"])
    segs["lL"] = limb((1.9, 12, 0), raw["leftLeg"])
    tb = raw["torso"].get("bend", 0.0)
    Rt = Rx(-tb)  # upper half leans forward (front = -z)
    hip = np.array([0, 12.0, 0])
    mid = np.array([0, 6.0, 0])
    neck = mid + Rt @ (np.array([0, 0.0, 0]) - mid)
    segs["torso"] = [to_E(hip), to_E(mid), to_E(neck)]
    h = raw["head"]
    Rh = rzyx(h["pitch"], h["yaw"], h["roll"])
    top = Rh @ np.array([0, -8.0, 0])
    nose = Rh @ np.array([0, -4.0, -4.0])
    segs["head"] = [to_E(neck), to_E(neck + top)]
    segs["nose"] = [to_E(neck + Rh @ np.array([0, -4.0, 0])), to_E(neck + nose)]
    # whole body
    b = raw["body"]
    RE = Rz(math.radians(b["roll"])) @ Ry(math.radians(b["yaw"])) @ Rx(math.radians(b["pitch"]))
    piv = np.array([0, 12.0, 0])
    off = np.array([b["x"] * 16, b["y"] * 16, b["z"] * 16])
    for k in segs:
        segs[k] = [piv + RE @ (p - piv) + off for p in segs[k]]
    return segs


# ---------------------------------------------------------------- arm IK (body-local, renderer frame E)
def hand_pos(side, pitch, yaw, roll, bend_deg):
    pivot = np.array([-5.0 if side == "r" else 5.0, 2.0, 0.0])
    R = rzyx(pitch, yaw, roll)
    elbow = pivot + R @ np.array([0, 6.0, 0])
    hand = elbow + R @ Rx(math.radians(bend_deg)) @ np.array([0, 6.0, 0])
    to_E = lambda m: np.array([-m[0], 24 - m[1], m[2]])
    return to_E(elbow), to_E(hand)


def arm_ik(side, target, elbow_dir=(1, -0.3, 0.2), elbow_w=0.15):
    """Find a semantic arm pose putting the hand at `target` (E frame px: x right, y up from feet, z back).
    elbow_dir is given for the RIGHT arm in E frame and mirrored for the left one."""
    tgt = np.array(target, float)
    ed = np.array(elbow_dir, float)
    if side == "l":
        ed[0] = -ed[0]
    ed = ed / np.linalg.norm(ed)
    shoulder = np.array([5.0 if side == "r" else -5.0, 22.0, 0.0])

    def cost(x):
        p, y, r, b = x
        el, ha = hand_pos(side, p, y, r, -abs(b))
        c = np.sum((ha - tgt) ** 2)
        d = el - shoulder
        c += elbow_w * 36 * (1 - np.dot(d / (np.linalg.norm(d) + 1e-9), ed))
        c += 1e-5 * (p * p + y * y + r * r)
        return c

    best = None
    rng = np.random.default_rng(1)
    for _ in range(40):
        x0 = np.array([rng.uniform(-180, 30), rng.uniform(-90, 90), rng.uniform(-90, 90), rng.uniform(0, 140)])
        x = nelder_mead(cost, x0)
        if best is None or cost(x) < cost(best):
            best = x
    p, y, r, b = best
    sg = 1 if side == "r" else -1
    return {f"{side}A.fwd": -p, f"{side}A.twist": sg * y, f"{side}A.out": sg * r, f"{side}A.elbow": abs(b)}


def nelder_mead(f, x0, step=20.0, iters=400):
    n = len(x0)
    pts = [x0] + [x0 + np.eye(n)[i] * step for i in range(n)]
    vals = [f(p) for p in pts]
    for _ in range(iters):
        order = np.argsort(vals)
        pts = [pts[i] for i in order]
        vals = [vals[i] for i in order]
        c = np.mean(pts[:-1], axis=0)
        xr = c + (c - pts[-1]); fr = f(xr)
        if fr < vals[0]:
            xe = c + 2 * (c - pts[-1]); fe = f(xe)
            pts[-1], vals[-1] = (xe, fe) if fe < fr else (xr, fr)
        elif fr < vals[-2]:
            pts[-1], vals[-1] = xr, fr
        else:
            xc = c + 0.5 * (pts[-1] - c); fc = f(xc)
            if fc < vals[-1]:
                pts[-1], vals[-1] = xc, fc
            else:
                pts = [pts[0] + 0.5 * (p - pts[0]) for p in pts]
                vals = [f(p) for p in pts]
    return pts[int(np.argmin(vals))]
