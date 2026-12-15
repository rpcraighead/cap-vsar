"""Build a new local CAP 182T cockpit from the native-disc revision. Requires Pillow.
All coordinates in the generator are millimeters. Positive Z faces the seats.
"""

import shutil
import sys
import tempfile
from hashlib import sha256
from itertools import pairwise
from math import cos, hypot, pi, sin
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

PANEL = "objects/cockpit_panel_G1000.obj"
COCKPIT = "Cessna_182T_G1000_cockpit.obj"
EXT = "objects/flightgear_c182t.obj"
ACF = "Cessna_182T_G1000.acf"
HASHES = {
    PANEL: "1131b56719aedca7c254976eac3b493dc056c77f877dfc0f9bcd96f61353a714",
    COCKPIT: "32f9afa78b1dae5518e3fcd761e1b74a1527f3536ad4e880a48c51a5300b8cf2",
    EXT: "9b3615d50b562084c5eb7a2511f983a8a34d2c3f2cb0b3506443a2658b95b921",
    ACF: "13c8725732d029ead8dfe7dbc160564b224bab55bc8df8c0de3329cbac6cc026",
    "objects/prop_lever.obj": "45a079ecb7f3ddc56343ed99a29260ae648a259b6a0130baa99bf8ff46f6cfd1",
}
# Spacing follows photographed socket centers, approximately 71:62. Projection
# is fitted within the donor lower rail rather than treated as a physical scale.
controls = [
    ("Throttle", -53, 89.70, "throttle_ratio", 0, 1),
    ("Propeller RPM", 10, 89.70, "prop_rotation_speed_rad_sec", 209.439510, 251.327412),
    ("Mixture", 65, 71.91, "mixture_ratio", 0, 1),
]
COWL = "sim/cockpit2/engine/actuators/cowl_flap_ratio[0]"
TRIM = "sim/cockpit2/controls/rudder_trim"
COLORS = {
    "panel": "#30333a",
    "edge": "#22262b",
    "black": "#10141b",
    "rubber": "#252832",
    "groove": "#080a0d",
    "chrome": "#ced2d8",
    "alloy": "#8e969e",
    "darkmetal": "#525861",
    "white": "#f5f4e9",
    "blue": "#0d4bb6",
    "navy": "#062c81",
    "lightblue": "#246fea",
    "red": "#ce241a",
    "darkred": "#841510",
    "lightred": "#ee382a",
    "ink": "#eceeea",
}


