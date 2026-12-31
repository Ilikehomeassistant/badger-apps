# Talking to the store's web page.

import binascii
import gc
import hashlib
import json
import time

import secrets
import urequests
import wifi

import signed

SITE = "https://ilikehomeassistant.github.io/badger-apps/"
LIST = "apps.signed"
LIST_MAX = 64 * 1024
REASONS = {-3: "Wrong WiFi password", -2: "WiFi network not found"}


class StoreError(Exception):
    pass


class WiFiError(StoreError):
    pass


class NoWiFi(WiFiError):
    pass


def connect(timeout=30):
    # wifi.connect() stops the app with an error screen once its retries run
    # out, so give up before that. off() puts the retry count back.
    # It does the same if there's no network name, so check that first.
    if not getattr(secrets, "WIFI_SSID", ""):
        raise NoWiFi("WiFi isn't set up yet")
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
                raise WiFiError(REASONS.get(status, "WiFi connection failed"))
            retries -= 1
            wifi.connect()
            time.sleep(1)
        time.sleep(0.1)
    raise WiFiError("WiFi connection timed out")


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


def index(newest):
    # The app list and its serial number. Nothing in it is used, or even read,
    # until the signature is checked. newest is the highest serial seen so far:
    # going back to an older list could bring back an app version with a bug.
    r = _open(LIST)
    try:
        data = b""
        while len(data) <= LIST_MAX:
            block = r.raw.read(1024)
            if not block:
                break
            data += block
    except (OSError, ValueError) as e:
        print("App list", repr(e))
        raise StoreError("Download was interrupted")
    finally:
        r.close()
    if len(data) > LIST_MAX:
        raise StoreError("The app list is too big")

    # The first line is the signature, and the rest is what was signed
    line, _, body = data.partition(b"\n")
    try:
        good = signed.verify(body, binascii.unhexlify(line))
    except ValueError:
        good = False
    if not good:
        raise StoreError("The app list isn't genuine")
    try:
        found = json.loads(body)
        serial, apps = found["serial"], found["apps"]
        if found["store"] != "badger-apps" or type(serial) is not int or type(apps) is not list:
            raise ValueError("wrong contents")
    except (ValueError, KeyError, TypeError) as e:
        print("App list", repr(e))
        raise StoreError("Couldn't read the app list")
    if serial < max(newest, signed.OLDEST):
        raise StoreError("The store sent an old app list")
    return serial, apps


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
    except (OSError, ValueError) as e:  # ValueError if the connection drops
        print("Download", path, repr(e))
        raise StoreError("Download was interrupted")
    finally:
        r.close()
    if left or binascii.hexlify(check.digest()).decode() != sha256:
        raise StoreError("Download was damaged")
