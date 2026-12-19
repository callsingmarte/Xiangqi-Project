from helpers.constants import COLS, ROWS, CHAR_TO_FEN

def state_to_fen(pieces: dict, turn: str = "red") -> str:
    rows = []

    for row in range(ROWS):
        row_str = ""
        empty = 0

        for col in range(COLS):
            if (col, row) in pieces:
                if empty:
                    row_str += str(empty)
                    empty = 0

                ch, side = pieces[(col, row)][0], pieces[(col, row)][1]
                row_str += CHAR_TO_FEN[(ch, side)]
            else:
                empty += 1

        if empty:
            row_str += str(empty)

        rows.append(row_str)

    side = "w" if turn == "red" else "b"

    return "/".join(rows) + f" {side} - - 0 1"
