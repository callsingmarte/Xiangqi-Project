"""
Motor de reglas de Xiangqi (Ajedrez Chino).

Reglas implementadas:
- Movimiento de cada pieza segun su tipo (K, A, B, H, R, C, P).
- Restriccion del palacio para General y Guardia.
- Restriccion del rio para Elefante.
- Bloqueo de "ojo del elefante" y "pata del caballo".
- Movimiento y captura del Canon (salto sobre una plataforma).
- Avance del Soldado y movimiento lateral tras cruzar el rio.
- Regla de los "generales enfrentados" (flying general).
- Deteccion de jaque.
- Filtrado de movimientos legales (no pueden dejar al propio general en jaque).
- Deteccion de jaque mate y ahogado.

IMPORTANTE:
- En esta implementación, el ahogado (stalemate) es DERROTA
  para el bando que está siendo ahogado.
"""

# ---------------------------------------------------------
# Constantes del tablero
# ---------------------------------------------------------
COLS = 9
ROWS = 10

# Limites del palacio (col_min, row_min, col_max, row_max)
RED_PALACE = (3, 7, 5, 9)
BLACK_PALACE = (3, 0, 5, 2)

# Direcciones base
ORTHOGONAL = ((0, 1), (0, -1), (1, 0), (-1, 0))
DIAGONAL = ((1, 1), (1, -1), (-1, 1), (-1, -1))


# ---------------------------------------------------------
# Mapa de tipos de pieza
# ---------------------------------------------------------
_PIECE_TYPE_MAP = {
    "將": "K", "帥": "K",  # General
    "士": "A", "仕": "A",  # Guardia (Advisor)
    "象": "B", "相": "B",  # Elefante (Bishop)
    "馬": "H", "傌": "H",  # Caballo (Horse)
    "車": "R", "俥": "R",  # Carro (Rook)
    "砲": "C", "炮": "C",  # Canon (Cannon)
    "卒": "P", "兵": "P",  # Soldado (Pawn)
}


# ---------------------------------------------------------
# Posición inicial centralizada
# ---------------------------------------------------------
def initial_pieces():
    """
    Devuelve el diccionario de piezas en la posición inicial del Xiangqi.
    Formato:
        (col, row): (caracter, side)
    """
    return {
        # Bando Negro (arriba)
        (0, 0): ("車", "black"),
        (1, 0): ("馬", "black"),
        (2, 0): ("象", "black"),
        (3, 0): ("士", "black"),
        (4, 0): ("將", "black"),
        (5, 0): ("士", "black"),
        (6, 0): ("象", "black"),
        (7, 0): ("馬", "black"),
        (8, 0): ("車", "black"),
        (1, 2): ("砲", "black"),
        (7, 2): ("砲", "black"),
        (0, 3): ("卒", "black"),
        (2, 3): ("卒", "black"),
        (4, 3): ("卒", "black"),
        (6, 3): ("卒", "black"),
        (8, 3): ("卒", "black"),

        # Bando Rojo (abajo)
        (0, 9): ("俥", "red"),
        (1, 9): ("傌", "red"),
        (2, 9): ("相", "red"),
        (3, 9): ("仕", "red"),
        (4, 9): ("帥", "red"),
        (5, 9): ("仕", "red"),
        (6, 9): ("相", "red"),
        (7, 9): ("傌", "red"),
        (8, 9): ("俥", "red"),
        (1, 7): ("炮", "red"),
        (7, 7): ("炮", "red"),
        (0, 6): ("兵", "red"),
        (2, 6): ("兵", "red"),
        (4, 6): ("兵", "red"),
        (6, 6): ("兵", "red"),
        (8, 6): ("兵", "red"),
    }


# ---------------------------------------------------------
# Utilidades
# ---------------------------------------------------------
def in_bounds(c, r):
    """Esta casilla dentro del tablero?"""
    return 0 <= c < COLS and 0 <= r < ROWS


def in_palace(c, r, side):
    """Esta casilla dentro del palacio de `side`?"""
    if side == "red":
        p = RED_PALACE
    else:
        p = BLACK_PALACE
    return p[0] <= c <= p[2] and p[1] <= r <= p[3]


def crossed_river(r, side):
    """La fila `r` esta en territorio enemigo para `side`?"""
    if side == "red":
        return r <= 4  # Rojo avanza hacia arriba (filas bajas)
    else:
        return r >= 5  # Negro avanza hacia abajo (filas altas)


def piece_type(char):
    """Devuelve el tipo canonico de la pieza a partir de su caracter chino."""
    return _PIECE_TYPE_MAP.get(char)


def find_general(pieces, side):
    """Devuelve la posicion del general de `side`, o None."""
    for pos, (char, s) in pieces.items():
        if s == side and piece_type(char) == "K":
            return pos
    return None


