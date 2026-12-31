# The picture shown while an app opens. Shared by Store and System Stats.
#
# It only shows when the app is opened, not when the badge wakes up in it. The
# app gets ready behind it, and any button skips the wait at the end. If anything
# goes wrong here, the app just opens without it.

import time

import powman

HOLD = 700      # ms to leave it up once it's drawn
LIMIT = 5000    # ms, in case the screen never says it has finished

_shown = None   # when it went up


def show(path="splash.png"):
    global _shown
    try:
        # Opening an app restarts the badge itself. Waking up is a button or an alarm.
        if powman.get_wake_reason() != powman.WAKE_WATCHDOG:
            return
        picture = image.load(path)
        badge.mode(FAST_UPDATE | NON_BLOCKING)
        screen.blit(picture, rect(0, 0, screen.width, screen.height))
        badge.update()
        _shown = time.ticks_ms()
    except Exception as e:  # noqa: BLE001
        print("No splash screen:", repr(e))


def wait():
    # Call when the app is ready to draw
    global _shown
    if _shown is None:
        return
    began = drawn = _shown
    _shown = None
    try:
        while True:
            badge.poll()
            if badge.pressed():
                badge.poll()  # that press was only to skip this
                return
            now = time.ticks_ms()
            if display.busy():
                drawn = now
            if time.ticks_diff(now, drawn) >= HOLD or time.ticks_diff(now, began) >= LIMIT:
                return
            time.sleep_ms(5)
    except Exception as e:  # noqa: BLE001
        print("Splash screen:", repr(e))
