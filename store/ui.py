# Screen drawing and button handling shared by Settings and Store.

import time

import machine

try:
    import epd
except Exception as e:  # noqa: BLE001
    print("No partial updates:", repr(e))
    epd = None

ROW_H = 20
ROWS = 7
TOP = 17
FOOT = 14

_BUTTONS = (BUTTON_A, BUTTON_B, BUTTON_C, BUTTON_UP, BUTTON_DOWN)

# Buttons are checked every 5ms by a timer, even while the screen is updating.
# A press only counts once the button has been steadily down, and it can't count
# again until it has been steadily up, so a bouncing contact can't press twice.
_TICK = 5        # ms
_DOWN_TICKS = 3
_UP_TICKS = 6

_down = bytearray(5)    # 1 while a button counts as held
_steady = bytearray(5)  # ticks spent disagreeing with _down
_ring = bytearray(16)   # presses waiting to be used
_ends = bytearray(2)    # where to write and read in _ring
_timer = None


def _check(_timer):
    # Runs as a hard interrupt, so it must not allocate any memory
    i = 0
    while i < 5:
        held = 0 if _BUTTONS[i].value() else 1
        if held == _down[i]:
            _steady[i] = 0
        else:
            _steady[i] += 1
            if _steady[i] >= (_DOWN_TICKS if held else _UP_TICKS):
                _steady[i] = 0
                _down[i] = held
                after = (_ends[0] + 1) & 15
                if held and after != _ends[1]:
                    _ring[_ends[0]] = i
                    _ends[0] = after
        i += 1


def start():
    global _timer
    # A button that's already down opened the app or woke the badge, so ignore it
    for i, pin in enumerate(_BUTTONS):
        _down[i] = 0 if pin.value() else 1
    _timer = machine.Timer()
    _timer.init(period=_TICK, callback=_check, hard=True)


def stop():
    _timer.deinit()


def flush():
    _ends[1] = _ends[0]


def waiting():
    # Is there a press to deal with? While the screen is still busy there's no
    # hurry to draw, so keep looking until it's free.
    while _ends[0] == _ends[1]:
        if not display.busy():
            return False
        time.sleep_ms(5)
    return True


def button(timeout=30):
    # Wait for a press. On battery, go to sleep after timeout seconds.
    began = time.ticks_ms()
    tidied = False
    while _ends[0] == _ends[1]:
        idle = time.ticks_diff(time.ticks_ms(), began)
        if idle > 4000 and not tidied:
            tidied = True
            if epd:
                epd.tidy()
        if idle > timeout * 1000:
            if epd:
                epd.finish()
            if not badge.usb_connected():
                stop()  # nothing should be ticking while powering down
                badge.sleep()
                start()
            began = time.ticks_ms()
        time.sleep_ms(5)
    i = _ring[_ends[1]]
    _ends[1] = (_ends[1] + 1) & 15
    return _BUTTONS[i]


def show():
    if epd:
        epd.update()
    else:
        display.update()


def printable(s):
    out = ""
    for ch in s:
        c = ord(ch)
        ok = 32 <= c < 127 or 0xa1 <= c < 0x180 or c in (0x2018, 0x2019, 0x201c, 0x201d, 0x2022, 0x2026, 0x20ac)
        out += ch if ok else "?"
    return out


def width(s):
    w = 0
    for i, part in enumerate(s.split("[")):
        if i:
            w += screen.measure_text("[")[0]
        if part:
            w += screen.measure_text(part)[0]
    return w


def text(s, x, y):
    # screen.text() treats [..] as markup, so draw any "[" by itself
    for i, part in enumerate(s.split("[")):
        if i:
            screen.text("[", x, y)
            x += screen.measure_text("[")[0]
        if part:
            screen.text(part, x, y)
            x += screen.measure_text(part)[0]


def fit(s, w):
    if width(s) <= w:
        return s
    while s and width(s + "...") > w:
        s = s[:-1]
    return s + "..."


def box(x, y, w, h):
    screen.shape(shape.rectangle(x, y, w, h))


def header(title):
    screen.pen = color.white
    screen.clear()
    screen.pen = color.black
    for y in (4, 6, 8, 10):
        screen.line(4, y, screen.width - 4, y)
    screen.line(0, 15, screen.width, 15)
    title = fit(printable(title), 200)
    w = width(title)
    x = (screen.width - w) // 2
    screen.pen = color.white
    box(x - 5, 0, w + 10, 15)
    screen.pen = color.black
    text(title, x, 1)


def footer(left, right=""):
    y = screen.height - FOOT
    screen.pen = color.black
    box(0, y, screen.width, FOOT)
    screen.pen = color.white
    text(left, 4, y)
    text(right, screen.width - 4 - width(right), y)


def message(title, lines, foot=""):
    header(title)
    y = 30
    for line in lines:
        line = fit(printable(line), screen.width - 8)
        text(line, (screen.width - width(line)) // 2, y)
        y += 18
    if foot:
        footer(foot)
    show()


def notice(title, lines):
    message(title, lines, "Press any button")
    flush()
    button()


def choose(title, items, selected=0, back=True):
    # items are (label, value) pairs. Returns an index, or None for back.
    n = len(items)
    selected = min(max(selected, 0), n - 1)
    while True:
        if not waiting():  # catch up with every press before drawing
            header(title)
            first = max(0, min(selected - ROWS // 2, n - ROWS))
            for row, (label, value) in enumerate(items[first:first + ROWS]):
                y = TOP + row * ROW_H
                on = first + row == selected
                if on:
                    screen.pen = color.black
                    box(2, y, screen.width - 4, ROW_H - 1)
                screen.pen = color.white if on else color.black
                value = fit(printable(value), 130)
                vw = width(value)
                text(fit(printable(label), screen.width - 22 - vw), 8, y + 3)
                if value:
                    text(value, screen.width - 8 - vw, y + 3)
            footer("A: Back   B: Select" if back else "B: Select   HOME: Exit",
                   "{}/{}".format(selected + 1, n))
            show()

        b = button()
        if b == BUTTON_UP:
            selected = (selected - 1) % n
        elif b == BUTTON_DOWN:
            selected = (selected + 1) % n
        elif b == BUTTON_A:
            if back:
                return None
        else:
            return selected
