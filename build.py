"""Rebuild index.json (what the Store app reads) and the zip downloads.

Every folder with an app.json is an app. Run this after changing one, and bump
its version so badges offer the update:

    python build.py
"""
import hashlib
import json
import pathlib
import re
import zipfile

ROOT = pathlib.Path(__file__).parent
SKIP = {"__pycache__"}



def make_zip(name, files):
    # Fixed dates, so a zip only changes when what's in it does
    with zipfile.ZipFile(ROOT / "downloads" / f"{name}.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            entry = zipfile.ZipInfo(f.relative_to(ROOT).as_posix().replace("menu_original/", "menu/"), (2026, 1, 1, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(entry, f.read_bytes())


def files_in(folder):
    return [f for f in sorted((ROOT / folder).rglob("*")) if f.is_file() and not SKIP & set(f.parts)]


apps = []
(ROOT / "downloads").mkdir(exist_ok=True)
for old in (ROOT / "downloads").glob("*.zip"):
    old.unlink()

for info_file in sorted(ROOT.glob("*/app.json")):
    folder = info_file.parent
    info = json.loads(info_file.read_text("utf-8"))
    if not re.fullmatch(r"[A-Za-z0-9_]{1,32}", folder.name):
        raise SystemExit(f"{folder.name}: use only letters, numbers and _ in folder names")
    files = files_in(folder.name)
    for f in files:
        if f.name.lower().startswith("secrets"):
            raise SystemExit(f"{f}: never publish secrets, it has your WiFi password in it")
        if f.name.startswith("."):
            raise SystemExit(f"{f}: files starting with a dot can't be installed")
    if not (folder / "__init__.py").exists() or not (folder / "icon.png").exists():
        raise SystemExit(f"{folder.name}: needs __init__.py and icon.png")

    make_zip(folder.name, files)

    apps.append({
        "id": folder.name,
        **{k: info[k] for k in ("name", "version", "description")},
        "usb_only": info.get("usb_only", False),
        "files": [{"path": f.relative_to(folder).as_posix(), "size": f.stat().st_size,
                   "sha256": hashlib.sha256(f.read_bytes()).hexdigest()} for f in files],
    })
    print(f"{info['name']} {info['version']}: {len(files)} files, {sum(f.stat().st_size for f in files)} bytes")

# What a new badge needs: Store, and the menu that shows the apps it installs
make_zip("starter", files_in("store") + files_in("menu"))
make_zip("menu_original", files_in("menu_original"))  # unzips as "menu", ready to copy back

(ROOT / "index.json").write_text(json.dumps({"apps": apps}, separators=(",", ":")), "utf-8", newline="\n")
