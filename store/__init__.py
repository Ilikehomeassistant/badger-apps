# Store for Badger 2350: install apps over WiFi and open them.

try:
    import splash
    splash.show()  # first, so everything else gets ready behind it
except Exception as e:  # noqa: BLE001
    print("No splash screen:", repr(e))
    splash = None

import library
import net
import ui

NAME_FONT = font.nope
SMALL_FONT = font.winds
screen.font = NAME_FONT
badge.mode(FAST_UPDATE | NON_BLOCKING)

ROW_H = 36
ROWS = 4
TOP = 17

# The store's app list is kept, so Store opens straight away and works offline
# A list with no serial is from before Store checked signatures, so it isn't used.
saved = {"apps": [], "serial": 0}
State.load("store", saved)
if type(saved["serial"]) is not int or type(saved["apps"]) is not list:
    saved = {"apps": [], "serial": 0}
serial = saved["serial"]
online = [e for e in saved["apps"] if library.valid_entry(e)] if serial else []
icons = {}


def entry_for(name):
    for entry in online:
        if entry["id"] == name:
            return entry
    return None


def details(name):
    # Everything worth knowing about one app, wherever it is
    entry = entry_for(name)
    here = library.installed().get(name)
    usb = library.on_usb(name)
    info = here or usb or entry
    if info is None:
        return None
    return {
        "id": name,
        "name": info["name"],
        "version": info["version"],
        "description": info["description"],
        "author": library.author(entry),
        "entry": entry,
        "here": here is not None,
        "usb": here is None and usb is not None,
        "update": bool((here or usb) and entry and entry["version"] != info["version"]),
    }


def all_apps():
    # Updates first, then what can be opened, then what can be installed
    names = set(library.installed()) | set(e["id"] for e in online)
    apps = [details(n) for n in names]
    return sorted(apps, key=lambda a: (not a["update"], not (a["here"] or a["usb"]), a["name"].lower()))


def wrap(s, room):
    lines = []
    line = ""
    for word in ui.printable(s).split(" "):
        test = line + " " + word if line else word
        if line and ui.width(test) > room:
            lines.append(line)
            line = word
        else:
            line = test
    return lines + [line]


