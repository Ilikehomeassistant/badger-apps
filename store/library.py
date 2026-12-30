# The apps installed in the badge's own storage. Apps can't write to the USB
# disk, so these live in /apps instead of /system/apps.

import json
import os

ROOT = "/apps"
SPARE = 32 * 1024  # always leave this much room for settings
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_"


def valid_id(name):
    return 0 < len(name) <= 32 and all(c in LETTERS for c in name)


def valid_file(name):
    # Plain relative paths only, so nothing can be written outside the app
    parts = name.split("/")
    return all(p and p[0] != "." and "\\" not in p for p in parts) and len(parts) <= 4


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


def installed():
    # {id: {"name", "version"}}
    apps = {}
    for app in _listdir(ROOT):
        if app[0] == "." or not file_exists("{}/{}/__init__.py".format(ROOT, app)):
            continue
        info = {"name": app, "version": ""}
        try:
            with open("{}/{}/app.json".format(ROOT, app)) as f:
                info.update(json.loads(f.read()))
        except (OSError, ValueError):
            pass
        apps[app] = info
    return apps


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
