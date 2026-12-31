# Settings for Badger 2350: WiFi, time zone and location, and any settings that
# other apps have added (see appsettings.py).

import os

import appsettings
import keyboard
import store
import ui
import wireless
from places import PLACES

screen.font = font.nope
badge.mode(FAST_UPDATE | NON_BLOCKING)

REGIONS = (("eu", "Ireland / Europe"), ("us", "USA / Canada"), ("australia", "Australia"),
           ("nz", "New Zealand"), ("chile", "Chile"), ("cuba", "Cuba"), ("egypt", "Egypt"),
           ("lebanon", "Lebanon"), ("moldova", "Moldova"))

values = store.load()
apps = appsettings.find()


def save(changes, done):
    global values
    ok = store.save(changes)
    values = store.load()
    if ok:
        ui.notice("Saved", done)
    else:
        ui.notice("Not saved", ["This badge's firmware didn't", "pick up the change. Edit", "secrets.py over USB instead."])


def wifi_join(name, locked):
    # The saved password can be used again, but is never shown
    password = ""
    ask = locked
    kept = values.get("WIFI_PASSWORD", "") if name == values.get("WIFI_SSID") else ""
    if locked and kept:
        pick = ui.choose("Password for this network", [("Use the saved one", ""), ("Type a new one", "")])
        if pick is None:
            return
        ask = pick == 1
        if not ask:
            password = kept
    while True:
        if ask:
            typed = keyboard.ask(name, "" if password == kept else password, 8)
            if typed is None:
                return
            password = typed
        ui.message("WiFi", ["Connecting to", name, "", "This can take a minute..."])
        reason = wireless.join(name, password)
        wireless.off()
        ui.flush()
        if reason is None:
            save({"WIFI_SSID": name, "WIFI_PASSWORD": password}, ["Connected to", name])
            return
        pick = ui.choose(reason, [("Try again", ""), ("Change password", ""),
                                  ("Save it anyway", ""), ("Cancel", "")])
        if pick == 2:
            save({"WIFI_SSID": name, "WIFI_PASSWORD": password}, ["Not tested:", name])
            return
        if pick not in (0, 1):
            return
        ask = pick == 1


def signal(strength):
    if strength > -60:
        return "Strong"
    return "OK" if strength > -75 else "Weak"


def wifi_page():
    while True:
        ui.message("WiFi", ["Looking for networks..."])
        try:
            found = wireless.scan()
        except OSError:
            found = []
        ui.flush()
        items = []
        for name, strength, locked in found:
            tag = "Saved" if name == values.get("WIFI_SSID") else signal(strength)
            items.append((name, tag if locked else "Open, " + tag))
        items += [("Type a name...", ""), ("Scan again", "")]
        pick = ui.choose("Choose a network", items)
        if pick is None:
            wireless.off()
            return
        if pick < len(found):
            wifi_join(found[pick][0], found[pick][2])
            return
        if pick == len(found):
            name = keyboard.ask("Network name", "", 1, 32)
            if name:
                locked = ui.choose("Does it have a password?", [("Yes", ""), ("No", "")])
                if locked is not None:
                    wifi_join(name, locked == 0)
            wireless.off()
            return


CLOCK_NOTE = ["", "The time shown changes when", "an app next sets the clock."]


def gmt(hours):
    return "GMT{}{}".format("+" if hours >= 0 else "", hours)


def timezone_page():
    hours = list(range(-12, 15))
    now = values.get("TIMEZONE", 0)
    pick = ui.choose("Time zone (winter time)", [(gmt(h), "") for h in hours],
                     hours.index(now) if now in hours else 12)
    if pick is not None:
        save({"TIMEZONE": hours[pick]}, ["Time zone is " + gmt(hours[pick])] + CLOCK_NOTE)


def region_page():
    codes = [r[0] for r in REGIONS]
    now = values.get("REGION", "eu")
    pick = ui.choose("Clock changes", [(r[1], "") for r in REGIONS], codes.index(now) if now in codes else 0)
    if pick is not None:
        save({"REGION": codes[pick]}, ["Clocks change like", REGIONS[pick][1]] + CLOCK_NOTE)


def place_index():
    try:
        lat, lon = float(values.get("LAT", "")), float(values.get("LON", ""))
    except ValueError:
        return None
    for i, (_, a, b) in enumerate(PLACES):
        if abs(lat - a) < 0.03 and abs(lon - b) < 0.03:
            return i
    return -1


def ask_number(title, value, limit):
    while True:
        typed = keyboard.ask(title, str(value), 1, 12)
        if typed is None:
            return None
        try:
            number = float(typed)
            if -limit <= number <= limit:
                return typed.strip()
        except ValueError:
            pass
        value = typed
        ui.notice(title, ["That needs to be a number", "from -{} to {}".format(limit, limit)])


