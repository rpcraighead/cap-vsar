from pathlib import Path
import hashlib

src = Path(__file__).resolve().parents[2] / "scripts"
dst = Path("pkg")
for f in [
    *src.glob("*c182t_rap*.py"),
    *[
        src / n
        for n in (
            "c182t_corrections.json",
            "c182t_corrections.py",
            "convert_flightgear_c182.py",
            "fetch_flightgear_c182.py",
            "build_c182t_package.py",
        )
    ],
]:
    s = f.read_text()
    if f.name == "build_c182t_rap_mission.py":
        s = s.replace("lin_x64", "win_x64")
        a = s.index("    if not (sdk /")
        b = s.index("    for name, digest in DONOR", a)
        s = s[:a] + s[b:]
        for rel in (
            "Observer/win_x64/RAPObserver.xpl",
            "CAP-VSAR/win_x64/RAPMission.xpl",
        ):
            i = s.index('"' + rel + '": "') + len(rel) + 5
            s = (
                s[:i]
                + hashlib.sha256((dst / "kit" / rel).read_bytes()).hexdigest()
                + s[i + 64 :]
            )
    if f.name == "c182t_rap_beta.py":
        s = (
            s[: s.index("    subprocess.run(")]
            .replace("lin_x64", "win_x64")
            .replace("    import subprocess", "")
            + '    shutil.copy2(sdk / "RAPCabin.xpl", dst)\n'
        )
    if f.name == "check_c182t_rap_mission.py":
        s = s.replace("lin_x64", "win_x64").replace(
            ':4\n        ] == b"\\x7fELF"', ':2\n        ] == b"MZ"'
        )
    if f.name == "build_c182t_rap_cockpit.py":
        s = s.replace(
            "(src / f).read_bytes()", r'(src / f).read_bytes().replace(b"\r\n", b"\n")'
        )
    (dst / f.name).write_text(s)
