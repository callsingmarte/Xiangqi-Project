# components/xiangqi_board.py
import flet as ft
from services.pikafish_service import PikafishService
from helpers.fen import state_to_fen
from helpers.validation import can_analyze_position
from helpers.move_parser import parse_pikafish_move
from helpers.rendering import render_board, piece_circle
from helpers.constants import SPACING, TRAY_W, TRAY_H, TOP_BAR_H
from components.move_history import MoveHistory
from xiangqi_rules import (
    get_legal_moves,
    is_checkmate,
    is_stalemate,
    is_in_check,
    get_game_status,
)
from helpers.xiangqi_notation import move_notation


def initial_state(pieces_red, pieces_black):
    return {
        "pieces": {},
        "tray": {
            "red": list(pieces_red),
            "black": list(pieces_black),
        },
        "selected": None,
        "cell": 56.0,
        "margin": 45.0,
        "board_w": 8 * 56.0 + 90.0,
        "board_h": 9 * 56.0 + 90.0,
        "moves": [],       # <-- historial de movimientos
        "move_number": 1,  # <-- contador de jugadas
    }


@ft.component
def XiangqiBoard(pieces_red, pieces_black):
    state, set_state = ft.use_state(
        initial_state(pieces_red, pieces_black)
    )
    engine = PikafishService.get_instance()

    analysis_text, set_analysis_text = ft.use_state("")
    analyzing_visible, set_analyzing_visible = ft.use_state(False)
    turn, set_turn = ft.use_state("red")
    mode, set_mode = ft.use_state("setup")
    game_over, set_game_over = ft.use_state(False)

    # ── Setup actions ──────────────────────────────────────────────

    def do_select(source):
        new = dict(state)
        new["selected"] = source
        set_state(new)

    def do_place_setup(col, row):
        if game_over:
            return
        new = {**state, "pieces": dict(state["pieces"]),
               "tray": {"red": list(state["tray"]["red"]), "black": list(state["tray"]["black"])}}
        sel = new["selected"]
        if sel is None:
            return
        if new["pieces"].get((col, row)) is not None:
            return

        if sel[0] == "tray":
            _, side, idx = sel
            if idx < len(new["tray"][side]):
                char, _ = new["tray"][side].pop(idx)
                from helpers.validation import is_valid_placement
                if not is_valid_placement(char, side, col, row):
                    return
                new["pieces"][(col, row)] = (char, side)
        elif sel[0] == "board":
            _, oc, orow = sel
            if (oc, orow) in new["pieces"]:
                ch, side = new["pieces"].pop((oc, orow))
                new["pieces"][(col, row)] = (ch, side)

        new["selected"] = None
        set_state(new)

    def do_return_to_tray(col, row):
        if game_over:
            return
        new = {**state, "pieces": dict(state["pieces"]),
               "tray": {"red": list(state["tray"]["red"]), "black": list(state["tray"]["black"])}}
        if (col, row) in new["pieces"]:
            ch, side = new["pieces"].pop((col, row))
            new["tray"][side].append((ch, side))
        new["selected"] = None
        set_state(new)

    def do_analyze(e):
        if game_over:
            return
        valid, error = can_analyze_position(state["pieces"])
        if not valid:
            set_analysis_text(error)
            return
        set_mode("game")
        set_game_over(False)

    # ── Game actions ───────────────────────────────────────────────

    def _add_move(state, side, char, from_col, from_row, to_col, to_row, captured_char=None):
        """Añade un movimiento al historial y devuelve un nuevo estado."""
        notation = move_notation(char, side, from_col, from_row, to_col, to_row, captured_char)
        moves = list(state["moves"])
        
        if side == "red":
            move_entry = {
                "number": state["move_number"],
                "side": "red",
                "notation": notation,
                "captured": captured_char,
            }
            moves.append(move_entry)
            new_state = {**state, "moves": moves, "move_number": state["move_number"] + 1}
        else:
            # Black move - update last entry if it exists
            if moves and moves[-1]["side"] == "red" and moves[-1]["number"] == state["move_number"]:
                moves[-1]["black"] = {
                    "notation": notation,
                    "captured": captured_char,
                }
            else:
                move_entry = {
                    "number": state["move_number"],
                    "side": "black",
                    "notation": notation,
                    "captured": captured_char,
                }
                moves.append(move_entry)
            new_state = {**state, "moves": moves}
        
        return new_state

    async def do_place_game(col, row):
        if game_over:
            return

        new = {**state, "pieces": dict(state["pieces"])}
        sel = new["selected"]
        if sel is None:
            return
        if sel[0] == "board":
            _, oc, orow = sel
            if (oc, orow) not in new["pieces"]:
                return
        else:
            return

        # Validar
        legal_targets = get_legal_moves(new["pieces"], (oc, orow), turn)
        if (col, row) not in legal_targets:
            set_analysis_text("Movimiento ilegal.")
            return

        # Aplicar movimiento
        ch, side = new["pieces"].pop((oc, orow))
        captured = new["pieces"].pop((col, row), None)
        new["pieces"][(col, row)] = (ch, side)
        new["selected"] = None

        # Registrar en historial
        new = _add_move(new, turn, ch, oc, orow, col, row, captured[0] if captured else None)

        set_state(new)

        opponent = "black" if turn == "red" else "red"

        status = get_game_status(new["pieces"], opponent)
        if status["checkmate"]:
            set_analysis_text(f"¡Jaque mate! Ganan las Rojas.")
            set_game_over(True)
            set_analyzing_visible(False)
            return
        if status["stalemate"]:
            set_analysis_text("¡Tablas por ahogado!")
            set_game_over(True)
            set_analyzing_visible(False)
            return
        if status["in_check"]:
            set_analysis_text("¡Jaque a las Negras!")
        else:
            set_analysis_text("Tu movimiento.")

        ft.context.page.run_task(_pikafish_respond, new, turn, opponent)

    async def _pikafish_respond(pieces_state, player_turn, opponent):
        if game_over:
            return

        set_analyzing_visible(True)
        set_analysis_text("Pikafish está pensando…")
        try:
            fen = state_to_fen(pieces_state["pieces"], opponent)
            response = await engine.best_move(fen)
            if not response:
                set_analysis_text("Pikafish no ha devuelto ningún movimiento.")
                return

            parsed = parse_pikafish_move(response)
            if parsed is None:
                set_analysis_text(f"Movimiento no reconocido: {response}")
                return

            (fc, fr), (tc, tr) = parsed
            new2 = {**pieces_state, "pieces": dict(pieces_state["pieces"])}

            if (fc, fr) not in new2["pieces"]:
                set_analysis_text(f"Error: no existe pieza en origen {(fc, fr)}")
                return

            ch, side = new2["pieces"][(fc, fr)]
            if side != opponent:
                set_analysis_text(f"Error: la pieza pertenece a {side}")
                return

            legal_targets = get_legal_moves(new2["pieces"], (fc, fr), opponent)
            if (tc, tr) not in legal_targets:
                set_analysis_text(f"Movimiento ilegal de Pikafish: {response}")
                return

            captured = new2["pieces"].pop((tc, tr), None)
            new2["pieces"].pop((fc, fr))
            new2["pieces"][(tc, tr)] = (ch, side)

            # Registrar en historial
            new2 = _add_move(new2, opponent, ch, fc, fr, tc, tr, captured[0] if captured else None)

            set_state(new2)

            status = get_game_status(new2["pieces"], player_turn)
            if status["checkmate"]:
                set_analysis_text(f"¡Jaque mate! Ganan las {opponent.capitalize()}.")
                set_game_over(True)
            elif status["stalemate"]:
                set_analysis_text("¡Tablas por ahogado!")
                set_game_over(True)
            elif status["in_check"]:
                set_analysis_text("¡Jaque a ti!")
            else:
                set_analysis_text("Turno tuyo.")

        except Exception as ex:
            set_analysis_text(f"Error: {ex}")
        finally:
            set_analyzing_visible(False)
            set_turn(player_turn)

    def do_reset(e):
        initial = initial_state(pieces_red, pieces_black)
        set_state(initial)
        set_analysis_text("")
        set_turn("red")
        set_mode("setup")
        set_analyzing_visible(False)
        set_game_over(False)

    # ── Board tap handler ──────────────────────────────────────────

    async def handle_board_tap(col, row):
        if analyzing_visible or game_over:
            return
        if mode == "setup":
            if state["selected"] is None:
                if (col, row) in state["pieces"]:
                    do_select(("board", col, row))
            elif state["selected"][0] == "board" and state["selected"][1] == col and state["selected"][2] == row:
                do_return_to_tray(col, row)
            else:
                do_place_setup(col, row)
        else:
            if state["selected"] is None:
                if (col, row) in state["pieces"]:
                    do_select(("board", col, row))
            elif state["selected"][0] == "board" and state["selected"][1] == col and state["selected"][2] == row:
                do_select(None)
            else:
                await do_place_game(col, row)

    # ── Build UI ───────────────────────────────────────────────────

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
        is_sel = (s["selected"] is not None and s["selected"][0] == "board"
                  and s["selected"][1] == col and s["selected"][2] == row)
        return ft.GestureDetector(
            on_tap=lambda e, c=col, r=row: handle_board_tap(c, r),
            left=s["margin"] + col * s["cell"] - 22,
            top=s["margin"] + row * s["cell"] - 22,
            content=piece_circle(char, side, 44, selected=is_sel),
        )

    def make_tray_piece(char, side, idx):
        is_sel = (s["selected"] is not None and s["selected"][0] == "tray"
                  and s["selected"][1] == side and s["selected"][2] == idx)

        def on_tap(e):
            if analyzing_visible or game_over or mode == "game":
                return
            do_select(("tray", side, idx))

        return ft.GestureDetector(on_tap=on_tap, content=piece_circle(char, side, 50, selected=is_sel))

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
                scroll=ft.ScrollMode.AUTO, spacing=6,
                controls=[
                    ft.Text("黑 (Negras)", size=12, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER),
                    ft.Row(wrap=True, controls=[make_tray_piece(c, "black", i) for i, (c, _) in enumerate(black)], spacing=4, run_spacing=4),
                    ft.Divider(height=8, color=ft.Colors.GREY_600),
                    ft.Text("紅 (Rojas)", size=12, color=ft.Colors.RED_300, text_align=ft.TextAlign.CENTER),
                    ft.Row(wrap=True, controls=[make_tray_piece(c, "red", i) for i, (c, _) in enumerate(red)], spacing=4, run_spacing=4),
                ],
            ),
        )

    board_canvas = render_board(s)
    cells = [make_cell(c, r) for r in range(10) for c in range(9)]
    placed = [make_placed_piece(ch, side, c, r) for (c, r), (ch, side) in s["pieces"].items()]

    board_stack = ft.Stack(width=s["board_w"], height=s["board_h"], controls=[board_canvas, *cells, *placed])

    # ── Top bar ────────────────────────────────────────────────────
    if analyzing_visible:
        status_text, status_color = "Pikafish está pensando…", ft.Colors.AMBER_300
    elif mode == "setup":
        if not can_analyze:
            status_text, status_color = "Coloca ambos generales (帥 y 將)", ft.Colors.ORANGE_300
        else:
            status_text, status_color = "Setup — pulsa Analizar para iniciar", ft.Colors.AMBER_300
    elif game_over:
        status_text, status_color = "Partida terminada", ft.Colors.RED_300
    else:
        status_text = f"Partida — Tu turno: {'Rojas' if turn == 'red' else 'Negras'}"
        status_color = ft.Colors.RED_300 if turn == "red" else ft.Colors.GREY_300

    right_controls = [
        ft.Container(
            width=20, height=20,
            content=ft.ProgressRing(stroke_width=2, color=ft.Colors.AMBER_300),
            visible=analyzing_visible,
        )
    ]

    if mode == "setup":
        right_controls.extend([
            ft.SegmentedButton(
                segments=[
                    ft.Segment(value="red", label=ft.Text("Rojo", size=11)),
                    ft.Segment(value="black", label=ft.Text("Negro", size=11)),
                ],
                selected=[turn],
                on_change=lambda e: set_turn(e.control.selected[0]) if e.control.selected else None,
                show_selected_icon=False,
            ),
            ft.Button("Analizar", icon=ft.Icons.ANALYTICS,
                      on_click=do_analyze, disabled=analyzing_visible or not can_analyze),
        ])
    else:
        right_controls.append(ft.IconButton(icon=ft.Icons.REFRESH, tooltip="Reiniciar",
                                            on_click=do_reset, disabled=analyzing_visible))

    top_bar = ft.Row(
        width=s["board_w"], height=TOP_BAR_H,
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        controls=[
            ft.Text(status_text, size=11, weight=ft.FontWeight.BOLD, color=status_color,
                    overflow=ft.TextOverflow.ELLIPSIS, max_lines=1),
            ft.Row(controls=right_controls, spacing=6),
        ],
    )

    analysis_panel = ft.Container(
        width=s["board_w"], padding=8, bgcolor=ft.Colors.GREY_900, border_radius=6,
        content=ft.Text(analysis_text, size=14, color=ft.Colors.AMBER_200),
        visible=bool(analysis_text),
    )

    # ── Historial de movimientos ───────────────────────────────────

    side_controls = [build_tray()]
    if mode == "game":
        side_controls.append(MoveHistory(s["moves"], width=180, height=400))

    return ft.Row(
        expand=True,
        vertical_alignment=ft.CrossAxisAlignment.START,
        spacing=SPACING,
        controls=[
            ft.Column(
                width=s["board_w"],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=SPACING,
                controls=[top_bar, board_stack, analysis_panel],
            ),
            ft.Column(
                width=400,
                spacing=SPACING,
                controls=side_controls,
            ),
        ],
    )