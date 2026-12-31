"""Rebuild the app lists and the zip downloads.

Every folder with an app.json is an app. Run this after changing one, and bump
its version so badges offer the update:

    pip install cryptography
    python build.py

apps.signed is the list Store reads. It's signed with a private key, which is
kept outside this folder and must never be published. index.json is for the
website, and for Store 2.1 and older.
"""
import getpass
import hashlib
import json
import os
import pathlib
import re
import sys
import zipfile

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding

ROOT = pathlib.Path(__file__).parent
SKIP = {"__pycache__"}
KEY = pathlib.Path(os.environ.get("BADGER_STORE_KEY") or pathlib.Path.home() / ".badger-store" / "signing-key.pem")

sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "store"))
sys.path.append(str(ROOT / "settings"))
import appsettings  # noqa: E402  the same checks the badge does
import signed  # noqa: E402


def load_key():
    if not KEY.exists():
        raise SystemExit(f"No signing key at {KEY}. Restore it from your backup, or set BADGER_STORE_KEY to where it is.")
    pem = KEY.read_bytes()
    try:
        key = serialization.load_pem_private_key(pem, None)
    except TypeError:
        key = serialization.load_pem_private_key(pem, getpass.getpass("Signing key password: ").encode())
    if key.public_key().public_numbers().n != signed.N:
        raise SystemExit(f"{KEY} doesn't match the public key in store/signed.py, so badges would refuse the list.")
    return key


def sign_list(key, apps):
    # Badges refuse a list with a lower serial than one they've already seen, so
    # it goes up whenever the apps change. Never put an old apps.signed back.
    out = ROOT / "apps.signed"
    serial = signed.OLDEST
    if out.exists():
        line, _, body = out.read_bytes().partition(b"\n")
        if not signed.verify(body, bytes.fromhex(line.decode())):
            raise SystemExit("apps.signed is damaged. Restore it from git, so its serial isn't lost.")
        old = json.loads(body)
        serial = old["serial"] + (old["apps"] != apps)
    body = json.dumps({"store": "badger-apps", "serial": serial, "apps": apps}, separators=(",", ":")).encode()
    signature = key.sign(body, padding.PKCS1v15(), hashes.SHA256())
    if not signed.verify(body, signature):
        raise SystemExit("The new signature didn't check out, so apps.signed hasn't been changed.")
    out.write_bytes(signature.hex().encode() + b"\n" + body)
    print(f"Signed list, serial {serial}")


def make_zip(name, files):
    # Fixed dates, so a zip only changes when what's in it does
    with zipfile.ZipFile(ROOT / "downloads" / f"{name}.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            entry = zipfile.ZipInfo(f.relative_to(ROOT).as_posix().replace("menu_original/", "menu/"), (2026, 1, 1, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(entry, f.read_bytes())


def files_in(folder):
    return [f for f in sorted((ROOT / folder).rglob("*")) if f.is_file() and not SKIP & set(f.parts)]


key = load_key()  # first, so nothing is changed if it's missing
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
        if b"PRIVATE KEY" in f.read_bytes():
            raise SystemExit(f"{f}: never publish a private key")
        if f.name.startswith("."):
            raise SystemExit(f"{f}: files starting with a dot can't be installed")
    if not (folder / "__init__.py").exists() or not (folder / "icon.png").exists():
        raise SystemExit(f"{folder.name}: needs __init__.py and icon.png")
    if not (folder / "LICENSE.txt").exists():
        raise SystemExit(f"{folder.name}: needs a LICENSE.txt, which is installed with the app")
    if (folder / appsettings.FILE).exists():
        try:
            appsettings.parse((folder / appsettings.FILE).read_bytes())
        except appsettings.Bad as e:
            raise SystemExit(f"{folder.name}/{appsettings.FILE}: {e}")

    author = info.get("author")  # optional
    if author is not None and (not isinstance(author, str) or not 0 < len(author.strip()) <= 40):
        raise SystemExit(f"{folder.name}: author should be 1 to 40 characters, or left out")

    make_zip(folder.name, files)

    apps.append({
        "id": folder.name,
        **{k: info[k] for k in ("name", "version", "description")},
        **({"author": author.strip()} if author else {}),
        "usb_only": info.get("usb_only", False),
        "files": [{"path": f.relative_to(folder).as_posix(), "size": f.stat().st_size,
                   "sha256": hashlib.sha256(f.read_bytes()).hexdigest()} for f in files],
    })
    print(f"{info['name']} {info['version']}: {len(files)} files, {sum(f.stat().st_size for f in files)} bytes")

# What a new badge needs: Store, and the menu that shows the apps it installs
make_zip("starter", files_in("store") + files_in("menu"))
make_zip("menu_original", files_in("menu_original"))  # unzips as "menu", ready to copy back

(ROOT / "index.json").write_text(json.dumps({"apps": apps}, separators=(",", ":")), "utf-8", newline="\n")
sign_list(key, apps)
