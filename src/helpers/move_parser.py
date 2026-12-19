# helpers/move_parser.py
import re


def parse_pikafish_move(move_str) -> tuple:
    if not isinstance(move_str, str):
        return None

    move_str = move_str.strip().lower()

    m = re.search(r'\bbestmove\s+([a-i][0-9][a-i][0-9])\b', move_str)
    if m:
        move_str = m.group(1)
    else:
        if not re.fullmatch(r'([a-i][0-9][a-i][0-9])', move_str):
            return None
        move_str = move_str

    fc = ord(move_str[0]) - ord('a')
    fr = 9 - int(move_str[1])
    tc = ord(move_str[2]) - ord('a')
    tr = 9 - int(move_str[3])

    return (fc, fr), (tc, tr)