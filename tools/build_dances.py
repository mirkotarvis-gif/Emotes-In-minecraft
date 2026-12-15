"""Builds the emote animations (PAL legacy 'emote' JSON, version 3) and preview sheets."""
import json
import math
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(__file__))
from rig import add, arm_ik, fk, mirror, one_squat, scale, squat, to_raw  # noqa: E402


def ik(side, target, elbow=(1, -0.3, 0.2)):
    x, y, z = target
    return arm_ik(side, (x if side == 'r' else -x, y, z), elbow)

OUT = sys.argv[1] if len(sys.argv) > 1 else "/home/claude/out_anims"
PREV = "/home/claude/preview"
INTRO = 6  # ticks to blend in from standing


def P(**kw):
    """Semantic pose from keyword args: rA_fwd=.. -> 'rA.fwd'."""
    return {k.replace("_", ".", 1): float(v) for k, v in kw.items()}


REST = P(rA_out=4, lA_out=4)


# ------------------------------------------------------------------ dances
# Each dance returns (period_ticks, key_poses, groove). 20 ticks = 1 second.
# groove adds a constant body rhythm on top of the key poses:
#   beat = ticks per beat, bounce = knee dip (deg) on every beat, bob = head nod (deg),
#   sway = torso twist (deg, over 2 beats), arm_lag/head_lag = follow-through delay in ticks


def G(beat, bounce=0.0, bob=0.0, sway=0.0, arm_lag=1.5, head_lag=2.0, phase=0.0, rock=1.0):
    """rock = how much of the Minecraft-emote 'weight shift' layer to add (0 = none, 1 = normal)."""
    return dict(beat=beat, bounce=bounce, bob=bob, sway=sway, arm_lag=arm_lag, head_lag=head_lag, phase=phase,
                rock=rock)


def billy_bounce():
    # hop side to side, the free leg flicks out, both arms swing high with floppy hands
    A = add(REST, P(body_lean=-10, body_up=1.6, body_shift=-1.2, head_tilt=10, head_turn=-14, torso_turn=10,
                    rL_out=42, rL_knee=55, rL_fwd=10, lL_knee=10, lL_fwd=5,
                    rA_out=105, rA_fwd=20, rA_elbow=85, rA_twist=-20,
                    lA_out=40, lA_fwd=70, lA_elbow=100, lA_twist=35))
    D = add(REST, squat(26), P(rA_out=45, rA_fwd=45, rA_elbow=95, lA_out=45, lA_fwd=45, lA_elbow=95,
                               head_down=10, torso_bend=8))
    return 20, [(0, A), (5, D), (10, mirror(A)), (15, D)], G(5, bounce=6, bob=6, sway=4)


def floss():
    # the classic: straight arms swing past the hips, one in front one behind, hips go the other way
    L = add(REST, squat(10), P(rA_fwd=30, rA_out=-52, rA_elbow=4, lA_fwd=-38, lA_out=55, lA_elbow=4,
                               body_shift=2.0, body_lean=-5, torso_turn=-14, head_tilt=5, head_turn=6))
    M = add(REST, squat(18), P(rA_fwd=-6, lA_fwd=-6, rA_out=-4, lA_out=-4, head_down=6))
    return 12, [(0, L), (3, M), (6, mirror(L)), (9, M)], G(3, bounce=4, bob=4, arm_lag=0.8, head_lag=1.5)


def hype():
    punch = add(REST, P(rA_fwd=165, rA_out=55, rA_elbow=0, lA_fwd=85, lA_out=-35, lA_elbow=110,
                        body_lean=12, head_turn=20, head_down=-16, torso_turn=16, body_up=0.8,
                        lL_out=12, rL_knee=22, rL_fwd=10))
    pull = add(punch, P(rA_fwd=-55, rA_elbow=105, head_down=14, body_up=-2.0, lL_knee=20, lL_fwd=10,
                        torso_bend=10))
    fists = add(REST, P(rA_fwd=55, rA_elbow=120, rA_out=18, lA_fwd=55, lA_elbow=120, lA_out=18, head_down=6))
    stand = add(fists, squat(22))
    kneeR = add(fists, P(rL_fwd=95, rL_knee=110, body_up=2.4, rA_fwd=10, lA_fwd=95, body_lean=-6,
                         torso_bend=10, head_down=10))
    return 40, [(0, punch), (4, pull), (8, punch), (12, pull), (15, stand), (19, kneeR), (24, stand),
                (28, mirror(kneeR)), (33, stand), (37, pull)], G(5, bounce=3, bob=5)