def draw_icon(app, x, y, size):
    path = library.icon_path(app["id"], app["entry"])
    if path not in icons:
        try:
            icons[path] = image.load(path) if path else None
        except Exception as e:  # noqa: BLE001
            print("Bad icon", path, repr(e))
            icons[path] = None
    screen.pen = color.white
    ui.box(x, y, size, size)
    if icons[path]:
        screen.blit(icons[path], rect(x, y, size, size))
    else:
        # No icon: a box with the app's first letter
        screen.pen = color.black
        screen.shape(shape.rectangle(x + 2, y + 2, size - 4, size - 4).stroke(1))
        letter = ui.printable(app["name"][:1])
        ui.text(letter, x + (size - ui.width(letter)) // 2, y + size // 2 - 7)


def tag(label, right, y, on):
    # A little outlined button. Filled in when there's an update.
    w = ui.width(label) + 12
    x = right - w
    fill = label == "Update"
    screen.pen = color.white if on else color.black
    ui.box(x, y, w, 18)
    if fill == on:
        screen.pen = color.black if on else color.white
        ui.box(x + 1, y + 1, w - 2, 16)
        screen.pen = color.white if on else color.black
    else:
        screen.pen = color.black if on else color.white
    ui.text(label, x + 6, y + 2)
    return w


def badge_tag(label, x, y, room, ink):
    # Who published it, in a small outlined tag. Cut short if there isn't room.
    screen.font = SMALL_FONT
    label = ui.fit(ui.printable(label), room - 8)
    screen.pen = ink
    screen.shape(shape.rectangle(x, y, ui.width(label) + 8, 14).stroke(1))
    ui.text(label, x + 4, y + 1)
    screen.font = NAME_FONT


def draw_row(app, y, on):
    if on:
        screen.pen = color.black
        ui.box(0, y, screen.width, ROW_H - 1)
    screen.pen = color.white
    ui.box(5, y + 3, 30, 29)
    draw_icon(app, 8, y + 5, 24)  # its real size, so it stays sharp

    label = "Update" if app["update"] else "Open" if app["here"] or app["usb"] else "Get"
    room = screen.width - 50 - tag(label, screen.width - 6, y + 9, on)
    screen.pen = color.white if on else color.black
    name = ui.fit(ui.printable(app["name"]), room)
    ui.text(name, 42, y + 3)
    left = room - ui.width(name) - 8
    if app["author"] and left >= 50:  # it's on the app's page too
        badge_tag(app["author"], 50 + ui.width(name), y + 3, left, screen.pen)
    screen.font = SMALL_FONT
    ui.text(ui.fit(ui.printable(app["description"]), room), 42, y + 19)
    screen.font = NAME_FONT


def home(selected):
    # The list of apps. Returns (app or None for "check for new apps", position)
    apps = all_apps()
    n = len(apps) + 1
    selected = min(selected, n - 1)
    updates = sum(1 for a in apps if a["update"])
    while True:
        if not ui.waiting():
            ui.header("Store")
            first = max(0, min(selected - 1, n - ROWS))
            for i in range(first, min(first + ROWS, n)):
                y = TOP + (i - first) * ROW_H
                if i < len(apps):
                    draw_row(apps[i], y, i == selected)
                else:
                    screen.pen = color.black
                    if i == selected:
                        ui.box(0, y, screen.width, ROW_H - 1)
                        screen.pen = color.white
                    s = "Check for new apps"
                    ui.text(s, (screen.width - ui.width(s)) // 2, y + 10)
            left = "{} KB free".format(library.free() // 1024)
            if updates:
                left = "{} update{}".format(updates, "" if updates == 1 else "s")
            ui.footer(left, "{}/{}".format(selected + 1, n))
            ui.show()
        b = ui.button()
        if b == BUTTON_UP or b == BUTTON_A:
            selected = (selected - 1) % n
        elif b == BUTTON_DOWN or b == BUTTON_C:
            selected = (selected + 1) % n
        else:
            return (apps[selected] if selected < len(apps) else None), selected


def labels(a, b, c):
    # Name the three buttons, each above the real one
    y = screen.height - 18
    screen.pen = color.black
    ui.box(0, y, screen.width, 18)
    screen.pen = color.white
    for label, x in ((a, 44), (b, 132), (c, 220)):
        ui.text(label, x - ui.width(label) // 2, y + 3)


def draw_page(app):
    ui.header(app["name"])
    draw_icon(app, 8, 22, 48)
    screen.pen = color.black
    ui.text(ui.fit(ui.printable(app["name"]), 190), 66, 22)

    screen.font = SMALL_FONT
    if app["usb"]:
        where = "on the USB disk"
    elif app["here"]:
        where = "installed"
    else:
        where = "{} KB".format((sum(f["size"] for f in app["entry"]["files"]) + 1023) // 1024)
    ui.text("Version {}, {}".format(app["version"], where) if app["version"] else where, 66, 40)
    if app["author"]:
        badge_tag("by " + app["author"], 66, 53, 190, color.black)
        screen.font = SMALL_FONT
    if app["update"]:
        ready = "Version {} is ready".format(app["entry"]["version"])
        ui.text(ready + ("    DOWN: Delete" if app["here"] else ""), 66, 68)
    screen.font = NAME_FONT

    y = 84 if app["update"] else 80
    for line in wrap(app["description"], screen.width - 16)[:5]:
        ui.text(line, 8, y)
        y += 15
    if app["here"] or app["usb"]:
        # C is taken while there's an update, so DOWN deletes then (it always works)
        labels("Back", "Open", "Update" if app["update"] else "Delete" if app["here"] else "")
    else:
        labels("Back", "Install", "")
    ui.show()


def app_page(name):
    while True:
        app = details(name)
        if app is None:
            return
        draw_page(app)
        ui.flush()
        b = ui.button()
        ready = app["here"] or app["usb"]
        if b == BUTTON_A:
            return
        if b == BUTTON_B and ready:
            open_app(app)
        elif (b == BUTTON_B and not ready) or (b == BUTTON_C and app["update"]):
            install(name)
        elif b in (BUTTON_C, BUTTON_DOWN) and app["here"] and \
                ui.choose("Delete " + app["name"] + "?", [("No, keep it", ""), ("Yes, delete it", "")]) == 1:
            library.remove(name)
            icons.clear()
            if details(name) is None:
                return


def open_app(app):
    # Same as the menu does it: note what to run, then restart into it
    ui.message(app["name"], ["", "Opening..."])
    State.modify("menu", {"running": (library.USB if app["usb"] else library.ROOT) + "/" + app["id"]})
    ui.stop()
    reset()


def draw_progress(app, note, done, total):
    ui.header(app["name"])
    draw_icon(app, (screen.width - 48) // 2, 34, 48)
    screen.pen = color.black
    ui.text(note, (screen.width - ui.width(note)) // 2, 94)
    screen.shape(shape.rectangle(32, 118, 200, 16).stroke(2))
    ui.box(35, 121, 194 * done // total, 10)
    ui.show()


def update_list():
    # Needs WiFi to be connected already
    global online, serial
    serial, apps = net.index(serial)
    online = [e for e in apps if library.valid_entry(e) and not e.get("usb_only")]
    State.save("store", {"apps": online, "serial": serial})


def problem(title, e):
    # Say what went wrong, and what to do about it if it's the WiFi
    lines = [str(e), "", "Nothing was changed."]
    if isinstance(e, net.NoWiFi) and not (library.on_usb("settings") or "settings" in library.installed()):
        lines = [str(e), "", "Plug into USB, tap RESET twice", "and edit secrets.py, or copy on", "the Settings app."]
    elif isinstance(e, net.WiFiError):
        lines = [str(e), "", "Open Settings from the menu", "and choose WiFi."]
    ui.notice(title, lines)


def install(name):
    app = details(name)
    try:
        draw_progress(app, "Connecting...", 0, 1)
        net.connect()
        update_list()  # the saved list may be out of date
        entry = entry_for(name)
        if entry is None:
            raise net.StoreError("It's not in the store now")
        if not library.room_for(entry):
            raise net.StoreError("Not enough space")
        steps = len(entry["files"]) + 1
        library.install(entry, net.download,
                        lambda i, n: draw_progress(app, "Installing...", i + 1, steps))
        draw_progress(app, "Done", 1, 1)
    except net.StoreError as e:
        problem(app["name"], e)
    except (OSError, ValueError) as e:
        print("Install failed:", repr(e))
        ui.notice(app["name"], ["Couldn't install this app.", "", "Nothing was changed."])
    finally:
        net.off()
        icons.clear()
        ui.flush()


def check():
    ui.message("Store", ["", "Checking for new apps...", "", "Store by atomicdude"])
    try:
        net.connect()
        update_list()
        try:
            library.save_icons(online, net.download)
        except (net.StoreError, OSError) as e:
            print("Icons:", repr(e))  # they're only pictures, carry on without
    except net.StoreError as e:
        problem("Store", e)
    finally:
        net.off()
        icons.clear()
        ui.flush()


selected = 0


def update():
    global selected
    app, selected = home(selected)
    if app is None:
        check()
        selected = 0
    else:
        app_page(app["id"])


library.tidy()
if splash:
    splash.wait()
ui.start()
if not online:
    check()
run(update)
