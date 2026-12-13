import flet as ft
import flet.canvas as cv
import asyncio
import re
from typing import Optional
from services.pikafish_service import PikafishService

# ── Piezas ────────────────────────────────────────────────────────────

PIECES_RED = [("俥", "red"), ("傌", "red"), ("相", "red"), ("仕", "red"), ("帥", "red"),
              ("仕", "red"), ("相", "red"), ("傌", "red"), ("俥", "red"),
              ("炮", "red"), ("炮", "red"),
              ("兵", "red"), ("兵", "red"), ("兵", "red"), ("兵", "red"), ("兵", "red")]

PIECES_BLACK = [("車", "black"), ("馬", "black"), ("象", "black"), ("士", "black"), ("將", "black"),
                ("士", "black"), ("象", "black"), ("馬", "black"), ("車", "black"),
                ("砲", "black"), ("砲", "black"),
                ("卒", "black"), ("卒", "black"), ("卒", "black"), ("卒", "black"), ("卒", "black")]

COLS, ROWS = 9, 10
TOP_BAR_H = 44
SPACING = 10
TRAY_W = 500
TRAY_H = 400

# ── Mapeo a FEN ───────────────────────────────────────────────────────

CHAR_TO_FEN = {
    ("帥", "red"): "K",
    ("仕", "red"): "A",
    ("相", "red"): "B",
    ("俥", "red"): "R",
    ("傌", "red"): "N",
    ("炮", "red"): "C",
    ("兵", "red"): "P",

    ("將", "black"): "k",
    ("士", "black"): "a",
    ("象", "black"): "b",
    ("車", "black"): "r",
    ("馬", "black"): "n",
    ("砲", "black"): "c",
    ("卒", "black"): "p",
}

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


def has_both_kings(pieces: dict) -> bool:

    found_red = False
    found_black = False

    for pos, piece_data in pieces.items():

        print(f"DEBUG posición: {pos}")
        print(f"DEBUG pieza: {piece_data!r}")

        if not isinstance(piece_data, (tuple, list)):
            continue

        if len(piece_data) < 2:
            continue

        char, side = piece_data[0], piece_data[1]

        if char == "帥" and side == "red":
            found_red = True

        if char == "將" and side == "black":
            found_black = True

    print("GENERAL ROJO:", found_red)
    print("GENERAL NEGRO:", found_black)

    return found_red and found_black



def can_analyze_position(pieces):

    print("\n========== VALIDACIÓN ==========")

    print("Número de piezas:", len(pieces))

    kings = has_both_kings(pieces)

    print("¿Están ambos generales?:", kings)

    if not pieces:
        return False, "Coloca piezas en el tablero primero."

    if not kings:
        print("ERROR: faltan generales")
        return False, "Debes colocar ambos generales."

    print("GENERales CORRECTOS")

    # Comprobar número de piezas
    max_pieces = {
        "帥": 1, "仕": 2, "相": 2,
        "俥": 2, "傌": 2, "炮": 2, "兵": 5,
        "將": 1, "士": 2, "象": 2,
        "車": 2, "馬": 2, "砲": 2, "卒": 5,
    }

    counts = {}

    for piece in pieces.values():
        char, side = piece[0], piece[1]
        key = (char, side)
        counts[key] = counts.get(key, 0) + 1

        if counts[key] > max_pieces[char]:
            return False, f"Demasiadas piezas de tipo {char}."

        if not is_valid_placement(char, side,
                                  piece[2], piece[3]):
            return False, f"Posición ilegal para {char}."

    if generals_facing(pieces):
        return False, "Los generales se están mirando directamente."

    valid, error = validate_pawn_positions(pieces)

    if not valid:
        return False, error

    return True, ""

# ── Parsear jugada de Pikafish ────────────────────────────────────────
def parse_pikafish_move(move_str):
    if not isinstance(move_str, str):
        return None

    move_str = move_str.strip().lower()

    m = re.search(
        r'\bbestmove\s+([a-i][0-9][a-i][0-9])\b',
        move_str
    )

    if m:
        move_str = m.group(1)
    else:
        m = re.fullmatch(r'([a-i][0-9][a-i][0-9])', move_str)

        if not m:
            return None

    fc = ord(move_str[0]) - ord('a')
    fr = 9 - int(move_str[1])

    tc = ord(move_str[2]) - ord('a')
    tr = 9 - int(move_str[3])

    return (fc, fr), (tc, tr)

# ── UI helpers ────────────────────────────────────────────────────────

