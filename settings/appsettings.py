# Settings that other apps have added. An app describes its settings in a
# settings.json in its own folder, and none of its code is run here.
# SETTINGS.md in https://github.com/Ilikehomeassistant/badger-apps has the format.
#
# These files can come from anyone, so everything in them is checked first.

import json
import os

FORMAT = 1
ROOTS = ("/system/apps", "/apps")  # a copy in a later one replaces an earlier one
FILE = "settings.json"
MAX_FILE = 4096  # bytes
MAX_FIELDS = 16
MAX_OPTIONS = 32
MAX_LABEL = 40   # characters
MAX_TEXT = 200
BIG = 1000000000


class Bad(ValueError):
    pass


def _label(value, what):
    if type(value) is not str or not 0 < len(value) <= MAX_LABEL:
        raise Bad("{}: 1 to {} characters".format(what, MAX_LABEL))
    return value


def _items(value, most, what):
    if type(value) is not list or not 0 < len(value) <= most:
        raise Bad("{}: a list of 1 to {}".format(what, most))
    return value


def valid(field, value):
    # Is this a value the setting can have? Exact types, as True == 1
    kind = field["type"]
    if kind == "toggle":
        return type(value) is bool
    if kind == "choice":
        return any(type(value) is type(v) and value == v for v, _ in field["options"])
    if kind == "number":
        if type(value) is not int and not (field["decimals"] and type(value) is float):
            return False
        return field["min"] <= value <= field["max"]
    return type(value) is str and len(value) <= field["max"]


def _limit(found, name, normal, kinds, low, high):
    value = found.get(name, normal)
    if type(value) not in kinds or not low <= value <= high:
        raise Bad("{}: bad {}".format(found["key"], name))
    return value


def _field(found):
    if type(found) is not dict:
        raise Bad("A field isn't an object")
    key = _label(found.get("key"), "key")
    kind = found.get("type")
    field = {"key": key, "title": _label(found.get("title"), key + " title"), "type": kind}
    default = found.get("default")
    if kind == "choice":
        field["options"] = options = []
        for option in _items(found.get("options"), MAX_OPTIONS, key + " options"):
            if type(option) is not list or len(option) != 2 or type(option[0]) not in (int, str):
                raise Bad(key + ": bad option")
            options.append((option[0], _label(option[1], key + " option")))
    elif kind == "number":
        field["decimals"] = found.get("decimals") is True
        kinds = (int, float) if field["decimals"] else (int,)
        field["min"] = _limit(found, "min", -BIG, kinds, -BIG, BIG)
        field["max"] = _limit(found, "max", BIG, kinds, -BIG, BIG)
    elif kind in ("text", "secret"):
        field["max"] = _limit(found, "max", 63, (int,), 1, MAX_TEXT)
        if kind == "secret":
            if default is not None:
                raise Bad(key + ": no default for a secret")
            default = ""
    elif kind != "toggle":
        raise Bad(key + ": unknown type")
    if not valid(field, default):
        raise Bad(key + ": bad default")
    field["default"] = default
    return field


def parse(data):
    # Returns (title, fields), or raises Bad
    if len(data) > MAX_FILE:
        raise Bad("Bigger than {} bytes".format(MAX_FILE))
    try:
        found = json.loads(data.decode())
    except ValueError:
        raise Bad("Not valid JSON")
    if type(found) is not dict or type(found.get("format")) is not int:
        raise Bad("No format number")
    if found["format"] > FORMAT:
        raise Bad("Needs a newer Settings app")
    if found["format"] != FORMAT:
        raise Bad("Unknown format number")
    title = _label(found.get("title"), "title")
    fields = [_field(f) for f in _items(found.get("fields"), MAX_FIELDS, "fields")]
    if len(set(f["key"] for f in fields)) != len(fields):
        raise Bad("Two fields have the same key")
    return title, fields


def find():
    # Every installed app with a settings.json, by title. The folder is chosen
    # the way the menu does it, so the page always belongs to the app that runs.
    folders = {}
    for root in ROOTS:
        try:
            names = os.listdir(root)
        except OSError:
            continue  # nothing has been installed there yet
        for name in names:
            path = root + "/" + name
            if name[0] != "." and (file_exists(path + "/__init__.py") or file_exists(path + "/__init__.mpy")):
                folders[name.lower()] = (name, path)

    apps = []
    for low in folders:
        name, path = folders[low]
        if not file_exists(path + "/" + FILE):
            continue
        app = {"state": low + "_config", "title": name, "fields": [], "problem": None}
        try:
            with open(path + "/" + FILE, "rb") as f:
                data = f.read(MAX_FILE + 1)
            app["title"], app["fields"] = parse(data)
        except Bad as e:
            app["problem"] = str(e)
        except Exception as e:  # noqa: BLE001  one bad file mustn't stop the others
            print("Bad settings", path, repr(e))
            app["problem"] = "Couldn't be read"
        apps.append(app)
    return sorted(apps, key=lambda a: a["title"].lower())


def load(app):
    # What the app has saved, with defaults for anything missing or not allowed.
    # State.load() would create the file, so this looks for itself.
    try:
        with open("/state/{}.json".format(app["state"])) as f:
            saved = json.loads(f.read())
    except Exception:  # noqa: BLE001  not saved yet, or damaged
        saved = None
    if type(saved) is not dict:
        saved = {}
    values = {}
    for field in app["fields"]:
        value = saved.get(field["key"])
        values[field["key"]] = value if valid(field, value) else field["default"]
    return values


def save(app, key, value):
    # Leaves the app's other values alone. True if it was read back OK, as
    # State doesn't say when the badge is full.
    try:
        State.modify(app["state"], {key: value})
    except Exception as e:  # noqa: BLE001
        print("Not saved", repr(e))
    now = load(app)[key]
    if type(value) is float:  # can change very slightly on the way
        return abs(now - value) <= abs(value) / 100000
    return now == value


def reset(app):
    State.delete(app["state"])