def take_the_l():
    L_arms = add(ik("r", (1.5, 29.5, -5.5), (1, 0.2, -0.4)), ik("l", (4.4, 13.5, -1.5), (1, 0, 0.6)))
    kick = add(REST, L_arms, P(lL_fwd=60, lL_out=60, lL_knee=110, body_up=2.2, body_lean=12, rL_knee=14,
                               rL_fwd=7, head_down=-8, head_tilt=-10, torso_turn=-10))
    tuck = add(REST, L_arms, P(lL_fwd=40, lL_out=25, lL_knee=120, body_up=1.0, body_lean=6, head_tilt=-4))
    down = add(REST, L_arms, squat(24), P(head_down=8, head_tilt=4, torso_turn=6))
    return 20, [(0, kick), (4, tuck), (7, kick), (10, down), (14, kick), (17, down)], \
        G(5, bounce=3, bob=7, sway=4)


def side_swing():
    A = add(REST, P(rA_out=100, rA_elbow=15, rA_fwd=10,
                    lA_fwd=35, lA_out=-45, lA_elbow=55,
                    torso_turn=22, head_turn=26, body_lean=-10, body_twist=10, body_shift=-1.0,
                    lL_fwd=-30, lL_knee=80, rL_knee=16, rL_fwd=8))
    D = add(REST, squat(26), P(rA_out=60, lA_out=60, rA_elbow=35, lA_elbow=35, head_down=10, torso_bend=8))
    return 20, [(0, A), (5, D), (10, mirror(A)), (15, D)], G(5, bounce=4, bob=6)


def squat_shuffle():
    up = add(REST, squat(42), P(rL_out=30, lL_out=30, body_up=-1.4,
                                rA_out=120, rA_fwd=15, rA_elbow=100, lA_out=120, lA_fwd=15, lA_elbow=100,
                                head_down=-10, torso_bend=6))
    step = add(REST, squat(30), P(lL_fwd=40, lL_knee=75, rL_out=24, body_lean=14, body_shift=2.0,
                                  rA_fwd=70, rA_out=-25, rA_elbow=80, lA_fwd=70, lA_out=-25, lA_elbow=80,
                                  head_down=14, head_turn=16, torso_bend=22))
    flap = add(up, P(rA_out=-40, lA_out=-40, rA_elbow=-30, lA_elbow=-30, body_up=0.8))
    return 32, [(0, up), (4, flap), (8, step), (12, flap), (16, up), (20, mirror(flap)), (24, mirror(step)),
                (28, mirror(flap))], G(4, bounce=5, bob=6)


def goosebumps():
    plane = add(REST, P(rA_out=92, lA_out=92, rA_elbow=6, lA_elbow=6, body_lean=20, head_tilt=-10,
                        rL_knee=24, rL_fwd=12, lL_out=8, body_twist=8))
    march_arms = P(rA_fwd=-40, rA_elbow=75, lA_fwd=55, lA_elbow=95, rA_out=12, lA_out=12)
    marchR = add(REST, march_arms, P(rL_fwd=65, rL_knee=85, body_up=1.6, head_down=10, torso_turn=-10,
                                     torso_bend=8))
    return 40, [(0, plane), (10, mirror(plane)), (20, marchR), (25, add(REST, squat(16), P(head_down=4))),
                (30, mirror(marchR)), (35, add(REST, squat(10), P(rA_out=50, lA_out=50)))], G(5, bounce=3, bob=5)


