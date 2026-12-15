"""Preview 4. Fit the local seating, fixed gear and low-speed model."""

import math
from hashlib import sha256
from math import cos, exp, pi, sin

import build_c182t_rap_cockpit as base


def translate(x, y, z):
    return f"ANIM_trans {x:.6f} {y:.6f} {z:.6f} {x:.6f} {y:.6f} {z:.6f} 0 0 none"


def gear(s):
    # OBJ coordinates in metres. Pivot points measured on the unfaired meshes.
    prefix = "sim/flightmodel2/gear/"

    def bind(s, name, start, size, commands):
        batch = f"# {name}\nTRIS {start} {size}"
        return base.replace_once(
            s, batch, "\n".join(["ANIM_begin", *commands, batch, "ANIM_end"])
        )

    for index, side in enumerate([0, -1, 1]):
        x, y, z = (1.3716 * side, -0.8328, 1.3731) if side else (0, -1.00755, -0.2546)
        compression = prefix + f"tire_vertical_deflection_mtr[{index}]"
        roll = prefix + f"tire_rotation_angle_deg[{index}]"
        center = translate(x, y, z)
        undo = translate(-x, -y, -z)
        if side:
            name = "L" if side < 0 else "R"
            # Spring legs pivot from the inboard mount. Counter-rotate the hubs.
            leg = [
                translate(0.40 * side, -0.44, z),
                f"ANIM_rotate 0 0 1 {-12 * side} {6 * side} 0 .30 {compression}",
                translate(-0.40 * side, 0.44, -z),
            ]
            s = bind(s, "MainStrut." + name, 50280 if side < 0 else 51138, 858, leg)
            joint = leg + [
                center,
                f"ANIM_rotate 0 0 1 {12 * side} {-6 * side} 0 .30 {compression}",
            ]
            batch = ("MainWheel." + name, 51996 if side < 0 else 56796)
        else:
            joint = [
                f"ANIM_trans 0 -.085 0 0 .215 0 0 .3 {compression}",
                center,
                f"ANIM_rotate 0 1 0 10 -10 -10 10 {prefix}tire_steer_actual_deg[0]",
            ]
            s = bind(s, "NoseWheelFork", 61596, 2928, joint + [undo])
            batch = ("FrontWheel", 45480)
        s = bind(
            s, *batch, 4800, joint + [f"ANIM_rotate 1 0 0 0 -360 0 360 {roll}", undo]
        )
    return s


def seats(obj):
    # Keep belt paths, upholstery UVs and hardware. Reshape both seat rows
    # in their original coordinates, including coincident seam vertices.
    for row, digest in [
        ("front", "3c382aa421634db035f64a845958b2621ffd04264acf863a5766802836a85179"),
        ("rear", "44913e6189d0607e881d3c1a0936e8021d86995935f007bcb5270b5338ac9eaf"),
    ]:
        f = obj / f"cockpit_seats_{row}.obj"
        if sha256(f.read_bytes()).hexdigest() != digest:
            raise ValueError("Unexpected seat revision")
        lines = f.read_text().splitlines()
        for i, l in enumerate(lines):
            if not l.startswith("VT "):
                continue
            a = l.split()
            x, y, z = map(float, a[1:4])
            if y < -0.37:
                continue
            u = abs(x) - 0.248
            # Broader upper cushion, lower lumbar bolster and raised headrests.
            lift = max(0, min(1, (y - 0.20) / 0.12))
            factor = max(0, min(1, (y + 0.37) / 0.16))
            width = 1 + 0.039 * factor + 0.023 * lift
            front = 1.205 if row == "front" else 2.124
            if -0.235 < y < 0.245 and abs(u) < 0.205:
                blend = min(1, max(0, (front + 0.085 + 0.27 * y - z) / 0.06))
                w = cos(pi * u / 0.41) ** 2
                z -= (
                    blend
                    * w
                    * cos(pi * (y - 0.005) / 0.48) ** 2
                    * (0.009 + 0.028 * exp(-(((y + 0.095) / 0.098) ** 2)))
                )
            a[1:4] = [f"{x * width:.7f}", f"{y + 0.029 * lift:.7f}", f"{z:.7f}"]
            lines[i] = " ".join(a)
        f.write_text("\n".join(lines) + "\n")