# ---------------------------------------------------------
# Movimientos pseudo-legales (sin considerar jaque propio)
# ---------------------------------------------------------
def _pseudo_moves_king(pieces, c, r, side):
    moves = []
    for dc, dr in ORTHOGONAL:
        nc, nr = c + dc, r + dr
        if in_palace(nc, nr, side):
            if (nc, nr) not in pieces or pieces[(nc, nr)][1] != side:
                moves.append((nc, nr))
    return moves


def _pseudo_moves_advisor(pieces, c, r, side):
    moves = []
    for dc, dr in DIAGONAL:
        nc, nr = c + dc, r + dr
        if in_palace(nc, nr, side):
            if (nc, nr) not in pieces or pieces[(nc, nr)][1] != side:
                moves.append((nc, nr))
    return moves


def _pseudo_moves_bishop(pieces, c, r, side):
    moves = []
    for dc, dr in DIAGONAL:
        ec, er = c + dc, r + dr  # ojo del elefante
        nc, nr = c + 2 * dc, r + 2 * dr
        if not in_bounds(nc, nr):
            continue

        # No puede cruzar el rio
        if side == "red" and nr < 5:
            continue
        if side == "black" and nr > 4:
            continue

        # Ojo bloqueado
        if (ec, er) in pieces:
            continue

        if (nc, nr) not in pieces or pieces[(nc, nr)][1] != side:
            moves.append((nc, nr))
    return moves


def _pseudo_moves_knight(pieces, c, r, side):
    moves = []
    for dc1, dr1 in ORTHOGONAL:
        leg_c, leg_r = c + dc1, r + dr1  # pata del caballo

        if (leg_c, leg_r) in pieces:
            continue

        if dc1 == 0:  # pata vertical -> dos destinos diagonales
            for dc2 in (-1, 1):
                nc, nr = leg_c + dc2, leg_r + dr1
                if in_bounds(nc, nr):
                    if (nc, nr) not in pieces or pieces[(nc, nr)][1] != side:
                        moves.append((nc, nr))
        else:  # pata horizontal -> dos destinos diagonales
            for dr2 in (-1, 1):
                nc, nr = leg_c + dc1, leg_r + dr2
                if in_bounds(nc, nr):
                    if (nc, nr) not in pieces or pieces[(nc, nr)][1] != side:
                        moves.append((nc, nr))
    return moves


def _pseudo_moves_rook(pieces, c, r, side):
    moves = []
    for dc, dr in ORTHOGONAL:
        nc, nr = c + dc, r + dr
        while in_bounds(nc, nr):
            if (nc, nr) in pieces:
                if pieces[(nc, nr)][1] != side:
                    moves.append((nc, nr))
                break
            moves.append((nc, nr))
            nc += dc
            nr += dr
    return moves


def _pseudo_moves_cannon(pieces, c, r, side):
    moves = []
    for dc, dr in ORTHOGONAL:
        nc, nr = c + dc, r + dr
        jumped = False

        while in_bounds(nc, nr):
            if not jumped:
                if (nc, nr) in pieces:
                    jumped = True
                else:
                    moves.append((nc, nr))
            else:
                if (nc, nr) in pieces:
                    if pieces[(nc, nr)][1] != side:
                        moves.append((nc, nr))
                    break

            nc += dc
            nr += dr
    return moves


def _pseudo_moves_pawn(pieces, c, r, side):
    moves = []

    if side == "red":
        forward = (c, r - 1)
    else:
        forward = (c, r + 1)

    if in_bounds(*forward):
        if forward not in pieces or pieces[forward][1] != side:
            moves.append(forward)

    # Tras cruzar el rio, puede moverse lateralmente
    if crossed_river(r, side):
        for dc in (-1, 1):
            side_pos = (c + dc, r)
            if in_bounds(*side_pos):
                if side_pos not in pieces or pieces[side_pos][1] != side:
                    moves.append(side_pos)

    return moves


def get_pseudo_legal_moves(pieces, pos, side):
    """Movimientos que respeta la pieza, sin validar jaque propio."""
    if pos not in pieces:
        return []

    char, s = pieces[pos]
    if s != side:
        return []

    c, r = pos
    t = piece_type(char)

    if t == "K":
        return _pseudo_moves_king(pieces, c, r, side)
    if t == "A":
        return _pseudo_moves_advisor(pieces, c, r, side)
    if t == "B":
        return _pseudo_moves_bishop(pieces, c, r, side)
    if t == "H":
        return _pseudo_moves_knight(pieces, c, r, side)
    if t == "R":
        return _pseudo_moves_rook(pieces, c, r, side)
    if t == "C":
        return _pseudo_moves_cannon(pieces, c, r, side)
    if t == "P":
        return _pseudo_moves_pawn(pieces, c, r, side)

    return []


