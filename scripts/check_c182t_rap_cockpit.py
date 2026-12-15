"""Read-only acceptance checks for an installed RAP cockpit preview."""

import sys
from pathlib import Path


def verify(folder):
    def lines(name):
        return (folder / name).read_text().splitlines()

    def parse(name):
        vertices = []
        indices = []
        batches = {}
        title = ""
        for line in lines(name):
            if line.startswith("POINT_COUNTS "):
                nv, _, _, ni = map(int, line.split()[1:])
            elif line.startswith("VT "):
                vertices.append(tuple(map(float, line.split()[1:4])))
            elif line.startswith("IDX"):
                indices.extend(map(int, line.split()[1:]))
            elif line.startswith("# "):
                title = line[2:]
            elif line.startswith("TRIS "):
                start, count = map(int, line.split()[1:])
                assert 0 <= start and start + count <= ni and count % 3 == 0
                batches[title] = [vertices[j] for j in indices[start : start + count]]
        assert (
            len(vertices) == nv
            and len(indices) == ni
            and min(indices) >= 0
            and max(indices) < nv
        )
        return batches

    parts = parse("objects/prop_lever.obj")
    for filename in (
        "Cessna_182T_G1000_cockpit.obj",
        "objects/flightgear_c182t.obj",
        "objects/cockpit_panel_G1000.obj",
    ):
        parse(filename)

    def limits(name):
        xx = [x * 1000 for x, y, z in parts[name]]
        return min(xx), max(xx)

    for left, right in [("Throttle", "Propeller RPM"), ("Propeller RPM", "Mixture")]:
        # All three displace only along Z. Disjoint X intervals prove separation
        # over their continuous travel, even for independently commanded settings.
        gap = limits(right)[0] - limits(left)[1]
        print(f"{left} to {right} minimum lateral clearance {gap:.2f} mm")
        assert gap >= 15
    controls = lines("Cessna_182T_G1000_cockpit.obj")
    geom = lines("objects/prop_lever.obj")
    for axis in (
        "throttle_ratio[0]",
        "prop_rotation_speed_rad_sec[0]",
        "mixture_ratio[0]",
        "cowl_flap_ratio[0]",
        "controls/rudder_trim",
    ):
        anim = [l for l in geom if l.startswith("ANIM_trans ") and l.endswith(axis)]
        assert len(anim) == 1 and (
            axis == "controls/rudder_trim" or anim[0] in controls
        )
        assert (
            len(
                [
                    l
                    for l in controls
                    if l.startswith("ATTR_manip_drag_axis") and axis in l
                ]
            )
            == 1
        )
        if axis in (
            "throttle_ratio[0]",
            "prop_rotation_speed_rad_sec[0]",
            "mixture_ratio[0]",
        ):
            assert list(map(float, anim[0].split()[1:6])) == [0] * 5
    ext = lines("objects/flightgear_c182t.obj")
    assert (
        len(
            [
                l
                for l in ext
                if l.startswith("ANIM_rotate") and l.endswith("cowl_flap_ratio[0]")
            ]
        )
        == 2
    )
    for i, line in enumerate(ext):
        if not (line.startswith("ANIM_rotate") and line.endswith("cowl_flap_ratio[0]")):
            continue
        # Both translations must precede the draw call so the pivot stays fixed.
        before, after = ext[i - 1].split(), ext[i + 1].split()
        assert before[0] == after[0] == "ANIM_trans" and ext[i + 2].startswith(
            "# CowlFlap."
        )
        assert all(float(x) == -float(y) for x, y in zip(before[1:7], after[1:7]))
    print("Geometry, draw ranges, control bindings and cowl hinge checks passed.")


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