def piece_circle(char: str, side: str, size: float = 44, selected: bool = False) -> ft.Container:
    color = "#B71C1C" if side == "red" else "#1A1A1A"
    border_color = "#FFD600" if selected else color
    border_width = 3 if selected else 2
    return ft.Container(
        width=size, height=size,
        border_radius=size // 2,
        bgcolor="#FFF8E7",
        border=ft.Border.all(border_width, border_color),
        alignment=ft.Alignment.CENTER,
        content=ft.Text(char, size=int(size * 0.45), color=color, weight=ft.FontWeight.BOLD),
    )


def validate_pawn_positions(pieces):
    initial_files = {0, 2, 4, 6, 8}

    for (col, row), piece in pieces.items():
        char, side = piece[0], piece[1]

        if side == "red" and char == "兵":
            # Antes de cruzar el río no puede moverse lateralmente.
            if row >= 5 and col not in initial_files:
                return False, (
                    f"Peón rojo en ({col}, {row}): "
                    "no puede estar en esa columna antes de cruzar el río."
                )

        elif side == "black" and char == "卒":
            if row <= 4 and col not in initial_files:
                return False, (
                    f"Peón negro en ({col}, {row}): "
                    "no puede estar en esa columna antes de cruzar el río."
                )

    return True, ""


def is_valid_placement(char, side, col, row):

    if not (0 <= col <= 8 and 0 <= row <= 9):
        return False

    # Generales
    if char == "帥":
        return 3 <= col <= 5 and 7 <= row <= 9

    if char == "將":
        return 3 <= col <= 5 and 0 <= row <= 2

    # Asesores: solamente las cinco casillas diagonales
    if char == "仕":
        return (col, row) in {
            (3, 7), (5, 7),
            (4, 8),
            (3, 9), (5, 9)
        }

    if char == "士":
        return (col, row) in {
            (3, 0), (5, 0),
            (4, 1),
            (3, 2), (5, 2)
        }

    # Elefantes
    if char == "相":
        return (
            col in (0, 2, 4, 6, 8)
            and 5 <= row <= 9
            and (col + row) % 2 == 1
        )

    if char == "象":
        return (
            col in (0, 2, 4, 6, 8)
            and 0 <= row <= 4
            and (col + row) % 2 == 0
        )

    # Peones
    if char == "兵":
        if row >= 5:
            return col in (0, 2, 4, 6, 8)
        return True

    if char == "卒":
        if row <= 4:
            return col in (0, 2, 4, 6, 8)
        return True

    # Carros, caballos y cañones
    return True

def generals_facing(pieces):

    red_king = None
    black_king = None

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

    for row in range(r1 + 1, r2):
        if (col, row) in pieces:
            return False

    return True

def initial_state():
    return {
        "pieces": {},
        "tray": {"red": list(PIECES_RED), "black": list(PIECES_BLACK)},
        "selected": None,
        "cell": 56.0, "margin": 45.0,
        "board_w": (COLS - 1) * 56.0 + 90.0,
        "board_h": (ROWS - 1) * 56.0 + 90.0,
    }


def render_board(s):
    sr = s["cell"] / 56.0
    shapes = []
    shapes.append(cv.Rect(0, 0, s["board_w"], s["board_h"], border_radius=8 * sr,
                          paint=ft.Paint(color="#E6C280", style=ft.PaintingStyle.FILL)))
    shapes.append(cv.Rect(
        s["margin"] - 8 * sr, s["margin"] - 8 * sr,
        (COLS - 1) * s["cell"] + 16 * sr, (ROWS - 1) * s["cell"] + 16 * sr,
        paint=ft.Paint(color="#4E342E", stroke_width=max(1.0, 3 * sr), style=ft.PaintingStyle.STROKE)))
    lp = ft.Paint(color="#4E342E", stroke_width=max(0.8, 1.8 * sr), style=ft.PaintingStyle.STROKE)
    for r in range(ROWS):
        y = s["margin"] + r * s["cell"]
        shapes.append(cv.Line(s["margin"], y, s["margin"] + (COLS - 1) * s["cell"], y, paint=lp))
    for c in range(COLS):
        x = s["margin"] + c * s["cell"]
        if c == 0 or c == COLS - 1:
            shapes.append(cv.Line(x, s["margin"], x, s["margin"] + (ROWS - 1) * s["cell"], paint=lp))
        else:
            shapes.append(cv.Line(x, s["margin"], x, s["margin"] + 4 * s["cell"], paint=lp))
            shapes.append(cv.Line(x, s["margin"] + 5 * s["cell"], x, s["margin"] + 9 * s["cell"], paint=lp))
    xl, xr = s["margin"] + 3 * s["cell"], s["margin"] + 5 * s["cell"]
    shapes.extend([
        cv.Line(xl, s["margin"], xr, s["margin"] + 2 * s["cell"], paint=lp),
        cv.Line(xr, s["margin"], xl, s["margin"] + 2 * s["cell"], paint=lp),
        cv.Line(xl, s["margin"] + 7 * s["cell"], xr, s["margin"] + 9 * s["cell"], paint=lp),
        cv.Line(xr, s["margin"] + 7 * s["cell"], xl, s["margin"] + 9 * s["cell"], paint=lp),
    ])
    ry = s["margin"] + 4.5 * s["cell"]
    rs = ft.TextStyle(size=max(8, 24 * sr), weight=ft.FontWeight.BOLD, color="#5D4037")
    shapes.extend([
        cv.Text(s["margin"] + 2 * s["cell"], ry, value="楚 河", style=rs, alignment=ft.Alignment.CENTER),
        cv.Text(s["margin"] + 6 * s["cell"], ry, value="漢 界", style=rs, alignment=ft.Alignment.CENTER),
    ])
    return cv.Canvas(width=s["board_w"], height=s["board_h"], shapes=shapes)


