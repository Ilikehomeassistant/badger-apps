# Saves settings where every app will find them.
#
# Apps can't write to the USB disk (/system), but the firmware's secrets module
# looks for /secrets.py in the badge's own storage first. So that is where
# settings go, and once it exists the secrets.py on the USB disk is ignored.
#
# Some apps, like the badge's own Clock, look in "/" first and so import that
# file directly instead of the firmware's module. It has to work both ways, so
# it has its own version of the firmware's require().

import os
import sys

PATH = "/secrets.py"
TEMP = "/secrets.tmp"
HEADING = "# Written by the Settings app\n"
REQUIRE = '''

def require(*names):
    # For apps that import this file directly
    unset = [n for n in names if globals().get(n) in (None, "")]
    if unset:
        from badgeware import fatal_error
        fatal_error("Not set up yet", "Open the Settings app and set " + ", ".join(unset))
'''


def _keep(value):
    # Can this be written to the file and read back?
    if isinstance(value, (list, tuple)):
        return all(_keep(v) for v in value)
    if isinstance(value, dict):
        return all(_keep(k) and _keep(value[k]) for k in value)
    return value is None or isinstance(value, (str, bytes, bool, int, float))


def load():
    for name in list(sys.modules.keys()):
        if name.split("/")[-1] == "secrets":
            del sys.modules[name]
    import secrets
    return {k: v for k, v in secrets.__dict__.items() if not k.startswith("__") and _keep(v)}


def _write(text):
    # Check the new file before it takes the old one's place, so that running
    # out of room or power can't lose what was there. True if it worked.
    try:
        with open(TEMP, "w") as f:
            f.write(text)
        with open(TEMP) as f:
            same = f.read() == text
        if same:
            os.rename(TEMP, PATH)
            return True
    except OSError as e:
        print("Not saved", repr(e))
    _remove(TEMP)
    return False


def _remove(path):
    try:
        os.remove(path)
    except OSError:
        pass


def repair():
    # Settings 1.5 and older left out require(), which stops Clock from opening.
    # Add it to the end, and leave everything already there exactly as it is.
    _remove(TEMP)  # left behind if the power went while saving
    try:
        with open(PATH) as f:
            text = f.read()
    except OSError:
        return  # nothing has been saved here
    if text.startswith(HEADING) and "\ndef require(" not in text:
        _write(text + REQUIRE)


def save(changes):
    # Keep everything else that is already set. True if it was read back OK.
    values = load()
    values.update(changes)
    lines = ["{} = {}\n".format(k, repr(values[k])) for k in sorted(values)]
    if not _write(HEADING + "".join(lines) + REQUIRE):
        return False
    now = load()
    return all(now.get(k) == v for k, v in changes.items())


def saved_here():
    return file_exists(PATH)


def forget():
    _remove(PATH)
    _remove(TEMP)
