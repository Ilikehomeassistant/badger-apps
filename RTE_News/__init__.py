# RTE News headlines for Badger 2350.
#
# UP / DOWN (or A / C)  previous / next page
# B                     refresh now
#
# Headlines are cached, so turning pages after a sleep doesn't need WiFi.
# They refresh by themselves too. How often is in the Settings app, under App
# settings, which settings.json adds it to.

import gc
import time

import secrets
import urequests
import wifi

import feed

URL = "https://www.rte.ie/feeds/rss/?index=/news/"
WIFI_TIMEOUT = 30  # seconds
MAX_STORIES = 20
PER_PAGE = 4

HEADER_H = 16
FOOTER_H = 14
ROW_H = (screen.height - HEADER_H - FOOTER_H) // PER_PAGE
LINE_H = 14
TEXT_X = 28

screen.font = font.nope
badge.mode(FAST_UPDATE | NON_BLOCKING)

state = {
    "stories": [],
    "page": 0,
    "updated": "",
    "checked": 0,
    "failed": False,
    "reason": "",
    "network": None
}
State.load("rte_news", state)

# Saved by the Settings app, if it's installed. 0 means only refresh when B is
# pressed. The default is in settings.json too.
config = {}
State.load("rte_news_config", config)
REFRESH_MINUTES = config.get("minutes")
if type(REFRESH_MINUTES) is not int or not 0 <= REFRESH_MINUTES <= 1440:
    REFRESH_MINUTES = 30


def network():
    # Changes when the WiFi name or password does. It's only a short checksum,
    # so the password itself isn't saved here.
    return hash("{}\n{}".format(getattr(secrets, "WIFI_SSID", ""), getattr(secrets, "WIFI_PASSWORD", ""))) & 0xffff


def now():
    # Seconds from the battery backed clock, which keeps going during sleep
    y, mo, d, h, mi, s = rtc.datetime()[:6]
    return time.mktime((y, mo, d, h, mi, s, 0, 0))


def set_alarm(minutes):
    rtc.clear_alarm()
    if REFRESH_MINUTES:
        rtc.set_alarm(minutes=minutes)


def refresh_due():
    if state["failed"] and state["network"] != network():
        return True  # the WiFi settings were changed, so try again now
    if not REFRESH_MINUTES:
        return not state["checked"]
    return minutes_left() == 0


def minutes_left():
    # Minutes until the next refresh. A clock that jumped backwards means now.
    age = (now() - state["checked"]) // 60
    if age < 0:
        return 0
    return max(0, REFRESH_MINUTES - age)