def freestyle():
    flexR = add(REST, P(rA_fwd=90, rA_twist=90, rA_elbow=115, lA_fwd=10, lA_out=-20, lA_elbow=110,
                        lL_fwd=85, lL_knee=110, body_up=1.8, head_turn=30, body_lean=-8))
    bounce = add(REST, squat(24), P(rA_out=25, lA_out=25, rA_elbow=45, lA_elbow=45, head_down=10))
    headR = add(REST, ik("r", (-0.5, 31.0, 2.5), (1, 0.6, 0.2)), ik("l", (4.4, 13.5, -1.5), (1, 0, 0.6)),
                P(body_lean=-14, head_down=-12, head_tilt=-12, rL_out=16, lL_knee=25, body_twist=-10))
    clap = add(REST, squat(16), ik("r", (0.4, 17.0, -8.0), (1, -0.5, -0.2)),
               ik("l", (0.4, 17.0, -8.0), (1, -0.5, -0.2)), P(head_down=14))
    pump = add(REST, P(rA_fwd=30, rA_elbow=110, lA_fwd=30, lA_elbow=110, rA_out=25, lA_out=25,
                       body_twist=22, torso_turn=12, rL_knee=35, rL_fwd=18, body_up=0.6))
    wide = add(REST, squat(28), P(rA_out=80, lA_out=80, rA_elbow=50, lA_elbow=50, rL_out=14, lL_out=14))
    return 64, [(0, flexR), (8, bounce), (16, mirror(flexR)), (24, bounce), (32, headR), (40, clap),
                (44, add(clap, P(rA_out=50, lA_out=50))), (48, pump), (52, mirror(pump)), (56, wide)], \
        G(4, bounce=4, bob=6, sway=5)


def scuba():
    # 1:1 with the reference GIF (16 ticks): right forearm crosses the chest with the hand pinching the nose,
    # left fist held up in front of the chin, knees knock in one after the other while the body
    # sways and twists into the bent knee and the head tilts the other way.
    def arms(dy):
        return add(ik("r", (0.6, 26.4 + dy, -5.6), (-0.2, -1.0, -0.7)),
                   ik("l", (3.2, 24.6 + dy, -8.6), (1.0, -0.7, 0.1)))
    knockR = P(rL_fwd=22, rL_knee=48, rL_out=-12, rL_twist=-26, lL_out=4, lL_knee=6, lL_fwd=3)
    up = arms(0.0)
    down = arms(-0.8)
    A = add(REST, up, knockR, P(body_lean=-7, body_twist=12, body_shift=0.8, body_up=-0.5,
                                head_tilt=9, head_turn=-6, head_down=6, torso_bend=8))
    mid = add(REST, down, squat(12), P(body_up=-0.6, head_down=10, torso_bend=12))
    B = mirror(A)
    # keep the arms on the same side when the legs/body mirror
    for k in list(B):
        if k[:2] in ("rA", "lA"):
            del B[k]
    B = add(B, up)
    return 16, [(0, A), (4, mid), (8, B), (12, mid)], G(8, bob=3, arm_lag=1.0, head_lag=1.5, rock=0)


def dab():
    A = add(REST, ik("l", (0.5, 28.0, -5.5), (1, 0.3, -0.5)),
            P(rA_out=128, rA_fwd=15, rA_elbow=0, head_down=30, head_turn=-30, body_lean=-8, torso_bend=14))
    U = add(REST, squat(10), P(rA_out=30, lA_out=30, rA_elbow=40, lA_elbow=40))
    return 20, [(0, A), (8, A), (14, U)], G(10, bob=3, rock=0.5)


def thumbs_up():
    a = add(REST, ik("r", (4.0, 21.0, -9.0), (1, -0.6, -0.1)), P(head_tilt=8, body_lean=-3))
    b = add(a, P(rA_fwd=-12, head_tilt=-4))
    return 20, [(0, a), (10, b)], G(10, bob=3, rock=0.6)


def salute():
    a = add(REST, ik("r", (2.6, 29.5, -4.6), (1, 0.1, -0.2)), P(head_down=-6, lA_out=0))
    return 40, [(0, a), (20, add(a, P(head_down=-2)))], G(20, rock=0.2)