# ---------------------------------------------------------
# Regla de los generales enfrentados (flying general)
# ---------------------------------------------------------
def flying_general_violation(pieces):
    """Los dos generales estan en la misma columna sin piezas entre ellos?"""
    red_g = find_general(pieces, "red")
    black_g = find_general(pieces, "black")

    if red_g is None or black_g is None:
        return False

    if red_g[0] != black_g[0]:
        return False

    c = red_g[0]
    min_r = min(red_g[1], black_g[1])
    max_r = max(red_g[1], black_g[1])

    for r in range(min_r + 1, max_r):
        if (c, r) in pieces:
            return False

    return True


# ---------------------------------------------------------
# Deteccion de jaque (SOLO ATAQUES DIRECTOS)
# ---------------------------------------------------------
def is_in_check(pieces, side):
    """
    El general de `side` esta siendo atacado DIRECTAMENTE por piezas enemigas?

    NOTA: El flying general NO se considera jaque aqui. Es una restriccion
    de validez de posicion que se filtra en get_legal_moves.
    """
    gen_pos = find_general(pieces, side)
    if gen_pos is None:
        return True  # general capturado (situacion teorica)

    enemy = "black" if side == "red" else "red"

    for pos, (char, s) in pieces.items():
        if s == enemy:
            if gen_pos in get_pseudo_legal_moves(pieces, pos, enemy):
                return True

    return False


# ---------------------------------------------------------
# Aplicar movimiento (inmutable)
# ---------------------------------------------------------
def apply_move(pieces, from_pos, to_pos):
    """Devuelve un nuevo diccionario de piezas tras el movimiento."""
    new_pieces = dict(pieces)
    moving = new_pieces.pop(from_pos)
    new_pieces.pop(to_pos, None)
    new_pieces[to_pos] = moving
    return new_pieces


# ---------------------------------------------------------
# Movimientos legales (filtra jaque Y flying general)
# ---------------------------------------------------------
def get_legal_moves(pieces, pos, side):
    """Movimientos legales desde `pos` para `side`."""
    pseudo = get_pseudo_legal_moves(pieces, pos, side)
    legal = []

    for target in pseudo:
        new_pieces = apply_move(pieces, pos, target)

        # Un movimiento es ilegal si:
        # 1. Deja al propio general en jaque (ataque directo)
        if is_in_check(new_pieces, side):
            continue

        # 2. Provoca violacion del flying general
        if flying_general_violation(new_pieces):
            continue

        legal.append(target)

    return legal


def get_all_legal_moves(pieces, side):
    """Lista de todos los movimientos legales de `side`: [(from, to), ...]."""
    result = []

    for pos, (char, s) in pieces.items():
        if s == side:
            for target in get_legal_moves(pieces, pos, side):
                result.append((pos, target))

    return result


# ---------------------------------------------------------
# Jaque mate y ahogado
# ---------------------------------------------------------
def is_checkmate(pieces, side):
    """`side` esta en jaque mate si esta en jaque y no tiene movimientos legales."""
    return is_in_check(pieces, side) and len(get_all_legal_moves(pieces, side)) == 0


def is_stalemate(pieces, side):
    """
    `side` esta ahogado si NO esta en jaque pero no tiene movimientos legales.

    En esta implementación, el ahogado se interpreta como derrota para `side`.
    """
    return not is_in_check(pieces, side) and len(get_all_legal_moves(pieces, side)) == 0


# ---------------------------------------------------------
# Informacion de estado para la UI
# ---------------------------------------------------------
def get_game_status(pieces, side_to_move):
    """
    Devuelve un dict con:
        - in_check: bool
        - checkmate: bool
        - stalemate: bool (ahogado)
        - game_over: bool
        - legal_moves_count: int
        - legal_moves_from: dict {pos: [targets]}  (para mostrar pistas)
        - winner: "red" | "black" | None
        - result: "red" | "black" | None

    IMPORTANTE:
        En esta implementación, el ahogado (stalemate) es DERROTA
        para el bando que está siendo ahogado (`side_to_move`).
    """
    in_check = is_in_check(pieces, side_to_move)

    legal_moves_from = {}
    legal_moves_count = 0

    # Una sola pasada para calcular movimientos legales y agruparlos.
    for pos, (char, s) in pieces.items():
        if s != side_to_move:
            continue

        targets = get_legal_moves(pieces, pos, side_to_move)
        if targets:
            legal_moves_from[pos] = targets
            legal_moves_count += len(targets)

    checkmate = in_check and legal_moves_count == 0
    stalemate = (not in_check) and legal_moves_count == 0
    game_over = checkmate or stalemate

    winner = None
    result = None

    if game_over:
        # Tanto en jaque mate como en ahogado,
        # pierde el bando al que le toca mover.
        winner = "black" if side_to_move == "red" else "red"
        result = winner

    return {
        "in_check": in_check,
        "checkmate": checkmate,
        "stalemate": stalemate,
        "game_over": game_over,
        "legal_moves_count": legal_moves_count,
        "legal_moves_from": legal_moves_from,
        "winner": winner,
        "result": result,
    }