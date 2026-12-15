"""Check the two local RAP CAP builds. No simulator required."""

import sys
from pathlib import Path

import check_c182t_rap_cockpit as cockpit


def verify(dst, turbo):
    cockpit.verify(dst)
    exterior = (dst / "objects/flightgear_c182t.obj").read_text()
    assert "# CAP omits WheelFairing.L" in exterior
    assert exterior.count("# CAP omits WheelFairing") == 3
    for k in (68076, 69294, 70512):
        assert f"TRIS {k} 1218" not in exterior
    for k in ("FrontWheel", "MainWheel.L", "MainWheel.R"):
        assert f"# {k}\nTRIS " in exterior
    text = (dst / "Cessna_182T_G1000.acf").read_text()
    props = {
        row[1]: row[2]
        for line in text.splitlines()
        if len(row := line.split(maxsplit=2)) == 3 and row[0] == "P"
    }
    for k, n in {
        "_obja/count": 31 if turbo else 29,
        "_obja/28/_obj_flags": 29,
        "acf/_idle_rat/0": 1.23 if turbo else 1.25,
        "acf/_idle_rat/1": 1.23 if turbo else 1.25,
        "acf/_ff_rat_idle_PRP": 0.095,
        "acf/_crit_alt_mtr": 20000 if turbo else 0,
        "acf/_power_max_limit": 235 if turbo else 230,
        "_engn/0/_power_max_limit": 235 if turbo else 230,
        "acf/_fadec_prevents_overboost": int(turbo),
        "acf/_stall_warn_aoa": 12.5,
        "acf/_stall_warn_is_variable": 0,
    }.items():
        assert float(props[k]) == n, k
    assert props["_obja/28/_v10_att_file_stl"] == "RAPObserver.obj"
    assert props["acf/_name"].endswith("Beta 1")
    assert not (dst / "fmod").exists()
    assert (dst / "plugins/xlua/scripts/rap_turbo/rap_turbo.lua").exists() == turbo
    if turbo:
        expected = Path(__file__).parent / "rap182/turbo.lua"
        installed = dst / "plugins/xlua/scripts/rap_turbo/rap_turbo.lua"
        assert installed.read_bytes() == expected.read_bytes()
    for side in range(2):
        ref = f"sim/flightmodel2/misc/door_open_ratio[{side}]"
        assert exterior.count(ref) == 2
        assert (dst / "objects/flightgear_c182t_glass.obj").read_text().count(ref) == 1
    for i in range(4):
        name = "RAP182_root.afl" if i < 2 else "RAP182_tip.afl"
        for j in range(1, 4):
            assert props[f"_wing/{i}/_afl_file_{j}"] == name
        assert (dst / "airfoils" / name).read_text().count("alpha cl cd cm:") == 4
    for p in ["RAPMission", "RAPObserver", "RAPCabin"]:
        assert (dst / "plugins" / p / "lin_x64" / (p + ".xpl")).read_bytes()[
            :4
        ] == b"\x7fELF"

    def inspect(file):
        vertices = []
        idx = []
        depth = 0
        for line in file.read_text().splitlines():
            if line.startswith("POINT_COUNTS "):
                nv, _, _, ni = map(int, line.split()[1:])
            if line.startswith("VT "):
                vertices.append(line)
            if line.startswith("IDX"):
                idx.extend(map(int, line.split()[1:]))
            if line.startswith("TRIS "):
                start, size = map(int, line.split()[1:])
                assert 0 <= start < start + size <= ni and size % 3 == 0
            if line == "ANIM_begin":
                depth += 1
            if line == "ANIM_end":
                depth -= 1
            assert depth >= 0
        assert (
            depth == 0
            and len(vertices) == nv
            and len(idx) == ni
            and min(idx) >= 0
            and max(idx) < nv
        )
        return vertices

    obj = dst / "objects"
    panel = dst / "Cessna_182T_G1000_cockpit.obj"
    inspect(obj / "flightgear_c182t.obj")
    for row in ["front", "rear"]:
        inspect(obj / f"cockpit_seats_{row}.obj")
    for i in range(3):
        assert exterior.count(f"tire_rotation_angle_deg[{i}]") == 1
        assert exterior.count(f"tire_vertical_deflection_mtr[{i}]") == (
            2 if i == 0 else 3
        )
    assert exterior.count("tire_steer_actual_deg[0]") == 2
    assert (obj / "prop_lever.obj").read_text().count("# Seat insert") == 4
    assert float(props["acf/_flap1_cl"]) == 1.81
    vertices = inspect(panel)
    if turbo:
        assert float(props["acf/_o2_bottle_liter"]) == 1416
        for name in ["TurboConsole.obj", "TurboFiller.obj"]:
            inspect(obj / name)
        assert "sim/oxy/crew_valve_toggle" in panel.read_text()
        vertices = vertices[:-40]
    assert vertices[-12:] == inspect(obj / "RAPObserver.obj")[:12]
    assert panel.read_text().count("ATTR_manip_device hand RAP_MO ") == 1
    for f in [
        "prop_lever.obj",
        "instruments/garmin1000/G1000.obj",
        "instruments/hobbs_meter/hobbs_meter.obj",
    ]:
        inspect(obj / f)
    assert (obj / "prop_lever.obj").read_text().count(
        "sim/cockpit2/controls/total_roll_ratio"
    ) == 2
    print("CAP device, touch registration, wheel animations and variant checks passed.")


if __name__ == "__main__":
    verify(Path(sys.argv[1]), "--turbo" in sys.argv[2:])
