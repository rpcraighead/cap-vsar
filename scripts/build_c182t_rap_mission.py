"""Build a CAP observer station and optional turbo variant from local assets."""

import itertools
import re
import shutil
import tempfile
from hashlib import sha256
from math import sqrt
from pathlib import Path

import build_c182t_rap_cockpit as base
import c182t_rap_beta as beta


def engine(s, turbo):
    d = {"name": "RAP 182T NAV III - CAP"}
    if turbo:
        d.update(
            name="RAP T182T Turbo Skylane NAV III - CAP",
            descrip="CAP Turbo Skylane T182T NAV III / Lycoming TIO-540-AK1A / 235 HP",
            m_empty=2023,
            power_max_limit=235,
            fadec_prevents_overboost=1,
            max_MP_limit=32,
            crit_alt_mtr=20000,
            green_hi_CHT=500,
            red_hi_oilT=250,
            green_hi_MP=28,
            green_lo_MP=15,
            red_hi_MP=32,
            green_hi_FF=18,
            red_hi_FF=24,
            red_hi_ITT=1685,
            max_ITT=1685,
            SFC_full_lo_PRP=0.555,
            SFC_full_hi_PRP=0.575,
            SFC_half_lo_PRP=0.45,
            SFC_half_hi_PRP=0.47,
            SFC_recip_rich_ratio=1.06,
        )
    for k, v in d.items():
        s, n = re.subn(
            r"(?m)^(P (?:acf|_engn/0)/_" + k + r" ).*$", lambda m, v=v: m[1] + str(v), s
        )
        assert n == (2 if k == "power_max_limit" else 1), k
    return s