class Mesh:
    def __init__(self):
        self.v = []
        self.idx = []
        self.cmd = []
        self.hit = []
        self.start = 0
        self.atlas = Image.new("RGB", (2048, 2048), COLORS["panel"])
        self.lit = Image.new("RGB", (2048, 2048), "black")
        self.gloss = Image.new("RGBA", (2048, 2048), (128, 128, 0, 45))
        self.uv = {}
        self.line = 252
        for i, (key, color) in enumerate(COLORS.items()):
            x = i * 128
            self.atlas.paste(color, (x, 0, x + 128, 224))
            spec = (
                205
                if key in ("chrome", "alloy", "darkmetal")
                else 105
                if key in ("red", "blue", "black")
                else 42
            )
            self.gloss.paste(
                (128, 128, 165 if key in ("chrome", "alloy") else 0, spec),
                (x, 0, x + 128, 224),
            )
            self.uv[key] = ((x + 64) / 2048, 1 - 100 / 2048)

    def quad(self, ps, n, mat, uv=None):
        k = len(self.v)
        for j, (x, y, z) in enumerate(ps):
            a, b, c = n[j] if isinstance(n, list) else n
            u, w = uv[j] if uv else self.uv[mat]
            self.v.append(
                f"VT {x / 1000:.7f} {y / 1000:.7f} {z / 1000:.7f} {a:.6f} {b:.6f} {c:.6f} {u:.7f} {w:.7f}"
            )
        self.idx.extend(k + i for i in (0, 2, 1, 0, 3, 2))

    def box(self, x, y, z, w, h, d, m):
        a, b = x - w / 2, x + w / 2
        l, t = y - h / 2, y + h / 2
        self.quad([(a, l, z), (b, l, z), (b, t, z), (a, t, z)], (0, 0, 1), m)
        for (u, v), (U, V), n in [
            ((a, l), (b, l), (0, -1, 0)),
            ((b, l), (b, t), (1, 0, 0)),
            ((b, t), (a, t), (0, 1, 0)),
            ((a, t), (a, l), (-1, 0, 0)),
        ]:
            self.quad([(u, v, z - d), (U, V, z - d), (U, V, z), (u, v, z)], n, m)

    def label(self, x, y, z, w, h, s, bg="panel"):
        f = ImageFont.truetype("DejaVuSans-Bold.ttf", 60)
        r = f.getbbox(s)
        W = r[2] - r[0] + 6
        H = r[3] - r[1] + 4
        t = self.line
        self.line += H + 8
        if t + H > 2048 or W > 2048:
            raise ValueError("Label atlas full")
        self.atlas.paste(COLORS[bg], (0, t - 2, W + 6, t + H + 3))
        for im, color in ((self.atlas, "#efefe9"), (self.lit, "#473c31")):
            ImageDraw.Draw(im).text((5 - r[0], t + 2 - r[1]), s, font=f, fill=color)
        a, b = x - w / 2, x + w / 2
        l, T = y - h / 2, y + h / 2
        self.quad(
            [(a, l, z), (b, l, z), (b, T, z), (a, T, z)],
            (0, 0, 1),
            "panel",
            [
                (u / 2048, 1 - v / 2048)
                for u, v in ((2, t + H), (W + 2, t + H), (W + 2, t), (2, t))
            ],
        )

    def turn(self, x, y, profile, N=40, flute=0):
        # Each station gives z, radius and finish for the preceding span.
        for (z, r, _), (Z, R, m) in pairwise(profile):
            a = Z - z
            b = r - R
            length = hypot(a, b)

            def point(i, z, r):
                ang = i * 2 * pi / N
                rad = r + (flute * (cos(8 * ang) - 1) if r >= 12 else 0)
                return (x + rad * cos(ang), y + rad * sin(ang), z)

            def normal(i, a=a, b=b, length=length):
                ang = (i + 0.5 if N <= 8 else i) * 2 * pi / N
                return (a * cos(ang) / length, a * sin(ang) / length, b / length)

            for i in range(N):
                p, q = normal(i), normal(i if N <= 8 else i + 1)
                self.quad(
                    [
                        point(i, z, r),
                        point(i + 1, z, r),
                        point(i + 1, Z, R),
                        point(i, Z, R),
                    ],
                    [p, q, q, p],
                    m,
                )

    def group(self, name, anim="", manip=""):
        end = len(self.idx)
        self.cmd.append("# " + name)
        if anim:
            self.cmd.extend(["ANIM_begin", anim])
        if manip:
            self.hit.append((anim, manip, self.start, end))
        self.cmd.append(f"TRIS {self.start} {end - self.start}")
        if anim:
            self.cmd.append("ANIM_end")
        self.start = end

    def finish(self, p):
        self.atlas.save(p / "prop_lever.png")
        self.lit.save(p / "RAP182_LIT.png")
        self.gloss.save(p / "RAP182_NRM.png")
        lines = [
            "A",
            "800",
            "OBJ",
            "TEXTURE prop_lever.png",
            "TEXTURE_LIT RAP182_LIT.png",
            "TEXTURE_NORMAL RAP182_NRM.png",
            "NORMAL_METALNESS",
            "GLOBAL_specular 1.0",
            f"POINT_COUNTS {len(self.v)} 0 0 {len(self.idx)}",
            *self.v,
            *indices(self.idx),
            *self.cmd,
        ]
        (p / "prop_lever.obj").write_text("\n".join(lines) + "\n")


def indices(idx):
    for i in range(0, len(idx), 10):
        g = idx[i : i + 10]
        if len(g) == 10:
            yield "IDX10 " + " ".join(map(str, g))
        else:
            for j in g:
                yield f"IDX {j}"


