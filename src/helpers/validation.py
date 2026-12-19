# helpers/validation.py
from helpers.constants import MAX_PIECES, INITIAL_FILES


def is_valid_placement(char: str, side: str, col: int, row: int) -> bool:
    if not (0 <= col <= 8 and 0 <= row <= 9):
        return False

    if char == "帥":
        return 3 <= col <= 5 and 7 <= row <= 9
    if char == "將":
        return 3 <= col <= 5 and 0 <= row <= 2

    if char == "仕":
        return (col, row) in {(3, 7), (5, 7), (4, 8), (3, 9), (5, 9)}
    if char == "士":
        return (col, row) in {(3, 0), (5, 0), (4, 1), (3, 2), (5, 2)}

    if char == "相":
        return col in (0, 2, 4, 6, 8) and 5 <= row <= 9 and (col + row) % 2 == 1
    if char == "象":
        return col in (0, 2, 4, 6, 8) and 0 <= row <= 4 and (col + row) % 2 == 0

    if char == "兵":
        return col in INITIAL_FILES if row >= 5 else True
    if char == "卒":
        return col in INITIAL_FILES if row <= 4 else True

    return True


def generals_facing(pieces: dict) -> bool:
    red_king = black_king = None
    for (col, row), piece in pieces.items():
        char, side = piece[0], piece[1]
        if char == "帥" and side == "red":
            red_king = (col, row)
        elif char == "將" and side == "black":
            black_king = (col, row)
    if red_king is None or black_king is None:
        return False
    if red_king[0] != black_king[0]:
        return False
    col = red_king[0]
    r1, r2 = sorted((red_king[1], black_king[1]))
    for r in range(r1 + 1, r2):
        if (col, r) in pieces:
            return False
    return True


def validate_pawn_positions(pieces: dict) -> tuple:
    for (col, row), piece in pieces.items():
        char, side = piece[0], piece[1]
        if side == "red" and char == "兵":
            if row >= 5 and col not in INITIAL_FILES:
                return False, f"Peón rojo en ({col}, {row}): no puede estar ahí antes de cruzar el río."
        elif side == "black" and char == "卒":
            if row <= 4 and col not in INITIAL_FILES:
                return False, f"Peón negro en ({col}, {row}): no puede estar ahí antes de cruzar el río."
    return True, ""


def has_both_kings(pieces: dict) -> bool:
    found_red = found_black = False
    for (col, row), piece in pieces.items():
        char, side = piece[0], piece[1]
        if char == "帥" and side == "red":
            found_red = True
        if char == "將" and side == "black":
            found_black = True
    return found_red and found_black


def can_analyze_position(pieces: dict) -> tuple:
    if not pieces:
        return False, "Coloca piezas en el tablero primero."
    if not has_both_kings(pieces):
        return False, "Debes colocar ambos generales."

    counts = {}
    for (col, row), piece in pieces.items():
        char, side = piece[0], piece[1]
        key = (char, side)
        counts[key] = counts.get(key, 0) + 1
        if counts[key] > MAX_PIECES[char]:
            return False, f"Demasiadas piezas de tipo {char}."
        if not is_valid_placement(char, side, col, row):
            return False, f"Posición ilegal para {char}."

    if generals_facing(pieces):
        return False, "Los generales se están mirando directamente."

    valid, error = validate_pawn_positions(pieces)
    if not valid:
        return False, error

    return True, ""