def bow():
    up = add(REST, P(rA_fwd=10, lA_fwd=10))
    down = add(REST, P(body_fwdlean=48, head_down=20, rA_fwd=35, lA_fwd=35, rA_elbow=30, lA_elbow=30))
    return 40, [(0, up), (8, down), (24, down), (32, up)], G(40, rock=0)


def cheer():
    a = add(REST, P(rA_out=160, lA_out=160, rA_elbow=10, lA_elbow=10, body_up=3.0, head_down=-15, rL_knee=30,
                    lL_knee=30, rL_fwd=15, lL_fwd=15))
    b = add(REST, squat(28), P(rA_out=130, lA_out=130, rA_elbow=60, lA_elbow=60, head_down=-5))
    return 14, [(0, a), (7, b)], G(7, bob=4, rock=0.3)


def shrug():
    a = add(REST, ik("r", (8.5, 18.0, -6.0), (1, -0.9, 0.1)), ik("l", (8.5, 18.0, -6.0), (1, -0.9, 0.1)),
            P(head_tilt=14, head_down=-4, body_up=0.6))
    b = add(REST, P(rA_out=10, lA_out=10, head_tilt=0))
    return 30, [(0, b), (6, a), (20, a), (26, b)], G(15, rock=0.4)


def point():
    a = add(REST, P(rA_fwd=95, rA_elbow=0, rA_twist=10, head_turn=0, body_lean=-3, lA_out=10, torso_turn=-8))
    b = add(a, P(rA_fwd=-6, body_up=0.4))
    return 20, [(0, a), (10, b)], G(10, bob=3, rock=0.5)


def laugh():
    a = add(REST, ik("r", (2.0, 15.0, -6.0), (1, -0.5, 0.3)), ik("l", (2.0, 15.0, -6.0), (1, -0.5, 0.3)),
            P(body_fwdlean=18, head_down=-25, torso_bend=10))
    b = add(a, P(body_fwdlean=-8, head_down=-15, body_up=0.6))
    return 8, [(0, a), (4, b)], G(4, bounce=4, rock=0.3)


def cry():
    a = add(REST, ik("r", (1.6, 27.0, -5.5), (1, -0.5, -0.4)), ik("l", (1.6, 27.0, -5.5), (1, -0.5, -0.4)),
            P(head_down=30, torso_bend=18, body_fwdlean=6))
    b = add(a, P(head_turn=12, body_up=-0.5))
    c = dict(b); c["head.turn"] = -12
    return 16, [(0, a), (4, b), (8, a), (12, c)], G(8, bounce=3, rock=0.2)


def t_pose():
    a = add(P(rA_out=90, lA_out=90, head_down=-4))
    return 40, [(0, a), (20, add(a, P(body_twist=360 * 0)))], G(40, rock=0)


def default_dance():
    up = add(REST, P(rA_fwd=60, rA_elbow=100, rA_out=20, lA_fwd=60, lA_elbow=100, lA_out=20, head_down=6))
    out = add(REST, P(rA_fwd=20, rA_out=110, rA_elbow=20, lA_fwd=20, lA_out=110, lA_elbow=20, rL_out=20,
                      body_up=1.2))
    side = add(REST, squat(22), P(rA_fwd=90, rA_twist=60, rA_elbow=80, lA_fwd=-20, lA_elbow=40, body_lean=-10,
                                  head_turn=-20))
    return 32, [(0, up), (4, out), (8, up), (12, mirror(out)), (16, side), (20, up), (24, mirror(side)),
                (28, up)], G(4, bounce=6, bob=6)


def jumping_jacks():
    a = add(REST, P(rA_out=170, lA_out=170, rL_out=24, lL_out=24, body_up=2.4))
    b = add(REST, squat(18), P(rA_out=8, lA_out=8))
    return 12, [(0, a), (6, b)], G(6, bob=4, rock=0)


