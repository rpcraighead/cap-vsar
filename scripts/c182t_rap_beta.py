"""Build Beta 1 extensions using only locally installed donor assets."""

from pathlib import Path


def shape(src, out):
    # Smoothly raise high-alpha lift and soften post-peak rolloff.
    def ease(x):
        u = min(1, max(0, x))
        return u * u * (3 - 2 * u)

    for kind, extra in [("root", 0.068), ("tip", 0.092)]:
        lines = src.read_text().splitlines()
        for i, line in enumerate(lines):
            if i < 20 or len(line.split()) != 4 or line.startswith("alpha"):
                continue
            a, l, d, m = map(float, line.split())
            if not 5 < a < 28:
                continue
            gain = extra * ease((a - 5) / 8) * (1 - ease((a - 16) / 9))
            if a == 15:
                peak = l
            shelf = 0
            if 15 < a < 26:
                blend = 0.21 if kind == "root" else 0.66
                shelf = blend * max(0, peak - l) * (1 - ease((a - 15) / 11))
            lines[i] = f"{a:6.1f} {l + gain + shelf:8.5f} {d:8.5f} {m:8.5f}"
        out.mkdir(exist_ok=True)
        (out / f"RAP182_{kind}.afl").write_text("\n".join(lines) + "\n")


def wings(s):
    for index in range(4):
        for slot in range(1, 4):
            prefix = f"P _wing/{index}/_afl_file_{slot} "
            old = prefix + "NACA 2412 (popular).afl"
            if s.count(old) != 1:
                raise ValueError(old)
            kind = "root" if index < 2 else "tip"
            s = s.replace(old, prefix + f"RAP182_{kind}.afl")
    return (
        s.replace("_flap1_cl 1.62", "_flap1_cl 1.81")
        .replace("_stall_warn_aoa 12.000000000", "_stall_warn_aoa 12.500000000")
        .replace("_stall_warn_is_variable 1", "_stall_warn_is_variable 0")
    )


def door_motion(out):
    from build_c182t_rap_cockpit import replace_once
    from c182t_rap_finish import translate

    # Use the cabin's opening schedule, with a pivot on the wider exterior.
    for file, groups in [
        (
            "flightgear_c182t.obj",
            [("Door", 41247, 438, 41685, 438), ("DoorHandle", 42123, 186, 42309, 102)],
        ),
        ("flightgear_c182t_glass.obj", [("Window", 36, 60, 96, 60)]),
    ]:
        p = out / "objects" / file
        s = p.read_text()
        for label, left, nl, right, nr in groups:
            for i, key, start, count, sign in [
                (0, "L", left, nl, -1),
                (1, "R", right, nr, 1),
            ]:
                batch = f"# {label}.{key}\nTRIS {start} {count}"
                cmds = [
                    "ANIM_begin",
                    translate(sign * 0.618, -0.29, 0.67),
                    f"ANIM_rotate_begin {sign * 0.034} .987 .156 sim/flightmodel2/misc/door_open_ratio[{i}]",
                    "ANIM_rotate_key 0 0",
                    "ANIM_rotate_key .5 0",
                    f"ANIM_rotate_key 1 {sign * 35}",
                    "ANIM_rotate_end",
                    translate(-sign * 0.618, 0.29, -0.67),
                    batch,
                    "ANIM_end",
                ]
                s = replace_once(s, batch, "\n".join(cmds))
        p.write_text(s)


def cabin(m, turbo):
    # Recessed identification strip in the right-side map pocket panel.
    import build_c182t_rap_cockpit as base

    m.box(399, -63, 359, 142, 43, 7, "darkmetal")
    m.box(399, -63, 360, 139, 40, 2, "edge")
    m.label(
        399, -56, 360.3, 105, 8, "TURBO SKYLANE" if turbo else "SKYLANE 182T", "edge"
    )
    m.box(399, -64, 360.3, 108, 0.85, 0.4, "alloy")
    m.label(399, -73, 360.3, 91, 5, "CAP 487    /    NAV III", "edge")
    for x in [336, 462]:
        base.screw(m, x, -63, 360)
    m.group("Skylane identity strip")


def apply(out, turbo, foil, sdk):
    import shutil
    import subprocess
    from hashlib import sha256

    import build_c182t_rap_cockpit as base

    code = Path(__file__).parent / "rap182"
    if (
        sha256(foil.read_bytes()).hexdigest()
        != "8641ff5427da30b64aa7f3e850df142e4ca3b604165aa866755ab44d4da38dc1"
    ):
        raise ValueError("Unsupported X-Plane NACA 2412 revision")
    shape(foil, out / "airfoils")
    p = out / base.ACF
    s = wings(p.read_text())
    name = (
        "RAP T182T Turbo Skylane NAV III - CAP" if turbo else "RAP 182T NAV III - CAP"
    )
    p.write_text(
        base.replace_once(
            s, "P acf/_name " + name + "\n", "P acf/_name " + name + " Beta 1\n"
        )
    )
    door_motion(out)
    if turbo:
        folder = out / "plugins/xlua/scripts/rap_turbo"
        folder.mkdir()
        shutil.copy2(code / "turbo.lua", folder / "rap_turbo.lua")
    # No 172-specific .snd matches this aircraft. Keep the simulator's native
    # sounds and add the synthesized engine layer on the interior audio bus.
    shutil.rmtree(out / "fmod", ignore_errors=False)
    dst = out / "plugins/RAPCabin/lin_x64"
    dst.mkdir(parents=True)
    subprocess.run(
        [
            "g++",
            "-std=c++17",
            "-DLIN=1",
            *[f"-DXPLM{v}=1" for v in (200, 210, 300, 301, 303, 400)],
            "-I",
            sdk / "CHeaders/XPLM",
            "-O2",
            "-fPIC",
            "-shared",
            code / "Cabin.cpp",
            "-o",
            dst / "RAPCabin.xpl",
        ],
        check=True,
    )
