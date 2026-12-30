# Saves settings where every app will find them.
#
# Apps can't write to the USB disk (/system), but the firmware's secrets module
# looks for /secrets.py in the badge's own storage first. So that is where
# settings go, and once it exists the secrets.py on the USB disk is ignored.

import os
import sys

PATH = "/secrets.py"
TEMP = "/secrets.tmp"


def load():
    for name in list(sys.modules.keys()):
        if name.split("/")[-1] == "secrets":
            del sys.modules[name]
    import secrets
    return {k: v for k, v in secrets.__dict__.items()
            if not k.startswith("_") and isinstance(v, (str, int, float))}


def save(changes):
    # Keep everything else that is already set. True if it was read back OK.
    values = load()
    values.update(changes)
    with open(TEMP, "w") as f:
        f.write("# Written by the Settings app\n")
        for k in sorted(values):
            f.write("{} = {}\n".format(k, repr(values[k])))
    os.rename(TEMP, PATH)
    now = load()
    return all(now.get(k) == v for k, v in changes.items())


def saved_here():
    return file_exists(PATH)


def forget():
    try:
        os.remove(PATH)
    except OSError:
        pass