def page_count():
    return max(1, (len(state["stories"]) + PER_PAGE - 1) // PER_PAGE)


REASONS = {-3: "Wrong WiFi password", -2: "WiFi network not found"}


def connect_wifi():
    # wifi.connect() shows a fatal error once its retries run out, which would
    # leave the badge stuck after a background refresh. Give up before that.
    retries = 3
    start = time.ticks_ms()
    if wifi.connect():
        return True
    while time.ticks_diff(time.ticks_ms(), start) < WIFI_TIMEOUT * 1000:
        badge.poll()
        if wifi.wlan.isconnected():
            return True
        status = wifi.wlan.status()
        if status < 0:
            if retries == 0:
                raise OSError(REASONS.get(status, "WiFi connection failed"))
            retries -= 1
            wifi.connect()
            time.sleep(1)
        time.sleep(0.1)
    return False


def fetch_stories():
    gc.collect()
    r = urequests.get(URL, timeout=15)
    try:
        if r.status_code != 200:
            raise OSError("HTTP {}".format(r.status_code))
        stories = feed.read_titles(r.raw, MAX_STORIES)
        headers = getattr(r, "headers", None) or {}
    finally:
        r.close()
    if not stories:
        raise ValueError("No headlines in feed")
    return stories, feed.irish_time(headers.get("Date", ""))


def refresh():
    draw_message("Getting the latest headlines...", "", "Unofficial app by atomicdude")
    try:
        if not connect_wifi():
            raise OSError("WiFi connection timed out")
        stories, updated = fetch_stories()
        state["stories"] = stories
        state["updated"] = updated
        state["page"] = 0
        state["failed"] = False
    except Exception as e:  # noqa: BLE001
        print("RTE News refresh failed:", repr(e))
        state["failed"] = True
        reason = str(e)
        state["reason"] = reason if "WiFi" in reason else "Couldn't reach RTÉ"
    finally:
        # Radio off to save power. This also resets wifi's retry count, which
        # otherwise runs out after a few offline refreshes.
        try:
            wifi.disconnect()
        except Exception:  # noqa: BLE001
            wifi.wlan = None
    state["checked"] = now()
    state["network"] = network()
    State.save("rte_news", state)
    # Also clears an alarm that has just gone off
    set_alarm(REFRESH_MINUTES)
    gc.collect()


def draw_header():
    title = "RTÉ News"
    w, _ = screen.measure_text(title)
    x = (screen.width - w) // 2

    screen.pen = color.black
    for y in (4, 6, 8, 10):
        screen.line(4, y, screen.width - 4, y)
    screen.line(0, 15, screen.width, 15)

    screen.pen = color.white
    screen.shape(shape.rectangle(x - 5, 0, w + 10, 15))
    screen.pen = color.black
    screen.text(title, x, 1)


def draw_message(*lines):
    screen.pen = color.white
    screen.clear()
    draw_header()
    screen.pen = color.black
    y = 60
    for line in lines:
        w, _ = screen.measure_text(line)
        screen.text(line, (screen.width - w) // 2, y)
        y += 20
    badge.update()


def draw_story(number, title, y):
    label = str(number)
    w, _ = screen.measure_text(label)
    screen.pen = color.black
    screen.shape(shape.rectangle(4, y + 4, 19, 17))
    screen.pen = color.white
    screen.text(label, 4 + (19 - w) // 2, y + 5)

    screen.pen = color.black
    lines = feed.wrap(title, screen.width - TEXT_X - 4,
                      lambda t: screen.measure_text(t)[0], 2)
    # centre single line headlines next to their number
    ty = y + 5 if len(lines) == 1 else y + 2
    for line in lines:
        screen.text(line, TEXT_X, ty)
        ty += LINE_H


def draw_footer():
    y = screen.height - FOOTER_H
    screen.pen = color.black
    screen.shape(shape.rectangle(0, y, screen.width, FOOTER_H))
    screen.pen = color.white

    if state["failed"]:
        left = "Offline"
        if state["updated"]:
            left += " (" + state["updated"] + ")"
    else:
        left = "Updated " + state["updated"]
    screen.text(left, 4, y)

    mid = "B: Refresh"
    w, _ = screen.measure_text(mid)
    screen.text(mid, (screen.width - w) // 2 + 20, y)

    right = "{}/{}".format(state["page"] + 1, page_count())
    w, _ = screen.measure_text(right)
    screen.text(right, screen.width - w - 4, y)


def draw():
    if not state["stories"]:
        draw_message(state["reason"], "Press B to try again, or", "pick a network in Settings")
        return

    screen.pen = color.white
    screen.clear()
    draw_header()

    first = state["page"] * PER_PAGE
    for i, title in enumerate(state["stories"][first:first + PER_PAGE]):
        y = HEADER_H + i * ROW_H
        if i:
            screen.pen = color.light_grey
            screen.line(4, y, screen.width - 4, y)
        draw_story(first + i + 1, title, y)

    draw_footer()
    badge.update()


changed = True

if not rtc.alarm_status() and not refresh_due():
    # Showing cached headlines, so wake up when they are due a refresh
    set_alarm(minutes_left())


def update():
    global changed

    page = state["page"]
    if badge.pressed(BUTTON_DOWN) or badge.pressed(BUTTON_C):
        page += 1
    if badge.pressed(BUTTON_UP) or badge.pressed(BUTTON_A):
        page -= 1
    page = min(max(page, 0), page_count() - 1)
    if page != state["page"]:
        state["page"] = page
        State.save("rte_news", state)
        changed = True

    if badge.pressed(BUTTON_B) or rtc.alarm_status() or refresh_due():
        refresh()
        changed = True

    if changed:
        draw()
        changed = False

    # On battery this goes to sleep after 5 seconds, a button or the alarm wakes it
    wait_for_button_or_alarm(timeout=5000)


def on_exit():
    rtc.clear_alarm()


run(update)
