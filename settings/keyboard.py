# On-screen keyboard. A / C move left and right, UP / DOWN move between rows
# and B presses the highlighted key.

import ui

LAYOUTS = (
    ("1234567890", "qwertyuiop", "asdfghjkl-", "zxcvbnm._@"),
    ("1234567890", "QWERTYUIOP", "ASDFGHJKL-", "ZXCVBNM._@"),
    ("!\"#$%&'()*", "+,-./:;<=>", "?@[\\]^_`{|", "}~"),
)
LOWER, UPPER, SYMBOLS = 0, 1, 2
FN = 4  # row number of the function keys

KEY_W = 26
KEY_H = 26
FN_W = (40, 40, 56, 40, 42, 42)
LEFT_X = 2
KEYS_Y = 40


def fn_labels(layout):
    return ("abc" if layout == UPPER else "ABC",
            "abc" if layout == SYMBOLS else "#+=",
            "Space", "Del", "Exit", "OK")


def draw_key(label, x, y, w, on):
    screen.pen = color.black
    if on:
        ui.box(x, y, w - 1, KEY_H - 1)
        screen.pen = color.white
    else:
        screen.shape(shape.rectangle(x, y, w - 1, KEY_H - 1).stroke(1))
    ui.text(label, x + (w - ui.width(label)) // 2, y + 6)


def draw(title, value, layout, row, col, note):
    ui.header(title)

    # What has been typed. Show the end if it's too long, and make spaces visible
    shown = ui.printable(value).replace(" ", "\u00b7") + "_"
    count = note or str(len(value))
    room = screen.width - 22 - ui.width(count)
    while ui.width(shown) > room:
        shown = shown[1:]
    screen.shape(shape.rectangle(2, 18, screen.width - 4, 19).stroke(1))
    ui.text(shown, 7, 21)
    ui.text(count, screen.width - 7 - ui.width(count), 21)

    for r, keys in enumerate(LAYOUTS[layout]):
        for c, key in enumerate(keys):
            draw_key(key, LEFT_X + c * KEY_W, KEYS_Y + r * KEY_H, KEY_W, r == row and c == col)
    for c, label in enumerate(fn_labels(layout)):
        draw_key(label, LEFT_X + sum(FN_W[:c]), KEYS_Y + FN * KEY_H + 2, FN_W[c], row == FN and c == col)
    ui.show()


def ask(title, value="", shortest=0, longest=63):
    # Returns the text, or None if cancelled
    layout = LOWER
    row, col = 1, 4
    home = (row, col)  # the last letter key, to hop back to after changing layout
    note = ""

    while True:
        if not ui.waiting():  # catch up with every press before drawing
            draw(title, value, layout, row, col, note)
            note = ""
        b = ui.button(120)

        keys = 6 if row == FN else len(LAYOUTS[layout][row])
        if b == BUTTON_A:
            col = (col - 1) % keys
        elif b == BUTTON_C:
            col = (col + 1) % keys
        elif b in (BUTTON_UP, BUTTON_DOWN):
            new = (row + (1 if b == BUTTON_DOWN else -1)) % 5
            if new == FN:
                col = col * 6 // 10
            elif row == FN:
                col = col * 10 // 6
            row = new
        elif row < FN:
            if len(value) < longest:
                value += LAYOUTS[layout][row][col]
            else:
                note = "Max {}".format(longest)
            home = (row, col)
        elif col in (0, 1):
            if col == 0:
                layout = LOWER if layout == UPPER else UPPER
            else:
                layout = LOWER if layout == SYMBOLS else SYMBOLS
            row, col = home
        elif col == 2:
            if len(value) < longest:
                value += " "
        elif col == 3:
            value = value[:-1]
        elif col == 4:
            return None
        elif len(value) < shortest:
            note = "Needs {}+".format(shortest)
        else:
            return value

        if row < FN:
            col = min(col, len(LAYOUTS[layout][row]) - 1)
