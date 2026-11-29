"""Linux evdev key codes by X11 key name, for ydotool."""

LETTER_ROWS = (("qwertyuiop", 16), ("asdfghjkl", 30), ("zxcvbnm", 44))
KEYPAD_CODES = (82, 79, 80, 81, 75, 76, 77, 71, 72, 73)


def build_evdev_codes():
    codes = {
        "Control_L": 29, "Control_R": 97, "Alt_L": 56, "Alt_R": 100, "Shift_L": 42, "Shift_R": 54,
        "Return": 28, "Escape": 1, "space": 57, "Tab": 15, "Prior": 104, "Next": 109,
        "End": 107, "Home": 102, "Left": 105, "Up": 103, "Right": 106, "Down": 108,
        "Insert": 110, "Delete": 111, "KP_Decimal": 83, "KP_Divide": 98, "KP_Multiply": 55,
        "KP_Subtract": 74, "KP_Add": 78, "F11": 87, "F12": 88,
    }
    codes.update({f"F{n}": code for n, code in zip(range(1, 11), range(59, 69))})
    codes.update({f"F{n}": 183 + n - 13 for n in range(13, 25)})
    codes.update(zip("1234567890", range(2, 12)))
    for letters, first in LETTER_ROWS:
        codes.update(zip(letters, range(first, first + len(letters))))
    codes.update({f"KP_{n}": code for n, code in enumerate(KEYPAD_CODES)})
    return codes


EVDEV_CODES = build_evdev_codes()