def air_guitar():
    a = add(REST, ik("l", (-4.5, 19.5, -8.0), (1, -0.5, 0.2)), ik("r", (1.0, 15.0, -6.0), (1, -0.3, 0.4)),
            P(body_fwdlean=8, head_down=14, rL_fwd=20, rL_knee=40, body_lean=-6))
    b = add(a, P(rA_fwd=-25, rA_elbow=20, head_down=22, body_up=-0.6))
    return 8, [(0, a), (4, b)], G(4, bounce=3, bob=10, rock=0.6)


def heart_hands():
    h = add(REST, ik("r", (0.6, 25.0, -8.0), (1, -0.4, -0.3)), ik("l", (0.6, 25.0, -8.0), (1, -0.4, -0.3)),
            P(head_tilt=10))
    h2 = add(h, P(head_tilt=-10, body_up=0.3))
    return 20, [(0, h), (10, h2)], G(10, bob=3, rock=0.7)


def sleepy():
    a = add(REST, P(head_down=38, torso_bend=14, rA_fwd=8, lA_fwd=8, rA_out=-2, lA_out=-2))
    b = add(a, P(head_down=20, torso_bend=6, head_tilt=10))
    yawn = add(REST, P(rA_out=155, lA_out=155, rA_elbow=70, lA_elbow=70, head_down=-25, body_up=0.6))
    return 60, [(0, a), (15, b), (30, a), (40, yawn), (50, a)], G(30, rock=0)


def zombie():
    a = add(REST, P(rA_fwd=88, lA_fwd=92, rA_out=-4, lA_out=-6, head_tilt=18, head_down=10, body_lean=6,
                    rL_fwd=15, rL_knee=20))
    b = add(a, P(head_tilt=-30, body_lean=-12, rL_fwd=-15, rL_knee=-20, lL_fwd=15, lL_knee=20))
    return 30, [(0, a), (15, b)], G(15, rock=0)


def chicken():
    a = add(REST, ik("r", (6.5, 19.5, 1.0), (1, 0.3, 0.6)), ik("l", (6.5, 19.5, 1.0), (1, 0.3, 0.6)),
            P(head_down=-10, body_fwdlean=12, rL_fwd=10, rL_knee=20))
    b = add(a, P(rA_out=35, lA_out=35, head_down=10, body_up=0.5))
    return 6, [(0, a), (3, b)], G(6, bounce=3, rock=0.4)


def headbang():
    a = add(REST, P(head_down=40, torso_bend=22, rA_out=35, lA_out=35, rA_elbow=40, lA_elbow=40))
    b = add(REST, P(head_down=-20, torso_bend=0, rA_out=25, lA_out=25, rA_elbow=30, lA_elbow=30))
    return 8, [(0, a), (4, b)], G(4, bounce=5, rock=0.3, head_lag=0.5)


def raise_the_roof():
    up = add(REST, P(rA_out=158, lA_out=158, rA_elbow=85, lA_elbow=85, rA_twist=60, lA_twist=60, head_down=-10))
    mid = add(REST, squat(20), P(rA_out=110, lA_out=110, rA_elbow=110, lA_elbow=110, rA_twist=60, lA_twist=60))
    return 10, [(0, up), (5, mid)], G(5, bob=5)


def disco():
    a = add(REST, P(rA_out=150, rA_fwd=20, rA_elbow=0, lA_fwd=10, lA_out=-10, lA_elbow=30,
                    body_lean=-10, head_turn=-20, rL_out=14))
    b = add(REST, P(rA_out=-20, rA_fwd=30, rA_elbow=0, lA_fwd=10, lA_out=10, lA_elbow=30,
                    body_lean=8, head_turn=15, head_down=10, lL_fwd=15, lL_knee=30))
    return 16, [(0, a), (8, b)], G(4, bounce=4, bob=4)


