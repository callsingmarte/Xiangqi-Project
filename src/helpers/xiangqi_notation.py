# helpers/xiangqi_notation.py

# Mapeo de columnas: nuestro col 0-8 -> número de columna en notación
# Red: columna 1 = derecha, columna 9 = izquierda
# Black: columna 1 = derecha, columna 9 = izquierda
# En nuestro tablero (0,0) = top-left:
#   Red right = col 8 -> Red col 1
#   Red left  = col 0 -> Red col 9
#   Black right = col 0 -> Black col 1
#   Black left = col 8 -> Black col 9

RED_NUMERALS = ["", "一", "二", "三", "四", "五", "六", "七", "八", "九"]
BLACK_NUMERALS = ["", "1", "2", "3", "4", "5", "6", "7", "8", "9"]

# Caracteres canónicos por tipo y bando
PIECE_CHARS = {
    ("K", "red"): "帥",
    ("K", "black"): "將",
    ("A", "red"): "仕",
    ("A", "black"): "士",
    ("B", "red"): "相",
    ("B", "black"): "象",
    ("H", "red"): "傌",
    ("H", "black"): "馬",
    ("R", "red"): "俥",
    ("R", "black"): "車",
    ("C", "red"): "炮",
    ("C", "black"): "炮",
    ("P", "red"): "兵",
    ("P", "black"): "卒",
}


def col_number(col, side):
    """Convierte col (0-8) al número de columna en notación del lado."""
    if side == "red":
        return 9 - col  # col 8 -> 1, col 0 -> 9
    else:
        return col + 1  # col 0 -> 1, col 8 -> 9


def col_display(col, side, side_label):
    """Columna para mostrar: rojo usa 一-九, negro usa 1-9."""
    num = col_number(col, side)
    if side_label == "red":
        return RED_NUMERALS[num]
    else:
        return BLACK_NUMERALS[num]


def piece_char(char, side):
    """Carácter canónico para la notación."""
    return PIECE_CHARS.get((piece_type(char), side), char)


def piece_type(char):
    mapping = {
        "將": "K", "帥": "K",
        "士": "A", "仕": "A",
        "象": "B", "相": "B",
        "馬": "H", "傌": "H",
        "車": "R", "俥": "R",
        "砲": "C", "炮": "C",
        "卒": "P", "兵": "P",
    }
    return mapping.get(char)


def move_notation(char, side, from_col, from_row, to_col, to_row, captured_char=None):
    """
    Genera notación Xiangqi para un movimiento.
    
    Formato: [columna][pieza][dirección][destino]
    Ejemplos: 俥二平五, 炮八平六, 兵三進一, 馬二進三
    
    Si hay ambigüedad (dos piezas iguales pueden mover al mismo sitio),
    se incluye la columna de origen para desambiguar.
    """
    pchar = piece_char(char, side)
    from_num = col_number(from_col, side)
    to_num = col_number(to_col, side)
    row_diff = to_row - from_row

    # Determinar dirección
    if side == "red":
        # Red avanza hacia filas menores (arriba)
        if row_diff < 0:
            direction = "進"
            steps = abs(row_diff)
        elif row_diff > 0:
            direction = "退"
            steps = abs(row_diff)
        else:
            direction = "平"
            steps = 0
    else:
        # Black avanza hacia filas mayores (abajo)
        if row_diff > 0:
            direction = "進"
            steps = abs(row_diff)
        elif row_diff < 0:
            direction = "退"
            steps = abs(row_diff)
        else:
            direction = "平"
            steps = 0

    # Construir notación
    from_col_display = col_display(from_col, side, side)
    to_col_display = col_display(to_col, side, side)

    if direction == "平":
        # Movimiento horizontal: pieza + columna_origen + 平 + columna_destino
        notation = f"{pchar}{from_col_display}{direction}{to_col_display}"
    elif side in ("red", "black") and piece_type(char) in ("R", "C", "H", "A", "K", "B"):
        # Piezas con pasos: pieza + columna_origen + dirección + pasos
        notation = f"{pchar}{from_col_display}{direction}{steps}"
    else:
        # Peones: pieza + dirección (sin pasos, ya que siempre es 1)
        notation = f"{pchar}{from_col_display}{direction}"

    # Captura
    if captured_char:
        notation += f"×{piece_char(captured_char, 'black' if side == 'red' else 'red')}"

    return notation


def move_notation_simple(char, side, from_col, from_row, to_col, to_row):
    """Versión simplificada: solo dirección y destino, sin desambiguación."""
    pchar = piece_char(char, side)
    to_col_display = col_display(to_col, side, side)
    row_diff = to_row - from_row

    if side == "red":
        if row_diff < 0:
            direction = "進"
        elif row_diff > 0:
            direction = "退"
        else:
            direction = "平"
    else:
        if row_diff > 0:
            direction = "進"
        elif row_diff < 0:
            direction = "退"
        else:
            direction = "平"

    if direction == "平":
        notation = f"{pchar}{direction}{to_col_display}"
    elif piece_type(char) in ("R", "C", "H", "A", "K", "B"):
        steps = abs(row_diff)
        notation = f"{pchar}{direction}{steps}"
    else:
        notation = f"{pchar}{direction}"

    return notation