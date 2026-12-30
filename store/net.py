# Talking to the store's web page.

import binascii
import gc
import hashlib
import json
import time

import urequests
import wifi

SITE = "https://ilikehomeassistant.github.io/badger-apps/"
INDEX_MAX = 32 * 1024
REASONS = {-3: "Wrong WiFi password", -2: "WiFi network not found"}


class StoreError(Exception):
    pass


def connect(timeout=30):
    # wifi.connect() stops the app with an error screen once its retries run
    # out, so give up before that. off() puts the retry count back.
    retries = 3
    start = time.ticks_ms()
    if wifi.connect():
        return
    while time.ticks_diff(time.ticks_ms(), start) < timeout * 1000:
        badge.poll()
        if wifi.wlan.isconnected():
            return
        status = wifi.wlan.status()
        if status < 0:
            if retries == 0:
                raise StoreError(REASONS.get(status, "WiFi connection failed"))
            retries -= 1
            wifi.connect()
            time.sleep(1)
        time.sleep(0.1)
    raise StoreError("WiFi connection timed out")


def off():
    try:
        wifi.disconnect()
    except Exception:  # noqa: BLE001
        wifi.wlan = None


def _open(path):
    gc.collect()
    try:
        r = urequests.get(SITE + path, timeout=15)
    except (OSError, ValueError) as e:
        print("GET", path, repr(e))
        raise StoreError("Couldn't reach the store")
    if r.status_code != 200:
        r.close()
        raise StoreError("Store error {}".format(r.status_code))
    return r


def index():
    r = _open("index.json")
    try:
        data = b""
        while len(data) <= INDEX_MAX:
            block = r.raw.read(1024)
            if not block:
                break
            data += block
        return json.loads(data)["apps"]
    except (OSError, ValueError, KeyError) as e:
        print("Bad index", repr(e))
        raise StoreError("Couldn't read the app list")
    finally:
        r.close()


def download(path, size, sha256, target):
    # Save to target, checking it arrived complete and unchanged
    r = _open(path + "?v=" + sha256[:8])
    check = hashlib.sha256()
    left = size
    try:
        with open(target, "wb") as f:
            while left:
                block = r.raw.read(min(1024, left))
                if not block:
                    break
                f.write(block)
                check.update(block)
                left -= len(block)
    except OSError as e:
        print("Download", path, repr(e))
        raise StoreError("Download was interrupted")
    finally:
        r.close()
    if left or binascii.hexlify(check.digest()).decode() != sha256:
        raise StoreError("Download was damaged")