def shift(dx, dy, dz, ref, lo=0, hi=1):
    return f"ANIM_trans 0 0 0 {dx / 1000:.7f} {dy / 1000:.7f} {dz / 1000:.7f} {lo} {hi} {ref}"


def screw(m, x, y, z):
    m.turn(x, y, [(z, 2, None), (z + 1, 1.7, "darkmetal"), (z + 1, 0, "alloy")], 12)
    m.box(x, y, z + 1.1, 2.6, 0.48, 0.2, "black")


def make_controls(m):
    # Cover the C172 donor registration. CAP 487 is the simulator identity.
    m.box(-438.35, 251.55, 365.6, 41, 13.5, 1.5, "edge")
    m.box(-438.35, 251.55, 365.9, 39, 11.8, 0.6, "black")
    m.label(-438.35, 251.55, 366.1, 31, 6.1, "CAP 487", "black")
    m.box(10, -68, 357.5, 208, 62, 3, "edge")
    m.box(10, -68, 358.3, 206, 60, 1, "panel")
    # Raised center placard covers both original two-control legends without
    # covering the alternate static air pull to the left.
    m.box(22, -24, 357, 116, 31, 2, "edge")
    m.box(22, -24, 358, 114, 29, 1.3, "panel")
    m.label(22, -18, 358.25, 69, 5.6, "MAX   2400   RPM")
    m.label(22, -29, 358.25, 76, 4.2, "LYCOMING    IO-540-AB1A5")
    for x in (-31, 75):
        screw(m, x, -23, 358)
    for x in [-89, 109]:
        for y in [-46, -92]:
            screw(m, x, y, 358.3)
    for i, (name, x, travel, ref, lo, hi) in enumerate(controls):
        y = -69
        m.turn(
            x,
            y,
            [
                (358, 20, None),
                (359, 20, "edge"),
                (359.5, 19.3, "alloy"),
                (359.5, 18.7, "white"),
                (360, 17.9, "black"),
                (361, 0, "rubber"),
            ],
        )
        m.turn(
            x,
            y,
            [
                (360, 16, None),
                (366, 16, "darkmetal"),
                (368, 14, "chrome"),
                (368, 0, "alloy"),
            ],
            6,
        )
        if i == 0:
            m.turn(
                x,
                y,
                [
                    (367, 11, None),
                    (378, 11, "darkmetal"),
                    (379, 14, "alloy"),
                    (390, 14, "rubber"),
                    (391, 12, "alloy"),
                    (391, 0, "edge"),
                ],
            )
            for j in range(12):
                a = pi * j / 6
                m.box(x + 13 * cos(a), y + 13 * sin(a), 389, 2.5, 2.5, 9, "black")
        else:
            m.turn(
                x,
                y,
                [
                    (367, 12, None),
                    (375, 11, "chrome"),
                    (376, 10, "alloy"),
                    (376, 5, "chrome"),
                    (376, 0, "groove"),
                ],
            )
        m.label(
            x,
            y + 25,
            358.55,
            [38, 48, 40][i],
            5.6,
            ["THROTTLE", "PROPELLER", "MIXTURE"][i],
        )
        m.label(
            x,
            y - 24,
            358.55,
            [36, 43, 33][i],
            4.1,
            ["PUSH OPEN", "PUSH HIGH RPM", "PULL ICO"][i],
        )
    m.group("Lower rail and fixed collars")
    for i, (name, x, travel, ref, lo, hi) in enumerate(controls):
        y = -69
        z = [396, 381, 381][i] + travel
        data = "sim/cockpit2/engine/actuators/" + ref + "[0]"
        m.turn(
            x,
            y,
            [
                (356, 3.7, None),
                (z, 3.7, "chrome"),
                (z + 1, 7, "alloy"),
                (z + 4, 8, "darkmetal"),
            ],
            24,
        )
        body = ["black", "blue", "red"][i]
        shade = ["groove", "navy", "darkred"][i]
        rim = ["rubber", "lightblue", "lightred"][i]
        prof = [
            (3, 7, None),
            (5, 12, shade),
            (7, 15, body),
            (10, 16, body),
            (12, 15.7, rim),
            (13, 14, shade),
            (16, 14, body),
            (18, 16.7, body),
            (27, 17, body),
            (29, 16.7, rim),
            (30, 15, body),
            (30, 11, shade),
            (30, 0, "black"),
        ]
        m.turn(x, y, [(z + a, r, t) for a, r, t in prof], 60, [0, 0.14, 0.62][i])
        m.turn(
            x,
            y,
            [
                (z + 29.8, 10.6, None),
                (z + 31, 10.6, "alloy"),
                (z + 32, 9.5, "chrome"),
                (z + 32.4, 7.2, "white"),
                (z + 32.6, 0, "chrome"),
            ],
            32,
        )
        m.group(
            name,
            shift(0, 0, -travel, data, lo, hi),
            f"ATTR_manip_drag_axis hand 0 0 -0.070 {lo} {hi} {data} {name}\nATTR_manip_wheel {(hi - lo) * 0.01:.7f}",
        )