def device(out):
    # The 206 RAP_MO device renders a single 600 x 720 atlas.
    tiles = [
        (0.280, 0.1499, 0.314, 0.3445, 4, 3, 121, 715),
        (0.330, 0.170, 0.416, 0.256, 133, 4, 460, 460),
        (0.329, 0.079, 0.475, 0.156, 133, 473, 460, 242),
    ]
    verts = []
    idx = []

    def rect(x, y, X, Y, m, d):
        return [
            (x - m, y - m, d),
            (X + m, y - m, d),
            (X + m, Y + m, d),
            (x - m, Y + m, d),
        ]

    def quad(points, n, uv=(0, 0, 1, 1)):
        start = len(verts)
        a, b, c = n
        mag = sqrt(a * a + b * b + c * c)
        l, bottom, r, top = uv
        for (x, y, d), (u, v) in zip(
            points, [(l, bottom), (r, bottom), (r, top), (l, top)]
        ):
            z = 0.3618 + d
            verts.append(
                f"VT {x:.6f} {y:.6f} {z:.6f} {a / mag:.5f} {b / mag:.5f} {c / mag:.5f} {u:.7f} {v:.7f}"
            )
        idx.extend(start + i for i in [0, 3, 2, 0, 2, 1])

    for x, y, X, Y, l, t, w, h in tiles:
        quad(
            rect(x, y, X, Y, 0.0, 0.012 if l == 4 else 0.001),
            (0, 0, 1),
            (l / 600, 1 - (t + h) / 720, (l + w) / 600, 1 - t / 720),
        )
    # The first quad is touch-only. Each white annunciator samples a dedicated patch.
    for k in range(22):
        if k in (6, 8, 12, 14, 17, 19):
            continue
        x = 0.3044 if k % 2 else 0.2893
        y = 0.338 - 0.01304 * (k // 2)
        u, v = (34 + 55 * (k % 2)) / 600, 1 - (27 + 50 * (k // 2)) / 720
        i = len(verts)
        for a, b in [
            (x, y - 0.00085),
            (x - 0.00155, y + 0.00085),
            (x + 0.00155, y + 0.00085),
        ]:
            z = 0.3653
            verts.append(f"VT {a:.6f} {b:.6f} {z:.6f} 0 0 1 {u:.7f} {v:.7f}")
        idx.extend([i, i + 1, i + 2])
    end = len(idx)
    for x, y, X, Y, *rest in tiles[1:]:
        layers = [
            (0, 0.001),
            (0.0009, 0.0018),
            (0.0018, 0.0018),
            (0.0027, 0),
            (0.0027, -0.012),
        ]
        for (m, d), (mm, dd) in itertools.pairwise(layers):
            r, t = rect(x, y, X, Y, m, d), rect(x, y, X, Y, mm, dd)
            for i, (a, b) in enumerate([(0, -1), (1, 0), (0, 1), (-1, 0)]):
                j = (i + 1) % 4
                quad([t[i], t[j], r[j], r[i]], (a * (d - dd), b * (d - dd), mm - m))
    lines = [
        "I",
        "800",
        "OBJ",
        "TEXTURE RAPObserver.png",
        "GLOBAL_cockpit_lit",
        f"POINT_COUNTS {len(verts)} 0 0 {len(idx)}",
        *verts,
        *[f"IDX {i}" for i in idx],
        "ATTR_cockpit_device RAP_MO 1 0 1",
        "ATTR_manip_none",
        f"TRIS 6 {end - 6}",
        "ATTR_no_cockpit",
        f"TRIS {end} {len(idx) - end}",
    ]
    (out / "objects/RAPObserver.obj").write_text("\n".join(lines) + "\n")
    p = out / base.COCKPIT
    data = p.read_text().splitlines()
    n = next(i for i, l in enumerate(data) if l.startswith("POINT_COUNTS "))
    _, v, _, _, k = data[n].split()
    data[n] = f"POINT_COUNTS {int(v) + 12} 0 0 {int(k) + 18}"
    i = next(i for i, l in enumerate(data) if l.startswith("IDX"))
    data[i:i] = verts[:12]
    i = max(i for i, l in enumerate(data) if l.startswith("IDX")) + 1
    data[i:i] = [f"IDX {int(v) + j + a}" for j in [0, 4, 8] for a in [0, 3, 2, 0, 2, 1]]
    data += [
        "ATTR_draw_disable",
        "ATTR_no_shadow",
        "ATTR_cockpit_device RAP_MO 1 0 1",
        "ATTR_manip_device hand RAP_MO Mission observer",
        f"TRIS {k} 18",
        "ATTR_manip_none",
        "ATTR_no_cockpit",
        "ATTR_draw_enable",
    ]
    p.write_text("\n".join(data) + "\n")


def fit(out, kit, turbo):
    for name, folder in [("RAPObserver", "Observer"), ("RAPMission", "CAP-VSAR")]:
        f = Path("lin_x64") / (name + ".xpl")
        dst = out / "plugins" / name / f
        dst.parent.mkdir(parents=True)
        shutil.copy2(kit / folder / f, dst)
    obj = out / "objects"
    shutil.copy2(kit / "Observer/RAPObserver.png", obj)
    p = obj / "instruments/garmin1000/G1000.obj"
    cmd = "TRIS 0 24204"
    p.write_text(
        base.replace_once(
            p.read_text(),
            cmd,
            cmd
            + "\nANIM_begin\nANIM_trans .3608 0 0 .3608 0 0 0 0 none\nTRIS 7542 6312\nANIM_end",
        )
    )
    p = obj / "instruments/hobbs_meter/hobbs_meter.obj"
    p.write_text(
        base.replace_once(
            p.read_text(),
            "ATTR_light_level",
            "ANIM_begin\nANIM_trans -.068 .046 .001 -.068 .046 .001 0 0 none\nATTR_light_level",
        )
        + "\nANIM_end\n"
    )
    p = out / base.ACF
    s = engine(p.read_text(), turbo)
    slot = (
        "".join(line for line in s.splitlines(True) if line.startswith("P _obja/0/"))
        .replace("_obja/0/", "_obja/28/")
        .replace("flags 6157", "flags 29")
        .replace("../" + base.COCKPIT, "RAPObserver.obj")
    )
    assert "RAPObserver.obj" in slot
    p.write_text(
        base.replace_once(s, "P _obja/count 28", "P _obja/count 29\n" + slot.rstrip())
    )
    device(out)
    trim(obj, turbo)
    exterior = out / base.EXT
    mesh = exterior.read_text()
    for name, start in [
        ("WheelFairing.L", 68076),
        ("WheelFairing.R", 69294),
        ("WheelFairingNose", 70512),
    ]:
        mesh = base.replace_once(
            mesh, f"# {name}\nTRIS {start} 1218", f"# CAP omits {name}"
        )
    exterior.write_text(mesh)


def trim(obj, turbo):
    from math import cos, pi, sin

    class Mesh(base.Mesh):
        def label(self, x, y, z, w, h, s, bg="panel"):
            if turbo and "IO-540" in s:
                s = "TIO-540-AK1A    /    32 IN HG"
            super().label(x, y, z, w, h, s, bg)

    m = Mesh()
    m.cmd.append(
        "ATTR_light_level 0 1 sim/cockpit2/electrical/instrument_brightness_ratio[0]"
    )
    base.make_controls(m)
    base.pedestal(m)
    # Recessed avionics mounting plate and rolled trim
    m.box(402, 163, 361.55, 161, 185, 6, "edge")
    for x in [324, 480]:
        m.box(x, 162, 362, 1.2, 180, 1, "darkmetal")
        for y in [74, 251]:
            base.screw(m, x, y, 362)
    for y in [160, 72]:
        m.box(402, y, 362, 151, 1, 2, "darkmetal")
    m.label(448, 237, 361.9, 44, 5, "CAP  /  DF", "edge")
    m.label(448, 224, 361.9, 37, 4, "AUX   MON", "edge")
    m.label(447, 190, 361.9, 43, 5, "FM   COM 3", "edge")
    m.label(447, 178, 361.9, 38, 4, "OBSERVER", "edge")
    m.box(372, 326, 362, 96, 17, 4, "black")
    m.label(
        372,
        326,
        362.2,
        83,
        6,
        "TURBO   SKYLANE" if turbo else "SKYLANE   182T",
        "black",
    )
    for x in (329, 415):
        base.screw(m, x, 326, 362)
    m.group("Station trim")
    # A stitched seam follows the measured curved glare shield lip.
    edge = [
        (0, 382.6, 487.9),
        (116, 381.9, 488),
        (212, 381.3, 488),
        (267, 378.4, 487.9),
        (298, 376.6, 487.8),
        (322, 374.9, 487.7),
        (341, 373, 487.6),
        (356, 371.7, 487.4),
        (370, 370.2, 487.2),
        (382, 368.7, 487),
    ]
    for side in [-1, 1]:
        for (x, y, z), (u, v, w) in itertools.pairwise(edge):
            count = round((u - x) / 5)
            for i in range(count):
                f = (i + 0.5) / count
                m.box(
                    side * (x + f * (u - x)),
                    y + f * (v - y),
                    z + f * (w - z) + 0.45,
                    3.3,
                    0.68,
                    1.1,
                    "alloy",
                )
        # Fixed forward cabin trim posts run down both sides of the panel.
        x = side * 513
        m.box(x, 42, 372, 12, 292, 16, "rubber")
        m.box(x, 42, 372.4, 2, 288, 1, "darkmetal")
        for y in (-93, 32, 178):
            base.screw(m, x, y, 372.5)
    m.group("Cabin trim and glare shield stitching")
    # Re-use the actual donor wheel axes and travel, including the hide switch.
    src = (obj / "cockpit_2.obj").read_text().splitlines()
    for x, key in [(-249.88, 24696), (241.62, 34683)]:
        n = next(i for i, l in enumerate(src) if l.startswith(f"TRIS {key} "))
        anim = "\n".join(
            l for l in src[n - 8 : n] if l.startswith("ANIM_") and l != "ANIM_begin"
        )
        assert "total_roll_ratio" in anim and "hide_yoke" in anim
        for a, b, color in [
            ((498, 32, 21), (514, 32, 21), "rubber"),
            ((514, 32, 21), (516, 30, 19), "chrome"),
            ((516, 30, 19), (516.5, 28, 17), "darkmetal"),
            ((516.5, 28, 17), (516.6, 0, 0), "black"),
        ]:

            def pt(r, i, x=x):
                z, w, h = r
                return x + w * cos(i * pi / 24), 76 + h * sin(i * pi / 24), z

            for j in range(48):
                m.quad(
                    [pt(a, j), pt(a, j + 1), pt(b, j + 1), pt(b, j)], (0, 0, 1), color
                )
        m.label(x, 76, 516.8, 46, 7, "SKYLANE", "black")
        m.group("Wheel medallion", anim)
    import c182t_rap_finish

    c182t_rap_finish.covers(m)
    beta.cabin(m, turbo)
    m.finish(obj)


DONOR_HASHES = {
    "cockpit_2.obj": "59cca33255c3d56f36769e8149f557459dc9f91e94852c5b9065d0a2724fcc4b",
    "instruments/garmin1000/G1000.obj": "a0e216f219282ff1f80a0d13cfa768b7c701f1d16c5387291af160a45c44659e",
    "instruments/hobbs_meter/hobbs_meter.obj": "4c10273ea88d2af753fb8412416bbb7d32b42756f5032909e62c8c8bc94b0007",
}


def build(src, dst, kit, turbo, foil, sdk):
    if dst.exists() or src.resolve() in dst.resolve().parents:
        raise ValueError("Choose an unused destination outside the original")
    kit_hashes = {
        "Observer/lin_x64/RAPObserver.xpl": "eacec5736dd0c0582bb5d3d73c5ed5b55b20705477f3c6454740c45811a1a56b",
        "Observer/RAPObserver.png": "06375d88ab35e5029e02c436bb3a56fc0aaee7b77f554daf3d4c16afcb344846",
        "CAP-VSAR/lin_x64/RAPMission.xpl": "9e86dc6f413777cfd04999a408511995f679b81cec0839ae9fd50f8d64454db8",
    }
    for name, digest in kit_hashes.items():
        if sha256((kit / name).read_bytes()).hexdigest() != digest:
            raise ValueError("Unexpected mission kit revision " + name)
    if not (sdk / "CHeaders/XPLM/XPLMSound.h").is_file():
        raise ValueError(
            "Use the extracted X-Plane SDK directory containing CHeaders/XPLM"
        )
    for name, digest in DONOR_HASHES.items():
        if sha256((src / "objects" / name).read_bytes()).hexdigest() != digest:
            raise ValueError("Unsupported cockpit geometry " + name)
    with tempfile.TemporaryDirectory(dir=dst.parent) as d:
        out = Path(d) / "plane"
        base.build(src, out)
        fit(out, kit, turbo)
        if turbo:
            import c182t_rap_turbo

            c182t_rap_turbo.apply(out)
        import c182t_rap_finish

        c182t_rap_finish.apply(out, turbo)
        beta.apply(out, turbo, foil, sdk)
        out.rename(dst)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    for field in ["source", "destination", "kit"]:
        parser.add_argument(field, type=Path)
    parser.add_argument("--turbo", action="store_true")
    parser.add_argument("--sdk", type=Path, required=True)
    parser.add_argument(
        "--foil",
        type=Path,
        default=Path.home() / "X-Plane 12/Airfoils/NACA 2412 (popular).afl",
    )
    args = parser.parse_args()
    build(args.source, args.destination, args.kit, args.turbo, args.foil, args.sdk)
