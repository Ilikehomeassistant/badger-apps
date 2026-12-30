# Partial updates for the Badger 2350's e-ink screen: only the pixels that
# changed are redrawn, with no flash, in about half the time of a full update.
#
# Port of the partial_update() proposed for the firmware by finebyte, in
# https://github.com/pimoroni/badger2350/pull/35
# The waveform is WF_PARTIAL_2IN9 from Waveshare's epd2in9_V2.py:
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in
# all copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
# THE SOFTWARE.

import time

import micropython

PASSES = 2         # 1 to 4. Fewer is faster (about 0.4s for 1), more is darker
TIDY_AFTER = 25    # partial updates before a pause is used for a full update
FULL_AFTER = 120   # partial updates before a full one happens regardless

COLUMN = 176 // 8  # bytes per screen column
COLUMNS = 264
CHUNK = 6          # columns sent per command

LUT = (
    (0x00, 0x80) + (0,) * 10     # white to white
    + (0x40, 0x40) + (0,) * 10   # white to black
    + (0x80, 0x80) + (0,) * 10   # black to white
    + (0x00, 0x40) + (0,) * 10   # black to black
    + (0,) * 12
    + (0x0A, 0, 0, 0, 0, 0, PASSES - 1)
    + (0x01, 0, 0, 0, 0, 0, 0)
    + (0x01, 0, 0, 0, 0, 0, 0)
    + (0,) * 63
    + (0x22,) * 6 + (0, 0, 0)
)

_shown = bytearray(COLUMN * COLUMNS)  # what the panel is showing
_next = bytearray(COLUMN * COLUMNS)
_known = False    # _shown is right
_partial = False  # the last update was a partial one, so the panel is still powered
count = 0         # partial updates since the last full one


@micropython.viper
def _pack(source: ptr32, out: ptr8):  # noqa: B007, F821
    # One bit per pixel, 1 for black, in columns as the panel wants them
    i = 0
    for x in range(264):
        p = x
        for row in range(22):
            v = 0
            for bit in range(8):
                v = v << 1
                if (source[p] & 0x808080) == 0:
                    v = v | 1
                p += 264
            out[i] = v
            i += 1


@micropython.viper
def _flatten(pixels: ptr32):  # noqa: F821
    # Make greys black or white, as they will be in partial updates, so icons
    # don't change shade after the first one
    for p in range(264 * 176):
        v = pixels[p]
        if (v & 0x808080) == 0:
            pixels[p] = (v >> 24) << 24
        else:
            pixels[p] = v | 0xffffff


def _wait():
    start = time.ticks_ms()
    while display.busy() and time.ticks_diff(time.ticks_ms(), start) < 5000:
        time.sleep_ms(2)


def _write(reg, data):
    view = memoryview(data)
    for x in range(0, COLUMNS, CHUNK):
        y = COLUMNS - 1 - x
        display.command(0x4E, (0,))
        display.command(0x4F, (y & 0xff, y >> 8))
        display.command(reg, tuple(view[x * COLUMN:(x + CHUNK) * COLUMN]))


def full():
    global _known, _partial, count
    _wait()
    if _partial:
        display.command(0x3C, (0xC0,))  # border back to normal
    _flatten(memoryview(display))
    _pack(memoryview(display), _shown)
    display.update()
    _known = True
    _partial = False
    count = 0


def update():
    global _shown, _next, _partial, count
    if not _known or count >= FULL_AFTER:
        full()
        return
    _pack(memoryview(display), _next)
    if _next == _shown:
        return
    _wait()
    if _partial:
        _write(0x26, _shown)            # the image to compare with
    display.command(0x3F, (0x22,))      # voltages, same as the firmware uses
    display.command(0x03, (0x17,))
    display.command(0x04, (0x41, 0xAE, 0x32))
    display.command(0x2C, (0x28,))
    _write(0x24, _next)
    display.command(0x32, LUT)
    display.command(0x3C, (0x80,))      # hold the border steady
    display.command(0x22, (0xCC,))
    _wait()
    display.command(0x20, None)
    _shown, _next = _next, _shown
    _partial = True
    count += 1


def tidy():
    # Clear any ghosting. Call when nothing has been pressed for a while.
    if count >= TIDY_AFTER:
        full()


def finish():
    # A full update also powers the panel down, so do one before sleeping
    if _partial:
        full()
    _wait()