def pedestal(m):
    # Retain the elevator trim on the left and microphone on the right.
    m.box(-10, -203, 373, 64, 166, 15, "edge")
    m.box(-10, -203, 374, 62, 164, 1.3, "panel")
    for x in (-37, 17):
        for y in (-126, -280):
            screw(m, x, y, 374)
    m.label(-10, -129, 374.3, 36, 4.7, "RUDDER TRIM")
    m.label(-10, -138, 374.3, 50, 3.6, "NOSE L     |     NOSE R")
    m.box(-10, -146, 375, 45, 4, 1, "groove")
    m.box(-10, -158, 375, 50, 14, 1, "black")
    for x in range(-32, 13, 4):
        m.box(x, -158, 380, 3, 11, 6, "rubber")
    m.label(-10, -177, 374.3, 46, 5.5, "COWL FLAPS")
    m.label(-9, -188, 374.3, 16, 4, "OPEN")
    m.label(-9, -269, 374.3, 22, 4, "CLOSED")
    m.box(-13, -228, 374.8, 8, 69, 1, "groove")
    for i in range(9):
        m.box(3, -258 + 7.5 * i, 375, 8 if i % 2 == 0 else 4, 1, 1, "white")
    m.group("Control pedestal")
    m.box(-31, -146, 377, 3, 6, 3, "white")
    m.box(-31, -158, 380.4, 2, 10, 1, "alloy")
    m.group("Rudder trim index", shift(42, 0, 0, TRIM, -1, 1))
    m.box(-13, -258, 390, 5, 5, 16, "alloy")
    m.turn(
        -13,
        -258,
        [
            (389, 6, None),
            (391, 10, "darkmetal"),
            (403, 11, "black"),
            (406, 10, "rubber"),
            (407, 8, "black"),
            (407, 0, "rubber"),
        ],
        28,
    )
    m.box(-13, -258, 407.5, 11, 1.4, 1, "white")
    m.group(
        "Cowl handle",
        shift(0, 60, 0, COWL),
        f"ATTR_manip_drag_axis hand 0 0.060 0 0 1 {COWL} Cowl flaps\nATTR_manip_wheel 0.05",
    )
    # Hidden broad target for the transverse thumbwheel.
    a = len(m.idx)
    m.box(-10, -158, 381, 51, 16, 8, "black")
    m.hit.append(
        (
            "",
            f"ATTR_manip_drag_axis hand 0.043 0 0 -1 1 {TRIM} Rudder trim\nATTR_manip_wheel 0.02",
            a,
            len(m.idx),
        )
    )


def replace_once(s, old, new):
    if s.count(old) != 1:
        raise ValueError("Unexpected geometry: " + old)
    return s.replace(old, new)


