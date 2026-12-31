"""Build or check the selected sets one at a time in Blender, with no overwrite."""
from argparse import ArgumentParser
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SCENES = ("00_Atlas", "01_Shiganshina", "02_Trost", "03_Stohess", "04_Mitras")
FIELDS = ("district", "scale", "width", "height", "frame_end", "objects", "cameras",
          "meshes", "materials", "unique", "including_instances", "lights", "gates",
          "packed", "motion", "drivers", "atlas_facts")


def default_blender():
    paths = [os.getenv("BLENDER"), shutil.which("blender")]
    if sys.platform == "darwin":
        paths.append("/Applications/Blender.app/Contents/MacOS/Blender")
    elif sys.platform.startswith("win"):
        paths.append(r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe")
    return next((p for p in paths if p and Path(p).is_file()), "blender")


def call(blender, script, args, scene=None):
    command = [blender, "--background", "--factory-startup", "--disable-autoexec"]
    if scene is not None:
        command.append(str(scene))
    command.extend(["--python-exit-code", "1", "--python", str(ROOT / "work" / script), "--", *args])
    subprocess.run(command, cwd=ROOT, check=True)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("sets", nargs="*", help="Atlas, Shiganshina, Trost, Stohess, Mitras or all.")
    parser.add_argument("--blender", default=default_blender(), help="Blender 5.3.1 executable.")
    parser.add_argument("--folder", type=Path, default=ROOT / "outputs", help="Build or inspect files here.")
    parser.add_argument("--check-only", action="store_true", help="Read existing scenes without rebuilding.")
    parser.add_argument("--compare", action="store_true", help="Require object, camera and geometry counts to match.")
    args = parser.parse_args()
    wanted = {name.lower() for name in args.sets or ["Shiganshina"]}
    names = {s[3:].lower() for s in SCENES}
    unknown = wanted.difference(names | {"all"})
    if unknown:
        parser.error("Unknown set: " + ", ".join(sorted(unknown)))
    selected = [s for s in SCENES if "all" in wanted or s[3:].lower() in wanted]
    folder = args.folder.expanduser().resolve()
    if not args.check_only:
        if not (ROOT / "work/tex").is_dir():
            parser.error("Place the Textures.zip contents under work/tex first. See docs/build.md.")
        folder.mkdir(parents=True, exist_ok=True)
    for key in selected:
        file = folder / (key + ".blend")
        if args.check_only and not file.is_file():
            parser.error(f"Missing scene: {file}")
        if not args.check_only and (file.exists() or file.is_symlink()):
            parser.error(f"Keeping existing scene: {file}. Pass another --folder or use --check-only.")
    for key in selected:
        print(f"\n{key}", flush=True)
        file = folder / (key + ".blend")
        if not args.check_only:
            call(args.blender, "build.py", ["--district", key[3:], "--publish", "--pack", "--check",
                                            "--to", str(file.with_suffix(""))])
        call(args.blender, "check_release.py", ["--packed", "--dense", "--v3", "--edition"], file)
        if args.compare:
            report = json.loads((ROOT / "work/checks" / (key + ".json")).read_text(encoding="utf-8"))
            baseline = json.loads((ROOT / "work/reports" / (key + ".json")).read_text(encoding="utf-8"))
            changed = [f for f in FIELDS if report[f] != baseline[f]]
            if changed:
                raise ValueError(f"{key} differs in: {', '.join(changed)}")
        print(f"OK  {file}", flush=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
