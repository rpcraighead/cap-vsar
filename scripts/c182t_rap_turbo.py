"""Additional T182T geometry using native X-Plane oxygen and temperature data."""

import math
import tempfile
from pathlib import Path

import build_c182t_rap_cockpit as base

O2 = "sim/cockpit2/oxygen/"
VALVE = O2 + "actuators/o2_valve_on"
COUNT = O2 + "actuators/num_plugged_in_o2"
PRESSURE = O2 + "indicators/o2_bottle_pressure_psi"
TEMP = "sim/flightmodel2/engines/ITT_deg_cel[0]"
CEILING = (
    "ANIM_trans 0 .638 .934 0 .638 .934 0 0 none\nANIM_rotate 1 0 0 90 90 0 0 none"
)


def offset(x, y, z=0):
    return f"ANIM_trans {x} {y} {z} {x} {y} {z} 0 0 none"


def dial(m, x, y, z, r):
    m.turn(
        x,
        y,
        [
            (z - 4, r, None),
            (z, r, "rubber"),
            (z + 1, r - 1, "alloy"),
            (z + 1, r - 2, "chrome"),
            (z + 0.5, r - 3, "rubber"),
            (z + 0.5, 0, "black"),
        ],
        64,
    )


def ceiling(m):
    m.cmd += ["ANIM_begin", CEILING]
    m.box(0, 0, 0, 188, 211, 44, "edge")
    m.box(0, 0, 1, 184, 207, 2, "panel")
    for x in (-85, 85):
        for y in (-96, 96):
            base.screw(m, x, y, 1)
    m.label(0, -89, 1.3, 99, 8, "O X Y G E N")
    for x in (-57, 57):
        dial(m, x, -48, 4, 19)
        m.turn(
            x,
            -48,
            [
                (4.7, 12, None),
                (6, 11, "chrome"),
                (6.5, 8, "darkmetal"),
                (6.6, 0, "groove"),
            ],
        )
    m.label(-57, -20, 1.3, 33, 6, "PILOT")
    m.label(57, -20, 1.3, 33, 6, "COPILOT")
    dial(m, 0, -38, 4, 32)
    for j in range(21):
        theta = math.radians(225 - j * 13.5)
        for r in range(24 if j % 5 == 0 else 26, 29):
            m.box(
                r * math.cos(theta),
                -38 + r * math.sin(theta),
                4.85,
                1.15,
                1.15,
                0.2,
                "white",
            )
        if j % 5 == 0:
            m.label(
                18 * math.cos(theta),
                -38 + 18 * math.sin(theta),
                5,
                4 if j < 10 else 7,
                4.4,
                str(j),
                "black",
            )
    m.label(0, -26, 5, 20, 3.3, "PSI x100", "black")
    m.box(-46, 43, 2, 11, 62, 2, "groove")
    m.label(-46, 4, 1.3, 13, 5, "OFF")
    m.label(-46, 83, 1.3, 11, 5, "ON")
    m.label(36, 6, 1.3, 53, 6, "CONNECTED")
    dial(m, 36, 48, 4, 19)
    for j in range(5):
        a = math.radians(210 - j * 60)
        m.label(36 + 28 * math.cos(a), 48 + 28 * math.sin(a), 1.4, 5, 6, str(j))
    m.group("Four-place overhead oxygen console")
    m.box(0, -28, 5.5, 1.4, 25, 0.5, "white")
    m.turn(0, -38, [(5.6, 3, None), (6, 0, "alloy")])
    m.group(
        "Bottle pressure",
        offset(0, -0.038)
        + f"\nANIM_rotate 0 0 1 135 -135 0 2000 {PRESSURE}\n"
        + offset(0, 0.038),
    )
    m.turn(
        36,
        48,
        [(5, 16, None), (14, 16, "rubber"), (15, 14, "darkmetal"), (15, 0, "black")],
        36,
        0.9,
    )
    m.box(36, 58, 15.3, 2.3, 10, 0.4, "white")
    m.group(
        "People connected",
        offset(0.036, 0.048)
        + f"\nANIM_rotate 0 0 1 120 -120 0 4 {COUNT}\n"
        + offset(-0.036, -0.048),
    )
    m.box(-46, 22, 12, 7, 10, 11, "alloy")
    m.box(-46, 22, 18, 30, 14, 7, "red")
    m.box(-46, 22, 18.3, 22, 2, 0.4, "white")
    m.group("Shutoff", f"ANIM_trans 0 0 0 0 .042 0 0 1 {VALVE}")
    m.cmd.append("ANIM_end")
    for x in (-0.38, 0.38):
        m.cmd += [
            "ANIM_begin",
            offset(x, 0.581, 1.696),
            "ANIM_rotate 1 0 0 90 90 0 0 none",
        ]
        m.box(0, 0, 0, 65, 69, 34, "panel")
        dial(m, 0, 0, 4, 19)
        m.turn(
            0,
            0,
            [
                (4.7, 12, None),
                (6, 11, "chrome"),
                (6.5, 8, "darkmetal"),
                (6.6, 0, "groove"),
            ],
        )
        m.label(0, -26, 0.25, 22, 5, "OXYGEN")
        m.group("Rear oxygen fitting")
        m.cmd.append("ANIM_end")