def cockpit(m, s):
    # Draw no duplicate knob meshes. The pick surfaces follow the same animations.
    for k in ("18738", "18768"):
        a = s.index("TRIS " + k + " 30\nANIM_end")
        b = s.rindex("ANIM_begin", 0, a)
        s = s[:b] + s[a + len("TRIS " + k + " 30\nANIM_end\n") :]
    vv = []
    ii = []
    cmd = ["ATTR_draw_disable", "ATTR_no_solid_camera", "ATTR_no_shadow"]
    for anim, manip, start, end in m.hit:
        if anim:
            cmd.extend(["ANIM_begin", anim])
        cmd.extend([manip, f"TRIS {19602 + len(ii)} {end - start}", "ATTR_manip_none"])
        if anim:
            cmd.append("ANIM_end")
        remap = {}
        for j in m.idx[start:end]:
            if j not in remap:
                remap[j] = 5490 + len(vv)
                vv.append(m.v[j])
            ii.append(remap[j])
    if len(vv) + 5490 >= 65536:
        raise ValueError("Cockpit vertex limit")
    s = replace_once(
        s,
        "POINT_COUNTS 5490 0 0 19602",
        f"POINT_COUNTS {5490 + len(vv)} 0 0 {19602 + len(ii)}",
    )
    l = s.splitlines()
    i = next(i for i, r in enumerate(l) if r.startswith("IDX"))
    l[i:i] = vv
    i = max(i for i, r in enumerate(l) if r.startswith("IDX")) + 1
    l[i:i] = list(indices(ii))
    return "\n".join(l + cmd + ["ATTR_draw_enable"]) + "\n"


def apply(dst):
    m = Mesh()
    make_controls(m)
    pedestal(m)
    m.finish(dst / "objects")
    p = dst / PANEL
    s = p.read_text()
    # Skip only the 354 triangles of the two fixed C172 sockets in this exact revision.
    s = replace_once(s, "TRIS 7368 11145", "TRIS 7368 579\nTRIS 9009 9504")
    for old in ("TRIS 19179 450", "TRIS 19629 534"):
        s = replace_once(s, old, "# Replaced by RAP lower rail")
    p.write_text(s)
    p = dst / COCKPIT
    p.write_text(cockpit(m, p.read_text()))
    p = dst / EXT
    s = p.read_text()
    # FlightGear c182s.xml hinge vectors converted from donor XYZ to X-Plane YZX.
    for side, x, angle, i in [("L", -1, -25, 40875), ("R", 1, 25, 40989)]:
        t = f"# CowlFlap.{side}\nTRIS {i} 51\n\n# CowlFlap.{side}.Int\nTRIS {i + 51} 63"

        def center(k, x=x):
            return (
                "ANIM_trans "
                + (
                    f"{k * x * 0.230376:.6f} {k * -0.515989:.6f} {k * -0.474443:.6f} "
                    * 2
                )
                + "0 0 none"
            )

        s = replace_once(
            s,
            t,
            "\n".join(
                [
                    "ANIM_begin",
                    center(1),
                    f"ANIM_rotate {x * 0.97937} .201924 -.00808 0 {angle} 0 1 {COWL}",
                    center(-1),
                    t,
                    "ANIM_end",
                ]
            ),
        )
    p.write_text(s)
    p = dst / ACF
    p.write_bytes(
        p.read_bytes().replace(
            b"Cessna Skylane 182T NAV III (G1000 CAP)",
            b"RAP 182T NAV III - CAP Cockpit Preview",
        )
    )


def build(src, dst):
    src = src.resolve()
    dst = dst.resolve()
    if dst.exists() or src in dst.parents:
        raise ValueError("Choose an unused destination outside the source")
    for f, h in HASHES.items():
        if sha256((src / f).read_bytes()).hexdigest() != h:
            raise ValueError("Unsupported revision: " + f)
    with tempfile.TemporaryDirectory(dir=dst.parent) as d:
        staging = Path(d) / "plane"
        shutil.copytree(src, staging)
        apply(staging)
        staging.rename(dst)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("Usage: build_c182t_rap_cockpit.py ORIGINAL NEW_FOLDER")
    build(*map(Path, sys.argv[1:]))
