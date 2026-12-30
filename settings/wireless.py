# Finding and joining networks. Uses network directly, because the wifi module
# stops the app with an error screen when it can't connect.

import time

import network

REASONS = {-3: "Wrong password", -2: "Network not found", -1: "Connection refused"}


def scan():
    # [(name, signal, needs a password)], strongest first
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    best = {}
    for _ in range(2):
        for ap in wlan.scan():
            try:
                name = ap[0].decode("utf-8")
            except UnicodeError:
                continue
            if name.strip("\x00") and (name not in best or ap[3] > best[name][0]):
                best[name] = (ap[3], ap[4] != 0)
        if best:
            break
        time.sleep(1)
    return sorted([(n, s, locked) for n, (s, locked) in best.items()], key=lambda n: -n[1])


def join(name, password, timeout=25):
    # Returns None if it worked, or the reason it didn't
    wlan = network.WLAN(network.STA_IF)
    reason = "Timed out"
    try:
        wlan.active(True)
        wlan.disconnect()
        for _ in range(2):
            wlan.connect(name, password)
            start = time.ticks_ms()
            while time.ticks_diff(time.ticks_ms(), start) < timeout * 1000:
                badge.poll()
                if wlan.isconnected():
                    return None
                if wlan.status() < 0:
                    reason = REASONS.get(wlan.status(), "Connection failed")
                    break
                time.sleep(0.1)
            else:
                return "Timed out"
            time.sleep(1)
    except OSError as e:
        reason = "WiFi error {}".format(e)
    return reason


def off():
    try:
        wlan = network.WLAN(network.STA_IF)
        wlan.disconnect()
        wlan.active(False)
    except OSError:
        pass