def apply(out, turbo):
    seats(out / "objects")
    p = out / base.EXT
    p.write_text(hubs(gear(p.read_text())))
    p = out / base.ACF
    s = base.replace_once(
        p.read_text(), "P acf/_flap1_cl 0.858891428", "P acf/_flap1_cl 1.62"
    )
    if turbo:
        s = base.replace_once(
            s,
            "P acf/_RSC_idlespeed_ENGN 500.000000000",
            "P acf/_RSC_idlespeed_ENGN 650.000000000",
        )
    # The native reciprocating idle governor responds to both idle stops.
    ratio = "1.23" if turbo else "1.25"
    for i in range(2):
        key = f"P acf/_idle_rat/{i} "
        s = base.replace_once(s, key + "1.000000000", key + ratio)
    s = base.replace_once(
        s, "P acf/_ff_rat_idle_PRP 0.150000006", "P acf/_ff_rat_idle_PRP 0.095"
    )
    p.write_text(s)


def hubs(s):
    # Use four plain finishes on the pinned exterior atlas. Draw the rims
    # inside each original wheel transform, rather than copying the animation.
    m = base.Mesh()
    m.uv.update(
        rubber=(0.021484375, 0.4765625),
        darkmetal=(0.89453125, 0.078125),
        alloy=(0.056640625, 0.359375),
        chrome=(0.015625, 0.91015625),
    )
    nv, ni = 16081, 74724
    for start, side in [(45480, 0), (51996, -1), (56796, 1)]:
        begin = len(m.idx)
        cmd = []
        for direction in [side] if side else [-1, 1]:
            old = len(m.idx)
            x, y, z = (
                (side * 1.3716, -0.8328, 1.3731) if side else (0, -1.00755, -0.2546)
            )
            d, r = (68, 88) if side else (50, 68)
            m.turn(
                0,
                0,
                [
                    (d - 24, r, None),
                    (d, r, "darkmetal"),
                    (d + 3, r - 4, "chrome"),
                    (d + 3, r - 9, "alloy"),
                    (d - 3, r - 14, "darkmetal"),
                    (d - 3, 0, "alloy"),
                ],
                40,
            )
            m.turn(
                0,
                0,
                [
                    (d - 3, 24, None),
                    (d + 4, 21, "darkmetal"),
                    (d + 6, 18, "chrome"),
                    (d + 6, 0, "alloy"),
                ],
                24,
            )
            for i in range(6):
                a = i * pi / 3
                m.turn(
                    r * 0.56 * cos(a),
                    r * 0.56 * sin(a),
                    [(d - 2.8, 7, None), (d + 2, 6, "rubber"), (d + 2, 0, "darkmetal")],
                    6,
                )
            cmd += [
                "ANIM_begin",
                translate(x, y, z),
                f"ANIM_rotate 0 1 0 {90 * direction} {90 * direction} 0 0 none",
                f"TRIS {ni + old} {len(m.idx) - old}",
                "ANIM_end",
            ]
        assert len(m.idx) > begin
        batch = f"TRIS {start} 4800"
        s = base.replace_once(s, batch, batch + "\n" + "\n".join(cmd))
    s = base.replace_once(
        s,
        f"POINT_COUNTS {nv} 0 0 {ni}",
        f"POINT_COUNTS {nv + len(m.v)} 0 0 {ni + len(m.idx)}",
    )
    lines = s.splitlines()
    i = next(i for i, line in enumerate(lines) if line.startswith("IDX"))
    lines[i:i] = m.v
    i = max(i for i, line in enumerate(lines) if line.startswith("IDX")) + 1
    lines[i:i] = base.indices([nv + j for j in m.idx])
    return "\n".join(lines) + "\n"


def covers(m):
    # Curved padded headrest faces and dual piping, in millimetres.
    for side in [-1, 1]:
        for cx, cy, z in [(260, 385, 1284), (230, 344, 2187)]:
            m.cmd += [
                "ANIM_begin",
                translate(side * cx / 1000, cy / 1000, z / 1000),
                "ANIM_rotate 0 1 0 180 180 0 0 none",
            ]

            def point(i, r, d):
                a = i * pi / 36

                def scale(v):
                    return math.copysign(abs(v) ** 0.55, v)

                return (116 * r * scale(cos(a)), 48 * r * scale(sin(a)), d)

            spans = [
                (1, -47),
                (1, -12),
                (0.98, -5),
                (0.94, 0),
                (0.91, 2),
                (0.87, 3),
                (0.68, 6),
                (0, 6),
            ]
            for (r, d), (R, D), color in zip(
                spans,
                spans[1:],
                ["rubber", "darkmetal", "navy", "alloy", "navy", "edge", "edge"],
            ):
                for i in range(72):
                    m.quad(
                        [
                            point(i, r, d),
                            point(i + 1, r, d),
                            point(i + 1, R, D),
                            point(i, R, D),
                        ],
                        (0, 0, 1),
                        color,
                    )
            m.label(0, 0, 6.3, 128, 14, "S K Y L A N E", "edge")
            m.group("Seat insert")
            m.cmd.append("ANIM_end")
