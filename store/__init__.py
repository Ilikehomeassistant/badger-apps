# Store for Badger 2350: install apps over WiFi and open them.

import library
import net
import ui

screen.font = font.nope
badge.mode(FAST_UPDATE | NON_BLOCKING)

GET_APPS = "Get apps..."

online = None  # the store's app list, once it has been fetched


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


def open_app(name):
    # Same as the menu does it: note what to run, then restart into it
    ui.message("Store", ["Opening..."])
    State.modify("menu", {"running": library.ROOT + "/" + name})
    ui.stop()
    reset()


def confirm(title, yes):
    return ui.choose(title, [("No", ""), (yes, "")]) == 1


def install(app):
    title = app["name"]
    if not library.room_for(app):
        ui.notice(title, ["Not enough space.", "Remove an app first."])
        return False

    def progress(done, total):
        ui.message(title, ["Installing...", "", "{} of {} files".format(done, total)])

    try:
        progress(0, len(app["files"]))
        net.connect()
        library.install(app, net.download, progress)
    except net.StoreError as e:
        ui.notice(title, [str(e), "", "Nothing was changed.", "Try again in a few minutes."])
        return False
    except (OSError, ValueError) as e:
        print("Install failed:", repr(e))
        ui.notice(title, ["Couldn't install this app."])
        return False
    finally:
        net.off()
        ui.flush()
    return True


def has_update(name, info):
    app = find(name)
    return app is not None and app["version"] != info["version"]


def find(name):
    for app in online or []:
        if app["id"] == name:
            return app
    return None


def installed_page(name):
    while True:
        info = library.installed().get(name)
        if info is None:
            return
        actions = [("Open", "")]
        if has_update(name, info):
            actions.append(("Update", "to " + find(name)["version"]))
        actions.append(("Remove", ""))
        title = "{} {}".format(info["name"], info["version"]).strip()
        pick = ui.choose(title, actions)
        if pick is None:
            return
        action = actions[pick][0]
        if action == "Open":
            open_app(name)
        elif action == "Update":
            install(find(name))
        elif confirm("Remove " + info["name"] + "?", "Yes, remove it"):
            library.remove(name)
            return


def details_page(app):
    # Description of an app that isn't installed yet
    size = sum(f["size"] for f in app["files"])
    lines = wrap(app["description"], screen.width - 16)[:6]
    lines += ["", "Version {}, {} KB".format(app["version"], (size + 1023) // 1024)]
    ui.message(app["name"], lines, "A: Back   B: Install")
    ui.flush()
    while True:
        b = ui.button()
        if b == BUTTON_A:
            return
        if b == BUTTON_B:
            break
    if install(app):
        installed_page(app["id"])


def fetch():
    global online
    ui.message("Store", ["Looking for apps..."])
    try:
        net.connect()
        online = [a for a in net.index()
                  if library.valid_id(a["id"]) and not a.get("usb_only")]
        return True
    except net.StoreError as e:
        ui.notice("Store", [str(e), "", "You can change WiFi", "in the Settings app."])
        return False
    finally:
        net.off()
        ui.flush()


def browse_page():
    if online is None and not fetch():
        return
    selected = 0
    while True:
        mine = library.installed()
        items = []
        for app in online:
            tag = ""
            if app["id"] in mine:
                tag = "Update" if has_update(app["id"], mine[app["id"]]) else "Installed"
            elif is_dir("/system/apps/" + app["id"]):
                tag = "On USB disk"
            items.append((app["name"], tag))
        items.append(("Check again", ""))
        pick = ui.choose("Get apps", items, selected)
        if pick is None:
            return
        selected = pick
        if pick == len(online):
            fetch()
        elif online[pick]["id"] in mine:
            installed_page(online[pick]["id"])
        else:
            details_page(online[pick])


selected = 0


def update():
    global selected
    mine = library.installed()
    names = sorted(mine, key=lambda n: mine[n]["name"].lower())
    items = [(mine[n]["name"], "Update" if has_update(n, mine[n]) else "") for n in names]
    items.append((GET_APPS, "{} KB free".format(library.free() // 1024)))
    selected = ui.choose("Store", items, selected, back=False)
    if selected < len(names):
        installed_page(names[selected])
    else:
        browse_page()


library.tidy()
ui.start()
run(update)