def robot():
    poses = [add(REST, P(rA_fwd=90, rA_elbow=90, lA_fwd=0, lA_elbow=90, lA_twist=90, head_turn=30)),
             add(REST, P(rA_fwd=0, rA_elbow=90, rA_twist=90, lA_fwd=90, lA_elbow=90, head_turn=-30)),
             add(REST, P(rA_out=90, rA_elbow=90, lA_out=90, lA_elbow=-0, head_turn=0, body_twist=30)),
             add(REST, P(rA_fwd=90, lA_fwd=90, rA_elbow=0, lA_elbow=0, body_twist=-30))]
    keys = []
    for i, p in enumerate(poses):  # snap, then hold (robotic)
        keys.append((i * 10, p))
        keys.append((i * 10 + 7, p))
    return 40, keys, G(10, rock=0, arm_lag=0, head_lag=0)


def wave():
    up = add(REST, P(rA_out=155, rA_fwd=10, rA_twist=-20, rA_elbow=30, head_turn=12, head_down=-8,
                     body_lean=-4))
    up2 = add(up, P(rA_out=-40, rA_elbow=30))
    return 16, [(0, up), (4, up2), (8, up), (12, up2)], G(8, bounce=3, bob=3)


def clap():
    open_ = add(REST, ik("r", (5.5, 19.0, -6.5), (1, -0.5, -0.1)), ik("l", (5.5, 19.0, -6.5), (1, -0.5, -0.1)),
                P(head_down=2))
    shut = add(REST, ik("r", (0.4, 17.5, -8.0), (1, -0.5, -0.2)), ik("l", (0.4, 17.5, -8.0), (1, -0.5, -0.2)),
               P(head_down=10), squat(10))
    return 10, [(0, open_), (5, shut)], G(10, bounce=3, bob=3, arm_lag=0.5, rock=0.7)


def facepalm():
    a = add(REST, ik("r", (0.6, 26.0, -6.6), (0.7, -0.6, -0.5)), ik("l", (3.0, 15.5, -4.5), (1, -0.4, 0.3)),
            P(head_down=26, torso_bend=12))
    b = add(a, P(head_turn=14, head_tilt=5))
    c = dict(b); c["head.turn"] = -14; c["head.tilt"] = -5
    return 30, [(0, a), (8, b), (15, a), (22, c)], G(15, bob=2, rock=0.4)


def sit():
    a = add(REST, P(body_up=-11.0, rL_fwd=86, lL_fwd=86, rL_out=6, lL_out=6, rL_knee=4, lL_knee=4,
                    rA_fwd=42, lA_fwd=42, rA_elbow=20, lA_elbow=20, torso_bend=6, head_down=6))
    b = add(a, P(torso_bend=2, head_down=-2, head_turn=10))
    return 60, [(0, a), (30, b)], G(30, rock=0)


DANCES = [
    ("side_bounce", "Billy Bounce", billy_bounce),
    ("floss", "Floss", floss),
    ("hype_punch", "Hype", hype),
    ("loser_l", "Take the L", take_the_l),
    ("side_swing", "Side Swing", side_swing),
    ("squat_shuffle", "Squat Shuffle", squat_shuffle),
    ("cloud_walk", "Goosebumps", goosebumps),
    ("freestyle", "Freestyle", freestyle),
    ("scuba", "Scuba", scuba),
    ("wave", "Wave", wave),
    ("dab", "Dab", dab),
    ("thumbs_up", "Thumbs Up", thumbs_up),
    ("salute", "Salute", salute),
    ("bow", "Bow", bow),
    ("cheer", "Cheer", cheer),
    ("shrug", "Shrug", shrug),
    ("point", "Point", point),
    ("laugh", "Laugh", laugh),
    ("cry", "Cry", cry),
    ("t_pose", "T-Pose", t_pose),
    ("default_dance", "Default Dance", default_dance),
    ("jumping_jacks", "Jumping Jacks", jumping_jacks),
    ("air_guitar", "Air Guitar", air_guitar),
    ("heart_hands", "Heart Hands", heart_hands),
    ("sleepy", "Sleepy", sleepy),
    ("zombie", "Zombie", zombie),
    ("chicken", "Chicken", chicken),
    ("headbang", "Headbang", headbang),
    ("raise_the_roof", "Raise the Roof", raise_the_roof),
    ("disco", "Disco", disco),
    ("robot", "Robot", robot),
    ("clap", "Clap", clap),
    ("facepalm", "Facepalm", facepalm),
    ("sit", "Sit", sit),
]


