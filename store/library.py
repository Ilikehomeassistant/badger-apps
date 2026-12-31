# The apps installed in the badge's own storage. Apps can't write to the USB
# disk, so these live in /apps instead of /system/apps.

import json
import os

ROOT = "/apps"
USB = "/system/apps"
ICONS = ROOT + "/.icons"  # icons for apps that aren't installed yet
SPARE = 32 * 1024  # always leave this much room for settings
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_"


def valid_id(name):
    return 0 < len(name) <= 32 and all(c in LETTERS for c in name)


def valid_file(name):
    # Plain relative paths only, so nothing can be written outside the app
    parts = name.split("/")
    return all(p and p[0] != "." and "\\" not in p for p in parts) and len(parts) <= 4


def valid_entry(entry):
    # Does this app from the list have everything Store needs, in the right form?
    try:
        files = entry["files"]
        return (valid_id(entry["id"])
                and all(isinstance(entry[k], str) for k in ("name", "version", "description"))
                and isinstance(files, list) and 0 < len(files) <= 100
                and all(valid_file(f["path"]) and type(f["size"]) is int and f["size"] >= 0
                        and len(f["sha256"]) == 64 and all(c in "0123456789abcdef" for c in f["sha256"])
                        for f in files))
    except (KeyError, TypeError, AttributeError):
        return False


def author(entry):
    # Who published an app, or "". Only the signed list says, never the app itself.
    name = entry.get("author") if entry else None
    return name.strip()[:40] if isinstance(name, str) else ""


def _listdir(path):
    try:
        return os.listdir(path)
    except OSError:
        return []


def _delete(path):
    if is_dir(path):
        for name in _listdir(path):
            _delete(path + "/" + name)
        os.rmdir(path)
    elif file_exists(path):
        os.remove(path)


def _make_dirs(path):
    so_far = ""
    for part in path.strip("/").split("/"):
        so_far += "/" + part
        if not is_dir(so_far):
            os.mkdir(so_far)


def tidy():
    # Put things right if the badge was reset part way through an install
    for name in _listdir(ROOT):
        if name.startswith(".old-"):
            app = name[5:]
            if is_dir(ROOT + "/" + app):
                _delete(ROOT + "/" + name)
            else:
                os.rename(ROOT + "/" + name, ROOT + "/" + app)
        elif name.startswith(".new-"):
            _delete(ROOT + "/" + name)


def _info(folder, name):
    info = {"name": name, "version": "", "description": ""}
    try:
        with open(folder + "/app.json") as f:
            found = json.loads(f.read())
        for k in info:
            if isinstance(found.get(k), str):
                info[k] = found[k]
    except (OSError, ValueError, AttributeError):
        pass
    return info


def installed():
    # {id: {"name", "version", "description"}}
    return {app: _info(ROOT + "/" + app, app) for app in _listdir(ROOT)
            if app[0] != "." and file_exists("{}/{}/__init__.py".format(ROOT, app))}


def on_usb(app):
    # The same details for an app on the USB disk, or None
    folder = USB + "/" + app
    return _info(folder, app) if file_exists(folder + "/__init__.py") else None


def icon_path(app, entry):
    # Where to find an app's icon on the badge, or None
    paths = ["{}/{}/icon.png".format(ROOT, app), "{}/{}/icon.png".format(USB, app)]
    if entry:
        paths.append(cached_icon(entry))
    for path in paths:
        if path and file_exists(path):
            return path
    return None


def icon_file(entry):
    for f in entry["files"]:
        if f["path"] == "icon.png" and f["size"] <= 8192:
            return f
    return None


def cached_icon(entry):
    f = icon_file(entry)
    return "{}/{}.png".format(ICONS, f["sha256"][:16]) if f else None


def save_icons(entries, download):
    # Fetch icons for apps that aren't on the badge, and drop ones not needed now
    _make_dirs(ICONS)
    wanted = [cached_icon(e) for e in entries]
    for name in _listdir(ICONS):
        if ICONS + "/" + name not in wanted:
            _delete(ICONS + "/" + name)
    for entry in entries:
        if icon_path(entry["id"], entry) is None and icon_file(entry):
            f = icon_file(entry)
            part = ICONS + "/part"
            download(entry["id"] + "/icon.png", f["size"], f["sha256"], part)
            os.rename(part, cached_icon(entry))


def free():
    stat = os.statvfs("/")
    return stat[0] * stat[3]


def room_for(app):
    # Files take up whole 4K blocks. The old version stays until the new one is in.
    need = sum((f["size"] + 4095) // 4096 * 4096 + 4096 for f in app["files"])
    return need + SPARE <= free()


def install(app, download, progress):
    # Fetch everything to one side first, so a failure leaves the old version alone
    name = app["id"]
    files = app["files"]
    if not valid_id(name) or not files or not all(valid_file(f["path"]) for f in files):
        raise ValueError("Unsafe app: {}".format(name))
    new = "{}/.new-{}".format(ROOT, name)
    old = "{}/.old-{}".format(ROOT, name)
    home = "{}/{}".format(ROOT, name)
    _delete(new)
    _make_dirs(new)
    try:
        for i, f in enumerate(files):
            progress(i, len(files))
            target = new + "/" + f["path"]
            _make_dirs(target.rsplit("/", 1)[0])
            download(name + "/" + f["path"], f["size"], f["sha256"], target)
    except Exception:
        _delete(new)
        raise
    if is_dir(home):
        os.rename(home, old)
    os.rename(new, home)
    _delete(old)


def remove(name):
    _delete(ROOT + "/" + name)
