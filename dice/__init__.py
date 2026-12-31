# Dice for Badger 2350. B rolls, A / C change how many dice there are.

import random

screen.font = font.nope
badge.mode(FAST_UPDATE | NON_BLOCKING)

SIZE = 46
# Which spots are filled for each number, on a 3 x 3 grid
SPOTS = {1: (4,), 2: (0, 8), 3: (0, 4, 8), 4: (0, 2, 6, 8), 5: (0, 2, 4, 6, 8), 6: (0, 2, 3, 5, 6, 8)}

state = {"dice": [6, 6]}
State.load("dice", state)
changed = True


def center(s, y):
    w, _ = screen.measure_text(s)
    screen.text(s, (screen.width - w) // 2, y)


def draw_die(number, x, y):
    screen.pen = color.black
    screen.shape(shape.rectangle(x, y, SIZE, SIZE))
    screen.pen = color.white
    screen.shape(shape.rectangle(x + 2, y + 2, SIZE - 4, SIZE - 4))
    screen.pen = color.black
    for spot in SPOTS[number]:
        screen.shape(shape.circle(x + 11 + (spot % 3) * 12, y + 11 + (spot // 3) * 12, 4))


def draw():
    dice = state["dice"]
    screen.pen = color.white
    screen.clear()
    screen.pen = color.black
    center("Dice by atomicdude", 4)
    gap = 5
    x = (screen.width - len(dice) * SIZE - (len(dice) - 1) * gap) // 2
    for number in dice:
        draw_die(number, x, 50)
        x += SIZE + gap
    screen.pen = color.black
    center("Total: {}".format(sum(dice)), 116)
    center("A: Fewer    B: Roll    C: More", 158)
    badge.update()


def update():
    global changed
    dice = state["dice"]
    if badge.pressed(BUTTON_B):
        state["dice"] = [random.randint(1, 6) for _ in dice]
        changed = True
    elif badge.pressed(BUTTON_A) and len(dice) > 1:
        dice.pop()
        changed = True
    elif badge.pressed(BUTTON_C) and len(dice) < 5:
        dice.append(random.randint(1, 6))
        changed = True
    if changed:
        changed = False
        State.save("dice", state)
        draw()
    wait_for_button_or_alarm(timeout=30000)


run(update)