def groove_pose(g, t):
    beat = g["beat"]
    ph = 2 * math.pi * (t / beat + g["phase"])
    q = {}
    if g["bounce"]:
        q = squat(g["bounce"] * (0.5 - 0.5 * math.cos(ph)))
    if g["bob"]:
        q["head.down"] = q.get("head.down", 0) + g["bob"] * math.sin(ph)
    if g["sway"]:
        q["torso.turn"] = q.get("torso.turn", 0) + g["sway"] * math.sin(ph / 2)
    k = g["rock"]
    if k:
        # weight rocks from leg to leg every 2 beats: one knee pops forward, hips sway & twist,
        # head counter-tilts, elbows bounce. This is what makes it feel like a living MC emote.
        w = math.sin(ph / 2)
        kn = 16 * k
        rb = kn * (0.5 + 0.5 * w)
        lb = kn * (0.5 - 0.5 * w)
        r = {"rL.fwd": rb, "rL.knee": 2 * rb, "lL.fwd": lb, "lL.knee": 2 * lb,
             "body.lean": 5 * k * w, "body.shift": -1.0 * k * w,
             "body.twist": 9 * k * math.sin(ph / 2 + math.pi / 2),
             "head.tilt": -6 * k * w, "head.turn": 5 * k * math.sin(ph / 2 + math.pi / 2),
             "torso.bend": 4 * k * (0.5 - 0.5 * math.cos(ph)),
             "rA.elbow": 10 * k * math.sin(ph + 0.6), "lA.elbow": 10 * k * math.sin(ph + 0.6 + math.pi),
             "rA.out": 4 * k * w, "lA.out": -4 * k * w}
        q = add(q, r)
    return q


# ------------------------------------------------------------------ interpolation
def sample_loop(period, keys, t):
    """Periodic Catmull-Rom (non-uniform, finite-difference tangents) on semantic channels."""
    keys = sorted(keys, key=lambda k: k[0])
    t = t % period
    ext = [(k[0] - period, k[1]) for k in keys] + keys + [(k[0] + period, k[1]) for k in keys] \
        + [(k[0] + 2 * period, k[1]) for k in keys]
    for j in range(1, len(ext) - 2):
        if ext[j][0] <= t < ext[j + 1][0]:
            break
    (tm, Km), (t0, K0), (t1, K1), (tp, Kp) = ext[j - 1], ext[j], ext[j + 1], ext[j + 2]
    u = (t - t0) / (t1 - t0)
    h = t1 - t0
    chans = set()
    for _, k in keys:
        chans |= set(k)
    out = {}
    for c in chans:
        pm, p0, p1, pp = (K.get(c, 0.0) for K in (Km, K0, K1, Kp))
        m0 = (p1 - pm) / (t1 - tm) * h
        m1 = (pp - p0) / (tp - t0) * h
        u2, u3 = u * u, u * u * u
        out[c] = ((2 * u3 - 3 * u2 + 1) * p0 + (u3 - 2 * u2 + u) * m0 +
                  (-2 * u3 + 3 * u2) * p1 + (u3 - u2) * m1)
    return out


def smooth(x):
    return x * x * (3 - 2 * x)