# ── Componente principal ──────────────────────────────────────────────

@ft.component
def XiangqiBoard():
    state, set_state = ft.use_state(initial_state())
    engine = PikafishService.get_instance()

    analysis_text, set_analysis_text = ft.use_state("")
    analyzing_visible, set_analyzing_visible = ft.use_state(False)
    turn, set_turn = ft.use_state("red")
    mode, set_mode = ft.use_state("setup")  # "setup" | "game"

    # ── Setup: seleccionar pieza ─────────────────────────────────────

    def do_select(source):
        new = dict(state)
        new["selected"] = source
        set_state(new)

    # ── Setup: colocar/mover pieza ───────────────────────────────────

    def do_place_setup(col, row):
        new = dict(state)
        new["pieces"] = dict(new["pieces"])
        new["tray"] = {"red": list(new["tray"]["red"]), "black": list(new["tray"]["black"])}
        sel = new["selected"]
        if sel is None:
            return
        if new["pieces"].get((col, row)) is not None:
            return

        if sel[0] == "tray":
            _, side, idx = sel
            if idx < len(new["tray"][side]):
                char, _ = new["tray"][side][idx]
                if not is_valid_placement(char, side, col, row):
                    return
                char, _ = new["tray"][side].pop(idx)
                new["pieces"][(col, row)] = (char, side, col, row)
        elif sel[0] == "board":
            _, oc, orow = sel
            if (oc, orow) in new["pieces"]:
                ch, side, _, _ = new["pieces"].pop((oc, orow))
                new["pieces"][(col, row)] = (ch, side, col, row)

        new["selected"] = None
        set_state(new)

    # ── Setup: devolver pieza a bandeja ──────────────────────────────

    def do_return_to_tray(col, row):
        new = dict(state)
        new["pieces"] = dict(new["pieces"])
        new["tray"] = {"red": list(new["tray"]["red"]), "black": list(new["tray"]["black"])}
        if (col, row) in new["pieces"]:
            ch, side, _, _ = new["pieces"].pop((col, row))
            new["tray"][side].append((ch, side))
        new["selected"] = None
        set_state(new)

    # ── Analizar → inicia partida ────────────────────────────────────

    def do_analyze(e):

        print("PIEZAS DEL TABLERO:")
        for pos, piece in state["pieces"].items():
            print(pos, repr(piece))

        print("¿TIENE AMBOS GENERALES?:", has_both_kings(state["pieces"]))

        can_proceed, error_msg = can_analyze_position(state["pieces"])

        if not can_proceed:
            set_analysis_text(error_msg)
            return

        set_mode("game")
        
    # ── Game: mover pieza → Pikafish responde ────────────────────────

    async def do_place_game(col, row):
        new = dict(state)
        new["pieces"] = dict(new["pieces"])
        sel = new["selected"]
        if sel is None:
            return
        if new["pieces"].get((col, row)) is not None:
            return

        if sel[0] == "board":
            _, oc, orow = sel
            if (oc, orow) in new["pieces"]:
                ch, side, _, _ = new["pieces"].pop((oc, orow))
                new["pieces"][(col, row)] = (ch, side, col, row)
        else:
            return

        new["selected"] = None

        # ── 1. Mostrar jugada del jugador ──
        set_state(new)
        # Handler termina aquí → Flet auto-update → la pieza del jugador se ve mover

        # ── 2. Lanzar Pikafish como task SEPARADO ──
        player_turn = turn
        opponent = "black" if player_turn == "red" else "red"
        ft.context.page.run_task(_pikafish_respond, new, player_turn, opponent)


    async def _pikafish_respond(pieces_state, player_turn, opponent):
        set_analyzing_visible(True)
        set_analysis_text("Pikafish está pensando…")

        try:
            fen = state_to_fen(pieces_state["pieces"], opponent)
            print("FEN enviado a Pikafish:", fen)
            for pos, piece in sorted(pieces_state["pieces"].items()):
                print("PIEZA:", pos, piece)

            response = await engine.best_move(fen)
            print("Respuesta original Pikafish:", repr(response))
            print("PIEZAS:", pieces_state["pieces"])

            if not response:
                set_analysis_text("Pikafish no ha devuelto ningún movimiento.")
                return

            parsed = parse_pikafish_move(response)

            if parsed is None:
                set_analysis_text(f"Movimiento no reconocido: {response}")
                return

            (fc, fr), (tc, tr) = parsed

            print("ORIGEN EXISTE:", (fc, fr) in pieces_state["pieces"])
            print(f"Origen: {(fc, fr)} Destino: {(tc, tr)}")

            new2 = dict(pieces_state)
            new2["pieces"] = dict(pieces_state["pieces"])

            if (fc, fr) not in new2["pieces"]:
                set_analysis_text(
                    f"Error: no existe pieza en origen {(fc, fr)}"
                )
                return

            ch, side, _, _ = new2["pieces"][(fc, fr)]

            if side != opponent:
                set_analysis_text(
                    f"Error: la pieza de origen pertenece a {side}, no a {opponent}"
                )
                return

            destination = new2["pieces"].get((tc, tr))

            if destination is not None:
                if destination[1] == opponent:
                    set_analysis_text("Movimiento ilegal: destino ocupado por pieza propia.")
                    return

                print("Pikafish captura:", destination)

            new2["pieces"].pop((fc, fr))
            new2["pieces"].pop((tc, tr), None)

            new2["pieces"][(tc, tr)] = (ch, side, tc, tr)

            set_state(new2)
            set_analysis_text(f"Tu jugada → Pikafish: {response}")

        except Exception as ex:
            print("Error Pikafish:", repr(ex))
            set_analysis_text(f"Error: {ex}")

        finally:
            set_analyzing_visible(False)
            set_turn(player_turn)
    # ── Reiniciar (vuelve a setup) ───────────────────────────────────

    def do_reset(e):
        set_state(initial_state())
        set_analysis_text("")
        set_turn("red")
        set_mode("setup")
        set_analyzing_visible(False)

    # ── Lógica de tap según modo ─────────────────────────────────────

    async def handle_board_tap(col, row):
        if analyzing_visible:
            return
        if mode == "setup":
            if s["selected"] is None:
                if (col, row) in s["pieces"]:
                    do_select(("board", col, row))
            elif s["selected"][0] == "board" and s["selected"][1] == col and s["selected"][2] == row:
                do_return_to_tray(col, row)
            else:
                do_place_setup(col, row)
        else:  # game
            if s["selected"] is None:
                if (col, row) in s["pieces"]:
                    do_select(("board", col, row))
            elif s["selected"][0] == "board" and s["selected"][1] == col and s["selected"][2] == row:
                do_select(None)
            else:
                await do_place_game(col, row)

    # ── Construir UI ───────────────────────────────────────────────
    s = state
    can_analyze, _ = can_analyze_position(s["pieces"])

    def make_cell(col, row):
        return ft.GestureDetector(
            on_tap=lambda e, c=col, r=row: handle_board_tap(c, r),
            left=s["margin"] + col * s["cell"] - s["cell"] / 2,
            top=s["margin"] + row * s["cell"] - s["cell"] / 2,
            width=s["cell"], height=s["cell"],
            content=ft.Container(width=s["cell"], height=s["cell"], bgcolor="transparent"),
        )

    def make_placed_piece(char, side, col, row):
        sel = s["selected"]
        is_sel = (sel is not None and sel[0] == "board" and sel[1] == col and sel[2] == row)
        return ft.GestureDetector(
            on_tap=lambda e, c=col, r=row: handle_board_tap(c, r),
            left=s["margin"] + col * s["cell"] - 22,
            top=s["margin"] + row * s["cell"] - 22,
            content=piece_circle(char, side, 44, selected=is_sel),
        )

    def make_tray_piece(char, side, idx):
        sel = s["selected"]
        is_sel = (sel is not None and sel[0] == "tray" and sel[1] == side and sel[2] == idx)

        def on_tap(e, c=char, sd=side, i=idx):
            if analyzing_visible or mode == "game":
                return
            do_select(("tray", sd, i))

        return ft.GestureDetector(
            on_tap=on_tap,
            content=piece_circle(char, side, 50, selected=is_sel),
        )

    def build_tray():
        black = s["tray"]["black"]
        red = s["tray"]["red"]
        return ft.Container(
            width=TRAY_W, height=TRAY_H,
            padding=ft.Padding.symmetric(vertical=10, horizontal=10),
            bgcolor=ft.Colors.GREY_800,
            border_radius=8,
            visible=(mode == "setup"),
            content=ft.Column(
                scroll=ft.ScrollMode.AUTO,
                spacing=6,
                controls=[
                    ft.Text("黑 (Negras)", size=12, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER),
                    ft.Row(
                        wrap=True,
                        controls=[make_tray_piece(c, "black", i) for i, (c, _) in enumerate(black)],
                        spacing=4, run_spacing=4,
                    ),
                    ft.Divider(height=8, color=ft.Colors.GREY_600),
                    ft.Text("紅 (Rojas)", size=12, color=ft.Colors.RED_300, text_align=ft.TextAlign.CENTER),
                    ft.Row(
                        wrap=True,
                        controls=[make_tray_piece(c, "red", i) for i, (c, _) in enumerate(red)],
                        spacing=4, run_spacing=4,
                    ),
                ],
            ),
        )

    board_canvas = render_board(s)
    cells = [make_cell(c, r) for r in range(ROWS) for c in range(COLS)]
    placed = [
        make_placed_piece(ch, side, c, r)
        for (c, r), (ch, side, _, _) in s["pieces"].items()
    ]

    board_stack = ft.Stack(
        width=s["board_w"], height=s["board_h"],
        controls=[board_canvas, *cells, *placed],
    )

    # ── Top bar ─────────────────────────────────────────────────────
    if analyzing_visible:
        status_text = "Pikafish está pensando…"
        status_color = ft.Colors.AMBER_300
    elif mode == "setup":
        if not can_analyze:
            status_text = "Coloca ambos generales (帥 y 將)"
            status_color = ft.Colors.ORANGE_300
        else:
            status_text = "Setup — pulsa Analizar para iniciar"
            status_color = ft.Colors.AMBER_300
    else:
        status_text = f"Partida — Tu turno: {'Rojas' if turn == 'red' else 'Negras'}"
        status_color = ft.Colors.RED_300 if turn == "red" else ft.Colors.GREY_300

    # ── Botones según modo ───────────────────────────────────────────
    right_controls = [
        ft.Container(
            width=20, height=20,
            content=ft.ProgressRing(stroke_width=2, color=ft.Colors.AMBER_300),
            visible=analyzing_visible,
        ),
    ]

    if mode == "setup":
        right_controls.append(ft.SegmentedButton(
            segments=[
                ft.Segment(label=ft.Text("Rojo", size=11), value="red"),
                ft.Segment(label=ft.Text("Negro", size=11), value="black"),
            ],
            selected=[turn],
            on_change=lambda e: set_turn(e.control.selected[0]) if e.control.selected else None,
            show_selected_icon=False,
        ))
        right_controls.append(ft.Button(
            "Analizar", icon=ft.Icons.ANALYTICS,
            on_click=do_analyze,
            disabled=analyzing_visible or not can_analyze,
        ))
    else:
        right_controls.append(ft.IconButton(
            icon=ft.Icons.REFRESH,
            tooltip="Reiniciar",
            on_click=do_reset,
            disabled=analyzing_visible,
        ))

    top_bar = ft.Row(
        width=s["board_w"], height=TOP_BAR_H,
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        controls=[
            ft.Text(status_text, size=11, weight=ft.FontWeight.BOLD,
                    color=status_color, overflow=ft.TextOverflow.ELLIPSIS, max_lines=1),
            ft.Row(controls=right_controls, spacing=6),
        ],
    )

    # ── Panel de análisis ───────────────────────────────────────────
    analysis_panel = ft.Container(
        width=s["board_w"],
        padding=8,
        bgcolor=ft.Colors.GREY_900,
        border_radius=6,
        content=ft.Text(analysis_text, size=14, color=ft.Colors.AMBER_200),
        visible=bool(analysis_text),
    )

    # ── Layout raíz ─────────────────────────────────────────────────
    return ft.Row(
        expand=True,
        vertical_alignment=ft.CrossAxisAlignment.START,
        spacing=SPACING,
        controls=[
            ft.Column(
                width=s["board_w"],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=SPACING,
                controls=[
                    top_bar,
                    board_stack,
                    analysis_panel,
                ],
            ),
            build_tray(),
        ],
    )   