def place_page():
    now = place_index()
    pick = ui.choose("Location", [(p[0], "") for p in PLACES] + [("Type coordinates...", "")],
                     now if now is not None and now >= 0 else 0)
    if pick is None:
        return
    if pick < len(PLACES):
        name, lat, lon = PLACES[pick]
        save({"LAT": str(lat), "LON": str(lon)}, ["Location is now", name])
        return
    lat = ask_number("Latitude", values.get("LAT", ""), 90)
    if lat is None:
        return
    lon = ask_number("Longitude", values.get("LON", ""), 180)
    if lon is not None:
        save({"LAT": lat, "LON": lon}, ["Location is now", lat + ", " + lon])


def ask_field(field, value):
    # A new value for one of an app's settings, or None to leave it as it is
    kind = field["type"]
    title = field["title"]
    if kind == "toggle":
        return not value
    if kind == "choice":
        codes = [o[0] for o in field["options"]]
        pick = ui.choose(title, [(o[1], "") for o in field["options"]], codes.index(value))
        return None if pick is None else codes[pick]
    if kind == "text":
        return keyboard.ask(title, value, 0, field["max"])
    if kind == "secret":
        # Like the WiFi password, a saved one is never shown
        if value:
            pick = ui.choose(title, [("Type a new one", ""), ("Erase it", "")])
            if pick != 0:
                return None if pick is None else ""
        return keyboard.ask(title, "", 1, field["max"])
    typed = str(value)
    while True:
        typed = keyboard.ask(title, typed, 1, 12)
        if typed is None:
            return None
        try:
            number = float(typed) if field["decimals"] and "." in typed else int(typed)
        except ValueError:
            number = None
        if appsettings.valid(field, number):
            return number
        ui.notice(title, ["That needs to be a " + ("number" if field["decimals"] else "whole number"),
                          "from {} to {}".format(field["min"], field["max"])])


def shown(field, value):
    kind = field["type"]
    if kind == "toggle":
        return "On" if value else "Off"
    if kind == "choice":
        return [label for v, label in field["options"] if type(v) is type(value) and v == value][0]
    if kind == "secret":
        return "Saved" if value else "Not set"
    return str(value)


def app_page(app):
    if app["problem"]:
        ui.notice(app["title"], ["This app's settings.json", "can't be used:", "", app["problem"]])
        return
    pick = 0
    while True:
        now = appsettings.load(app)
        pick = ui.choose(app["title"], [(f["title"], shown(f, now[f["key"]])) for f in app["fields"]]
                         + [("Reset to defaults", "")], pick)
        if pick is None:
            return
        if pick == len(app["fields"]):
            if ui.choose("Reset " + app["title"] + "?", [("No, keep them", ""), ("Yes, reset them", "")]) == 1:
                appsettings.reset(app)
            continue
        field = app["fields"][pick]
        value = ask_field(field, now[field["key"]])
        if value is not None and not appsettings.save(app, field["key"], value):
            ui.notice("Not saved", ["The badge couldn't save that.", "It may be full."])


def apps_page():
    if not apps:
        ui.notice("App settings", ["None of your apps have", "added any settings."])
        return
    pick = 0
    while True:
        pick = ui.choose("App settings", [(a["title"], "Problem" if a["problem"] else "") for a in apps], pick)
        if pick is None:
            return
        app_page(apps[pick])


def usb_page():
    global values
    if not store.saved_here():
        ui.notice("USB settings", ["Already using secrets.py", "from the USB disk."])
        return
    pick = ui.choose("Erase settings saved here?", [("No, keep them", ""), ("Yes, use secrets.py", "")])
    if pick == 1:
        store.forget()
        values = store.load()
        ui.notice("USB settings", ["Now using secrets.py", "from the USB disk."])


def about_page():
    lines = ["Battery: {}%{}".format(badge.battery_level(), " (USB)" if badge.usb_connected() else ""),
             "MicroPython " + os.uname().release]
    try:
        size, _, free = badge.disk_free()
        lines.append("Disk: {:.1f} of {:.1f} MB free".format(free / 1048576, size / 1048576))
    except (AttributeError, OSError):
        pass
    lines.append("Settings from: " + ("this app" if store.saved_here() else "secrets.py"))
    lines.append("Settings app by atomicdude")
    ui.notice("About", lines)


PAGES = (wifi_page, timezone_page, region_page, place_page, apps_page, usb_page, about_page)
selected = 0


def update():
    global selected

    region = dict(REGIONS).get(values.get("REGION"), "Not set")
    place = place_index()
    place = "Not set" if place is None else "Custom" if place < 0 else PLACES[place][0]
    selected = ui.choose("Settings", [
        ("WiFi", values.get("WIFI_SSID") or "Not set"),
        ("Time zone", gmt(values.get("TIMEZONE", 0))),
        ("Clock changes", region),
        ("Location", place),
        ("App settings", str(len(apps)) if apps else "None"),
        ("Use USB settings", "" if store.saved_here() else "In use"),
        ("About", ""),
    ], selected, back=False)
    PAGES[selected]()


ui.start()
run(update)