def monitor(m):
    # The X1000 pages are left intact. This is an auxiliary ITT-derived estimate.
    m.box(399, 36, 361, 153, 51, 6, "edge")
    m.box(399, 36, 362, 149, 47, 2, "black")
    for x in (329, 469):
        for y in (17, 55):
            base.screw(m, x, y, 362)
    m.group("Temperature instrument")
    m.cmd += ["ANIM_begin", "ANIM_hide 0 9.9 sim/cockpit2/electrical/bus_volts[0]"]
    m.label(377, 51, 362.4, 70, 6, "TIT EST   /   °F", "black")
    m.label(443, 51, 362.4, 32, 6, "1685", "black")
    m.box(399, 37, 362.5, 120, 3, 0.5, "darkmetal")
    m.box(404.25, 37, 362.8, 100.5, 3, 0.3, "green")
    m.box(456.75, 37, 362.9, 4.5, 4, 0.4, "red")
    for j in range(9):
        x = 339 + 15 * j
        m.box(x, 33, 363, 0.7, 4, 1, "white")
        if j % 2 == 0:
            m.label(x, 25, 363, 17, 4.8, str(1300 + 50 * j), "black")
    m.group("TIT estimate scale")
    for color, limits in [("white", "918.3333 9999"), ("red", "-9999 918.3332")]:
        m.box(339, 39, 364, 2.4, 12, 1, color)
        m.box(339, 44, 364, 5, 2, 1, color)
        m.group(
            "Thermal pointer",
            f"ANIM_hide {limits} {TEMP}\nANIM_trans_begin {TEMP}\nANIM_trans_key 0 0 0 0\nANIM_trans_key 704.4444 0 0 0\nANIM_trans_key 926.6667 .120 0 0\nANIM_trans_key 3000 .120 0 0\nANIM_trans_end",
        )
    m.cmd.append("ANIM_end")


def access(m):
    m.cmd += [
        "ANIM_begin",
        offset(-0.55, 0.111, 2.74),
        "ANIM_rotate 0 1 0 -87 -87 0 0 none",
    ]
    dial(m, 0, 0, 1, 48)
    m.turn(0, 0, [(1.6, 44, None), (2, 42, "chrome"), (2, 0, "white")], 64)
    m.box(0, 0, 2.5, 64, 21, 1, "navy")
    m.label(0, 0, 2.8, 52, 8, "OXYGEN", "navy")
    for x in (-28, 28):
        for y in (-23, 23):
            base.screw(m, x, y, 2)
    m.group("Left tailcone filler cover")
    m.cmd.append("ANIM_end")


def touch(p):
    m = base.Mesh()
    m.box(-46, 43, 19, 36, 64, 20, "black")
    m.group(
        "Valve", "", "ATTR_manip_command hand sim/oxy/crew_valve_toggle Oxygen valve"
    )
    m.box(36, 48, 16, 40, 40, 18, "black")
    m.group(
        "Users", "", f"ATTR_manip_axis_knob rotate_small 0 4 1 1 {COUNT} Oxygen users"
    )
    lines = p.read_text().splitlines()
    pos = next(i for i, l in enumerate(lines) if l.startswith("POINT_COUNTS"))
    _, nv, _, _, ni = map(str, lines[pos].split())
    lines[pos] = f"POINT_COUNTS {int(nv) + len(m.v)} 0 0 {int(ni) + len(m.idx)}"
    i = next(i for i, l in enumerate(lines) if l.startswith("IDX"))
    lines[i:i] = m.v
    i = max(i for i, l in enumerate(lines) if l.startswith("IDX")) + 1
    lines[i:i] = base.indices([int(nv) + k for k in m.idx])
    lines += ["ATTR_draw_disable", "ATTR_no_shadow", "ANIM_begin", CEILING]
    for _, key, a, b in m.hit:
        lines += [key, f"TRIS {int(ni) + a} {b - a}", "ATTR_manip_none"]
    lines += ["ANIM_end", "ATTR_draw_enable"]
    p.write_text("\n".join(lines) + "\n")


def apply(out):
    p = out / base.ACF
    s = base.replace_once(
        p.read_text(), "P acf/_o2_bottle_liter 0\n", "P acf/_o2_bottle_liter 1416\n"
    )
    touch(out / base.COCKPIT)
    obj = out / "objects"
    slots = []
    for n, src, name in [(29, 27, "TurboConsole"), (30, 15, "TurboFiller")]:
        m = base.Mesh()
        if n == 29:
            m.atlas.paste("#15a754", (0, 190, 128, 222))
            m.lit.paste("#084a1d", (0, 190, 128, 222))
            m.uv["green"] = (64 / 2048, 1 - 206 / 2048)
            m.cmd.append(
                "ATTR_light_level 0 1 sim/cockpit2/electrical/instrument_brightness_ratio[0]"
            )
            ceiling(m)
            monitor(m)
        else:
            access(m)
        with tempfile.TemporaryDirectory(dir=obj) as d:
            tmp = Path(d)
            m.finish(tmp)
            text = (tmp / "prop_lever.obj").read_text()
            for a, b in [
                ("prop_lever", name),
                ("RAP182_LIT", name + "_LIT"),
                ("RAP182_NRM", name + "_NRM"),
            ]:
                (tmp / (a + ".png")).rename(obj / (b + ".png"))
                text = text.replace(a + ".png", b + ".png")
            (obj / (name + ".obj")).write_text(text)
        for line in s.splitlines():
            if line.startswith(f"P _obja/{src}/"):
                if "_v10_att_file_stl " in line:
                    line = line.split("stl ")[0] + "stl " + name + ".obj"
                if "_v10_is_internal " in line:
                    line = line.split("internal ")[0] + "internal 0"
                slots.append(line.replace(f"_obja/{src}/", f"_obja/{n}/"))
    p.write_text(
        base.replace_once(
            s, "P _obja/count 29\n", "P _obja/count 31\n" + "\n".join(slots) + "\n"
        )
    )
