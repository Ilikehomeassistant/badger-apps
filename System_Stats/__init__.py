# System Stats for Badger 2350: battery, memory, storage and more.
#
# UP / DOWN (or A / C)  previous / next page
# B                     read everything again
#
# It only reads. Opening an app restarts the badge, so WiFi is always off here:
# the network shown is the saved one, and it isn't turned on to check.

try:
    import splash
    splash.show()  # first, so everything else gets ready behind it
except Exception as e:  # noqa: BLE001
    print("No splash screen:", repr(e))
    splash = None

import gc
import os

import machine

HEADER_H = 16
FOOTER_H = 14
ROW_H = 20

screen.font = font.nope
badge.mode(FAST_UPDATE | NON_BLOCKING)

# The page is kept, as the badge starts the app again when it wakes up
state = {"page": 0}
State.load("system_stats", state)


def battery():
    return "{}%".format(badge.battery_level())


def voltage():
    return "{:.2f} V".format(badge.battery_voltage())


def power():
    if not badge.usb_connected():
        return "Battery"
    return "USB, charging" if badge.is_charging() else "USB, not charging"


def amount(free, total):
    if not 0 <= free <= total or not total:
        raise ValueError("makes no sense")
    if total < 2 * 1048576:
        return "{} of {} KB free".format(free // 1024, total // 1024)
    return "{:.1f} of {:.1f} MB free".format(free / 1048576, total / 1048576)


def memory():
    gc.collect()
    free = gc.mem_free()
    return amount(free, free + gc.mem_alloc())


def storage(path):
    total, _, free = badge.disk_free(path)
    return amount(free, total)


def speed():
    return "{} MHz".format(machine.freq() // 1000000)


def average(adc):
    return sum(adc.read_u16() for _ in range(10)) / 10


def temperature():
    # The chip's own sensor, measured against the badge's 1.1V reference like the
    # battery is. The formula is from the RP2350 datasheet, and it's only rough.
    volts = average(machine.ADC(machine.ADC.CORE_TEMP)) / average(machine.ADC(machine.Pin.board.SENSE_1V1)) * 1.1
    degrees = 27 - (volts - 0.706) / 0.001721
    if not -40 <= degrees <= 125:
        raise ValueError("makes no sense")
    return "About {:.0f}°C".format(degrees)


def awake():
    seconds = badge.ticks // 1000
    if seconds < 60:
        return "{} s".format(seconds)
    minutes = seconds // 60
    if minutes < 60:
        return "{} min".format(minutes)
    return "{} h {} min".format(minutes // 60, minutes % 60)


def network():
    import secrets
    return getattr(secrets, "WIFI_SSID", "") or "None"


def firmware():
    import version
    # Looks like badger-v3.1.1-micropython
    return version.BUILD.replace("badger-", "").replace("-micropython", "")


def micropython():
    return os.uname().release


PAGES = (
    (("Battery", battery), ("Battery voltage", voltage), ("Power", power), ("Memory", memory),
     ("Badge storage", lambda: storage("/")), ("USB disk", lambda: storage("/system"))),
    (("Chip speed", speed), ("Chip temperature", temperature), ("Awake for", awake), ("Saved WiFi", network),
     ("Firmware", firmware), ("MicroPython", micropython)),
)


def reading(get):
    # One thing that can't be read mustn't stop the rest
    try:
        return str(get())
    except Exception as e:  # noqa: BLE001
        print("Can't read:", repr(e))
        return "Can't read"


def printable(s):
    # Only what the font can draw. Square brackets are markup to screen.text()
    out = ""
    for ch in s:
        c = ord(ch)
        ch = {"[": "(", "]": ")"}.get(ch, ch)
        out += ch if 32 <= c < 127 or 0xa1 <= c < 0x180 or c == 0x2019 else "?"
    return out


def width(s):
    return screen.measure_text(s)[0]


def fit(s, room):
    if width(s) <= room:
        return s
    while s and width(s + "...") > room:
        s = s[:-1]
    return s + "..."


def draw_header():
    title = "System Stats"
    w = width(title)
    x = (screen.width - w) // 2

    screen.pen = color.black
    for y in (4, 6, 8, 10):
        screen.line(4, y, screen.width - 4, y)
    screen.line(0, 15, screen.width, 15)

    screen.pen = color.white
    screen.shape(shape.rectangle(x - 5, 0, w + 10, 15))
    screen.pen = color.black
    screen.text(title, x, 1)


def draw_footer():
    y = screen.height - FOOTER_H
    screen.pen = color.black
    screen.shape(shape.rectangle(0, y, screen.width, FOOTER_H))
    screen.pen = color.white
    screen.text("B: Refresh   C: Next page", 4, y)
    right = "{}/{}".format(state["page"] + 1, len(PAGES))
    screen.text(right, screen.width - width(right) - 4, y)


def draw():
    # Read first, so drawing isn't held up part way through
    rows = [(label, printable(reading(get))) for label, get in PAGES[state["page"]]]
    screen.pen = color.white
    screen.clear()
    draw_header()
    y = HEADER_H + 2
    for label, value in rows:
        screen.pen = color.black
        screen.text(label, 6, y + 2)
        value = fit(value, screen.width - width(label) - 24)
        screen.text(value, screen.width - 6 - width(value), y + 2)
        y += ROW_H
    draw_footer()
    badge.update()


if type(state["page"]) is not int or not 0 <= state["page"] < len(PAGES):
    state["page"] = 0
changed = True


def update():
    global changed

    page = state["page"]
    if badge.pressed(BUTTON_DOWN) or badge.pressed(BUTTON_C):
        page += 1
    if badge.pressed(BUTTON_UP) or badge.pressed(BUTTON_A):
        page -= 1
    page %= len(PAGES)
    if page != state["page"]:
        state["page"] = page
        State.save("system_stats", state)
        changed = True
    if badge.pressed(BUTTON_B):
        changed = True

    if changed:
        draw()
        changed = False

    # On battery this goes to sleep after 15 seconds, and a button wakes it
    wait_for_button_or_alarm(timeout=15000)


if splash:
    splash.wait()
run(update)