def build(dance_id, name, fn):
    period, keys, g = fn()

    def full(t):
        base = sample_loop(period, keys, t)
        arms = sample_loop(period, keys, t - g["arm_lag"])
        head = sample_loop(period, keys, t - g["head_lag"])
        for c in set(arms) | set(head):
            if c[:2] in ("rA", "lA"):
                base[c] = arms.get(c, 0.0)
            elif c.startswith("head."):
                base[c] = head.get(c, 0.0)
        return add(base, groove_pose(g, t))

    frames = []
    start = full(0)
    for tick in range(0, INTRO + period + 1):
        if tick < INTRO:
            w = smooth(tick / INTRO)
            sem = {c: v * w for c, v in start.items()}
        else:
            sem = full(tick - INTRO)
        frames.append((tick, to_raw(sem)))
    # collect channels that ever move
    moves = []
    used = set()
    for _, raw in frames:
        for bone, ch in raw.items():
            for k, v in ch.items():
                if abs(v) > 1e-4:
                    used.add((bone, k))
    # animate every channel of a bone we touch (so vanilla motion does not leak in)
    bones_used = {b for b, _ in used}
    for tick, raw in frames:
        mv = {"tick": tick, "easing": "LINEAR"}
        for bone in sorted(bones_used):
            vals = {}
            for k, v in raw[bone].items():
                if bone == "body" and k in ("x", "y", "z"):
                    vals[k] = round(v, 4)
                elif k == "bend":
                    vals[k] = round(v, 4)
                else:
                    vals[k] = round(v, 2)
            mv[bone] = vals
        moves.append(mv)
    end = INTRO + period
    doc = {
        "version": 3,
        "name": dance_id,
        "description": "Emote Wheel dance",
        "author": "EmoteWheel",
        "applyBendToOtherBones": True,
        "emote": {
            "isLoop": True,
            "returnTick": INTRO + 1,
            "beginTick": 0,
            "endTick": end,
            "stopTick": end + 1,
            "degrees": True,
            "easeBeforeKeyframe": False,
            "moves": moves,
        },
    }
    return doc, frames, period


def stop_anim():
    """Empty play-once animation used to fade back to normal when an emote stops."""
    return {
        "version": 3, "name": "stop", "applyBendToOtherBones": True,
        "emote": {"isLoop": False, "returnTick": 0, "beginTick": 0, "endTick": 8, "stopTick": 9,
                  "degrees": True, "moves": [{"tick": 0, "easing": "LINEAR", "body": {"x": 0}},
                                             {"tick": 8, "easing": "LINEAR", "body": {"x": 0}}]},
    }


# ------------------------------------------------------------------ preview
def draw_frame(raw, size=230):
    img = Image.new("RGB", (size * 2, size), (24, 28, 36))
    d = ImageDraw.Draw(img)
    segs = fk(raw)
    s = size / 40.0
    cols = {"rA": (240, 90, 90), "lA": (90, 140, 240), "rL": (240, 160, 90), "lL": (90, 220, 200),
            "torso": (230, 230, 230), "head": (255, 255, 120), "nose": (255, 80, 255)}
    for view in (0, 1):
        ox = view * size + size / 2
        oy = size * 0.92
        d.line([(view * size, oy), (view * size + size, oy)], fill=(70, 70, 70))
        for k, pts in segs.items():
            xy = []
            for p in pts:
                if view == 0:  # front view: viewer faces player, player's right appears on viewer's left
                    x = -p[0]
                else:  # side view from player's right: front (-z) to the right
                    x = -p[2]
                xy.append((ox + x * s, oy - p[1] * s))
            d.line(xy, fill=cols[k], width=3 if k != "nose" else 2)
    return img


def preview(dance_id, frames, period):
    picks = [INTRO + int(round(period * f / 8)) for f in range(8)]
    if os.environ.get("ALL"):
        picks = list(range(INTRO, INTRO + period, max(1, period // 16)))[:16]
    tiles = [draw_frame(frames[t][1]) for t in picks]
    w, h = tiles[0].size
    sheet = Image.new("RGB", (w * 4, h * 2))
    for i, t in enumerate(tiles):
        sheet.paste(t, ((i % 4) * w, (i // 4) * h))
    sheet.save(os.path.join(PREV, f"{dance_id}.png"))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(PREV, exist_ok=True)
    index = []
    for did, name, fn in DANCES:
        doc, frames, period = build(did, name, fn)
        with open(os.path.join(OUT, did + ".json"), "w") as f:
            json.dump(doc, f, separators=(",", ":"))
        preview(did, frames, period)
        index.append((did, name, period))
        print(f"{did:14s} {period:3d} ticks  {os.path.getsize(os.path.join(OUT, did + '.json')) // 1024} KB")
    with open(os.path.join(OUT, "stop.json"), "w") as f:
        json.dump(stop_anim(), f)
