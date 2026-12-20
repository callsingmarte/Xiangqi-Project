import sys
import os

# ---------------------------------------------------------
# Ajuste de sys.path para importar xiangqi_rules desde el
# directorio padre (src/).
# ---------------------------------------------------------
_CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_CURRENT_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import flet as ft
import flet.canvas as cv
import asyncio

# Importar las reglas desde el motor
from xiangqi_rules import (
    get_legal_moves,
    get_game_status,
    apply_move,
    piece_type,
    initial_pieces,
)

MOVE_ANIMATION_MS = 200
MOVE_ANIMATION_STEPS = 38

# ---------------------------------------------------------
# Estado global simple por página
# ---------------------------------------------------------
_GAME_STATES = {}


def _use_state_compat(initial):
    """
    Compatibilidad básica para ft.use_state.
    """
    st = ft.use_state(initial)

    if isinstance(st, (tuple, list)) and len(st) == 2:
        return st[0], st[1]

    def setter(value):
        if hasattr(st, "set"):
            st.set(value)
        else:
            st.value = value

    return st.value, setter


def _get_initial_pieces():
    return initial_pieces()


def _get_game_state(page):
    key = id(page)

    state = _GAME_STATES.get(key)

    if state is None:
        pieces = _get_initial_pieces()

        state = {
            "pieces": pieces,
            "selected": None,
            "turn": "red",
            "tick": 0,
            "animating": False,
            "moving": None,
            "game_over": False,
            "game_over_message": None,
            "last_move": None,
            "status": get_game_status(pieces, "red"),
        }
        _GAME_STATES[key] = state

    else:
        # Compatibilidad con estados antiguos.
        if "last_move" not in state:
            state["last_move"] = None

        status = state.get("status")
        if status is None or "legal_moves_from" not in status or "winner" not in status:
            state["status"] = get_game_status(state["pieces"], state["turn"])

    return state


def _reset_game_state(state):
    """Reinicia el estado de juego mutando el diccionario existente."""
    pieces = _get_initial_pieces()

    state.clear()
    state.update({
        "pieces": pieces,
        "selected": None,
        "turn": "red",
        "tick": 0,
        "animating": False,
        "moving": None,
        "game_over": False,
        "game_over_message": None,
        "last_move": None,
        "status": get_game_status(pieces, "red"),
    })

    return state


# ---------------------------------------------------------
# Componente
# ---------------------------------------------------------
@ft.component
def XiangqiBoard(page=None, back_route=None, on_back=None, move_duration=600):
    page = page or ft.context.page

    # Este tick solo sirve para forzar re-render.
    _tick, set_tick = _use_state_compat(0)

    # Estado persistente del juego.
    state = _get_game_state(page)

    current_status = state.get("status")
    if current_status is None or "legal_moves_from" not in current_status or "winner" not in current_status:
        current_status = get_game_status(state["pieces"], state["turn"])
        state["status"] = current_status

    COLS = 9
    ROWS = 10
    TOP_BAR_H = 44
    SPACING = 10

    # Altura aproximada de la barra de navegación del App.
    APP_NAV_H = 80

    # -----------------------------------------------------
    # Geometría calculada en cada render
    # -----------------------------------------------------
    avail_w = max(120.0, (page.width or 620) - 24)
    avail_h = max(
        140.0,
        (page.height or 760) - 24 - TOP_BAR_H - SPACING - APP_NAV_H,
    )

    cell_from_w = avail_w / ((COLS - 1) + 1.6)
    cell_from_h = avail_h / ((ROWS - 1) + 1.6)

    cell = min(cell_from_w, cell_from_h)
    margin = cell * 0.8

    board_w = (COLS - 1) * cell + margin * 2
    board_h = (ROWS - 1) * cell + margin * 2

    status_font = max(
        11,
        min(
            18,
            int(18 * (cell / 56.0)),
        ),
    )

    # -----------------------------------------------------
    # Forzar re-render
    # -----------------------------------------------------
    def bump():
        try:
            state["tick"] = state.get("tick", 0) + 1
            set_tick(state["tick"])
        except Exception:
            pass
        # Forzar actualización de la página
        try:
            page.update()
        except Exception:
            pass

    # -----------------------------------------------------
    # Volver
    # -----------------------------------------------------
    def handle_back(e):
        if on_back is not None:
            on_back(e)
        elif back_route is not None:
            if hasattr(page, "navigate"):
                page.navigate(back_route)
            elif hasattr(page, "go"):
                page.go(back_route)

    # -----------------------------------------------------
    # Dibujar tablero
    # -----------------------------------------------------
    def build_board_shapes():
        scale_ratio = cell / 56.0
        shapes = []

        # Fondo madera.
        shapes.append(
            cv.Rect(
                0,
                0,
                board_w,
                board_h,
                border_radius=8 * scale_ratio,
                paint=ft.Paint(
                    color="#E6C280",
                    style=ft.PaintingStyle.FILL,
                ),
            )
        )

        # Marco exterior.
        shapes.append(
            cv.Rect(
                margin - 8 * scale_ratio,
                margin - 8 * scale_ratio,
                (COLS - 1) * cell + 16 * scale_ratio,
                (ROWS - 1) * cell + 16 * scale_ratio,
                paint=ft.Paint(
                    color="#4E342E",
                    stroke_width=max(1.0, 3 * scale_ratio),
                    style=ft.PaintingStyle.STROKE,
                ),
            )
        )

        line_paint = ft.Paint(
            color="#4E342E",
            stroke_width=max(0.8, 1.8 * scale_ratio),
            style=ft.PaintingStyle.STROKE,
        )

        # Líneas horizontales.
        for r in range(ROWS):
            y = margin + r * cell
            shapes.append(
                cv.Line(
                    margin,
                    y,
                    margin + (COLS - 1) * cell,
                    y,
                    paint=line_paint,
                )
            )

        # Líneas verticales.
        for c in range(COLS):
            x = margin + c * cell

            if c == 0 or c == COLS - 1:
                shapes.append(
                    cv.Line(
                        x,
                        margin,
                        x,
                        margin + (ROWS - 1) * cell,
                        paint=line_paint,
                    )
                )
            else:
                shapes.append(
                    cv.Line(
                        x,
                        margin,
                        x,
                        margin + 4 * cell,
                        paint=line_paint,
                    )
                )
                shapes.append(
                    cv.Line(
                        x,
                        margin + 5 * cell,
                        x,
                        margin + 9 * cell,
                        paint=line_paint,
                    )
                )

        # Palacios.
        x_left, x_right = margin + 3 * cell, margin + 5 * cell

        shapes.extend(
            [
                # Negro.
                cv.Line(
                    x_left,
                    margin,
                    x_right,
                    margin + 2 * cell,
                    paint=line_paint,
                ),
                cv.Line(
                    x_right,
                    margin,
                    x_left,
                    margin + 2 * cell,
                    paint=line_paint,
                ),

                # Rojo.
                cv.Line(
                    x_left,
                    margin + 7 * cell,
                    x_right,
                    margin + 9 * cell,
                    paint=line_paint,
                ),
                cv.Line(
                    x_right,
                    margin + 7 * cell,
                    x_left,
                    margin + 9 * cell,
                    paint=line_paint,
                ),
            ]
        )

        # Río.
        river_y = margin + 4.5 * cell
        river_style = ft.TextStyle(
            size=max(8, 24 * scale_ratio),
            weight=ft.FontWeight.BOLD,
            color="#5D4037",
        )

        shapes.extend(
            [
                cv.Text(
                    margin + 2 * cell,
                    river_y,
                    value="楚 河",
                    style=river_style,
                    alignment=ft.Alignment.CENTER,
                ),
                cv.Text(
                    margin + 6 * cell,
                    river_y,
                    value="漢 界",
                    style=river_style,
                    alignment=ft.Alignment.CENTER,
                ),
            ]
        )

        # Marcas en L.
        def add_cross_marks(col, row):
            cx, cy = margin + col * cell, margin + row * cell
            d, l = 4 * scale_ratio, 9 * scale_ratio

            if col > 0:
                shapes.extend(
                    [
                        cv.Line(
                            cx - d - l,
                            cy - d,
                            cx - d,
                            cy - d,
                            paint=line_paint,
                        ),
                        cv.Line(
                            cx - d,
                            cy - d - l,
                            cx - d,
                            cy - d,
                            paint=line_paint,
                        ),
                        cv.Line(
                            cx - d - l,
                            cy + d,
                            cx - d,
                            cy + d,
                            paint=line_paint,
                        ),
                        cv.Line(
                            cx - d,
                            cy + d + l,
                            cx - d,
                            cy + d,
                            paint=line_paint,
                        ),
                    ]
                )

            if col < COLS - 1:
                shapes.extend(
                    [
                        cv.Line(
                            cx + d,
                            cy - d,
                            cx + d + l,
                            cy - d,
                            paint=line_paint,
                        ),
                        cv.Line(
                            cx + d,
                            cy - d - l,
                            cx + d,
                            cy - d,
                            paint=line_paint,
                        ),
                        cv.Line(
                            cx + d,
                            cy + d,
                            cx + d + l,
                            cy + d,
                            paint=line_paint,
                        ),
                        cv.Line(
                            cx + d,
                            cy + d + l,
                            cx + d,
                            cy + d,
                            paint=line_paint,
                        ),
                    ]
                )

        mark_positions = [
            (1, 2),
            (7, 2),
            (1, 7),
            (7, 7),
            (0, 3),
            (2, 3),
            (4, 3),
            (6, 3),
            (8, 3),
            (0, 6),
            (2, 6),
            (4, 6),
            (6, 6),
            (8, 6),
        ]

        for c, r in mark_positions:
            add_cross_marks(c, r)

        # -----------------------------------------------------
        # Marcas del último movimiento (origen y destino)
        # -----------------------------------------------------
        last_move = state.get("last_move")
        moving = state.get("moving")

        if last_move and not moving:
            last_from = last_move.get("from")
            last_to = last_move.get("to")

            # Origen: punto + anillo azul.
            if last_from is not None:
                fx = margin + last_from[0] * cell
                fy = margin + last_from[1] * cell

                shapes.append(
                    cv.Circle(
                        fx,
                        fy,
                        max(3.0, 5 * scale_ratio),
                        paint=ft.Paint(
                            color="#0288D1",
                            style=ft.PaintingStyle.FILL,
                        ),
                    )
                )

                shapes.append(
                    cv.Circle(
                        fx,
                        fy,
                        max(7.0, 10 * scale_ratio),
                        paint=ft.Paint(
                            color="#0288D1",
                            stroke_width=max(1.0, 2 * scale_ratio),
                            style=ft.PaintingStyle.STROKE,
                        ),
                    )
                )

            # Destino: anillo verde alrededor de la pieza movida.
            if last_to is not None:
                tx = margin + last_to[0] * cell
                ty = margin + last_to[1] * cell

                shapes.append(
                    cv.Circle(
                        tx,
                        ty,
                        cell * 0.48,
                        paint=ft.Paint(
                            color="#00C853",
                            stroke_width=max(2.0, 3 * scale_ratio),
                            style=ft.PaintingStyle.STROKE,
                        ),
                    )
                )

        return shapes

    # -----------------------------------------------------
    # Dibujar piezas + pistas legales + indicador jaque
    # -----------------------------------------------------
    def build_piece_shapes():
        scale_ratio = cell / 56.0
        r_outer = 22 * scale_ratio
        r_inner = 18.5 * scale_ratio
        r_sel = 26 * scale_ratio
        font_sz = max(8, 20 * scale_ratio)
        hint_dot_r = 5 * scale_ratio

        shapes = []

        pieces = state["pieces"]
        selected = state["selected"]
        moving = state.get("moving")
        game_over = state.get("game_over", False)
        game_over_msg = state.get("game_over_message")

        moving_from = moving.get("from") if moving else None
        moving_to = moving.get("to") if moving else None
        moving_t = moving.get("t", 0.0) if moving else 0.0

        # Obtener estado del juego para pistas legales (status ya cacheado)
        side_to_move = state["turn"]
        legal_moves_from = current_status.get("legal_moves_from", {})

        # Encontrar el general del bando que juega para resaltarlo si está en jaque
        gen_pos = None
        for pos, (char, s) in pieces.items():
            if s == side_to_move:
                if piece_type(char) == "K":
                    gen_pos = pos
                    break

        is_gen_in_check = False
        if gen_pos and current_status.get("in_check"):
            is_gen_in_check = True

        def draw_piece(px, py, char, side, scale=1.0, is_selected=False, is_highlighted=False):
            if scale <= 0.01:
                return

            color = "#B71C1C" if side == "red" else "#1A1A1A"

            if is_selected:
                shapes.append(
                    cv.Circle(
                        px,
                        py,
                        r_sel * scale,
                        paint=ft.Paint(
                            color="#FFD54F",
                            style=ft.PaintingStyle.FILL,
                        ),
                    )
                )

            # Resaltar general en jaque con borde rojo
            if is_gen_in_check and is_selected:
                shapes.append(
                    cv.Circle(
                        px,
                        py,
                        r_sel * scale * 1.2,
                        paint=ft.Paint(
                            color="#FF1744",
                            stroke_width=3 * scale_ratio,
                            style=ft.PaintingStyle.STROKE,
                        ),
                    )
                )

            ro = r_outer * scale
            ri = r_inner * scale
            fs = font_sz * scale

            stroke_outer = max(0.6, 2 * scale_ratio * scale)
            stroke_inner = max(0.4, 1 * scale_ratio * scale)

            shapes.extend(
                [
                    # Fondo ficha.
                    cv.Circle(
                        px,
                        py,
                        ro,
                        paint=ft.Paint(
                            color="#FFF8E7",
                            style=ft.PaintingStyle.FILL,
                        ),
                    ),

                    # Borde exterior.
                    cv.Circle(
                        px,
                        py,
                        ro,
                        paint=ft.Paint(
                            color=color,
                            stroke_width=stroke_outer,
                            style=ft.PaintingStyle.STROKE,
                        ),
                    ),

                    # Círculo interior.
                    cv.Circle(
                        px,
                        py,
                        ri,
                        paint=ft.Paint(
                            color=color,
                            stroke_width=stroke_inner,
                            style=ft.PaintingStyle.STROKE,
                        ),
                    ),

                    # Carácter chino.
                    cv.Text(
                        px,
                        py,
                        value=char,
                        style=ft.TextStyle(
                            size=fs,
                            weight=ft.FontWeight.BOLD,
                            color=color,
                        ),
                        alignment=ft.Alignment.CENTER,
                    ),
                ]
            )

        # --- Dibujar pistas legales (puntos en destinos válidos) ---
        if selected is not None and not game_over:
            legal_targets = legal_moves_from.get(selected, [])
            for tc, tr in legal_targets:
                hx = margin + tc * cell
                hy = margin + tr * cell
                target_piece = pieces.get((tc, tr))

                if target_piece is None:
                    # Casilla vacía: punto pequeño sólido
                    shapes.append(
                        cv.Circle(
                            hx,
                            hy,
                            hint_dot_r,
                            paint=ft.Paint(
                                color="#FFD54F",
                                style=ft.PaintingStyle.FILL,
                            ),
                        )
                    )
                else:
                    # Destino con pieza enemiga: círculo anillado (como captura)
                    shapes.append(
                        cv.Circle(
                            hx,
                            hy,
                            hint_dot_r * 1.6,
                            paint=ft.Paint(
                                color="#FFD54F",
                                style=ft.PaintingStyle.STROKE,
                                stroke_width=2 * scale_ratio,
                            ),
                        )
                    )

        # Dibujar piezas normales.
        for (col, row), (char, side) in pieces.items():
            # La pieza que se está moviendo no se dibuja en su posición original.
            if moving and (col, row) == moving_from:
                continue

            px = margin + col * cell
            py = margin + row * cell

            scale = 1.0

            # Si esta es la pieza destino y es capturada,
            # la encogemos progresivamente.
            if moving and (col, row) == moving_to:
                scale = max(0.0, 1.0 - moving_t * 1.15)

            is_selected = (selected == (col, row))
            draw_piece(
                px,
                py,
                char,
                side,
                scale=scale,
                is_selected=is_selected,
            )

        # Dibujar la pieza que se está moviendo.
        if moving:
            fcol, frow = moving_from
            tcol, trow = moving_to

            fx = margin + fcol * cell
            fy = margin + frow * cell

            tx = margin + tcol * cell
            ty = margin + trow * cell

            px = fx + (tx - fx) * moving_t
            py = fy + (ty - fy) * moving_t

            # Pequeño efecto de "levantamiento".
            lift = 1.0 + 0.07 * (moving_t * (1.0 - moving_t) * 4.0)

            draw_piece(
                px,
                py,
                moving["char"],
                moving["side"],
                scale=lift,
                is_selected=False,
            )

        # Indicador de jaque mate / ahogado (overlay en centro)
        if game_over and game_over_msg:
            sr = scale_ratio
            shapes.append(
                cv.Rect(
                    board_w / 2 - 90 * sr,
                    board_h / 2 - 22 * sr,
                    180 * sr,
                    44 * sr,
                    border_radius=8 * sr,
                    paint=ft.Paint(
                        color="#000000CC",
                        style=ft.PaintingStyle.FILL,
                    ),
                )
            )
            shapes.append(
                cv.Text(
                    board_w / 2,
                    board_h / 2,
                    value=game_over_msg,
                    style=ft.TextStyle(
                        size=max(10, 14 * sr),
                        weight=ft.FontWeight.BOLD,
                        color=ft.Colors.WHITE,
                    ),
                    alignment=ft.Alignment.CENTER,
                )
            )

        return shapes

    # -----------------------------------------------------
    # Interacción
    # -----------------------------------------------------
    def on_board_tap(e):
        # Bloquear interacción mientras hay animación.
        if state.get("animating"):
            return

        # Bloquear interacción si el juego ha terminado
        if state.get("game_over"):
            return

        pieces = state["pieces"]
        selected = state["selected"]
        turn = state["turn"]

        col = round((e.local_position.x - margin) / cell)
        row = round((e.local_position.y - margin) / cell)

        if not (0 <= col < COLS and 0 <= row < ROWS):
            return

        target_x = margin + col * cell
        target_y = margin + row * cell
        hit_radius = cell * 0.46

        distance_squared = (
            (e.local_position.x - target_x) ** 2
            + (e.local_position.y - target_y) ** 2
        )

        if distance_squared > hit_radius ** 2:
            return

        clicked_pos = (col, row)
        clicked_piece = pieces.get(clicked_pos)

        # Sin selección.
        if selected is None:
            if clicked_piece and clicked_piece[1] == turn:
                state["selected"] = clicked_pos
                bump()
            return

        # Deseleccionar.
        if clicked_pos == selected:
            state["selected"] = None
            bump()
            return

        # Cambiar selección.
        if clicked_piece and clicked_piece[1] == turn:
            state["selected"] = clicked_pos
            bump()
            return

        # -------------------------------------------------
        # Movimiento con animación
        # -------------------------------------------------
        # VALIDAR: verificar que el movimiento sea legal según las reglas.
        # Usamos el status cacheado del estado, con fallback defensivo.
        legal_status = state.get("status") or current_status
        if isinstance(legal_status, dict) and "legal_moves_from" in legal_status:
            legal_targets = legal_status.get("legal_moves_from", {}).get(selected, [])
        else:
            legal_targets = get_legal_moves(pieces, selected, turn)

        if clicked_pos not in legal_targets:
            # Movimiento ilegal, no hacer nada
            return

        moving_char, moving_side = pieces[selected]

        state["animating"] = True
        state["selected"] = None
        state["last_move"] = None
        state["moving"] = {
            "from": selected,
            "to": clicked_pos,
            "char": moving_char,
            "side": moving_side,
            "t": 0.0,
        }

        bump()

        duration_ms = move_duration if move_duration else MOVE_ANIMATION_MS
        steps = max(8, MOVE_ANIMATION_STEPS)
        step_delay = (duration_ms / 1000.0) / steps

        def finalize_move():
            moving = state.get("moving")

            if not moving:
                return

            from_pos = moving["from"]
            to_pos = moving["to"]

            # Aplicar movimiento usando el motor.
            p = apply_move(state["pieces"], from_pos, to_pos)
            state["pieces"] = p

            # Cambiar turno
            state["turn"] = "black" if state["turn"] == "red" else "red"
            state["moving"] = None
            state["animating"] = False

            # Guardar último movimiento para dibujar marcas.
            state["last_move"] = {
                "from": from_pos,
                "to": to_pos,
            }

            # Verificar estado del juego tras el movimiento
            new_side = state["turn"]
            new_status = get_game_status(p, new_side)
            state["status"] = new_status

            if new_status.get("checkmate") or new_status.get("stalemate"):
                state["game_over"] = True

                winner_side = new_status.get("winner")
                if winner_side is None:
                    winner_side = "black" if new_side == "red" else "red"

                winner_name = "Rojas" if winner_side == "red" else "Negras"

                if new_status.get("checkmate"):
                    state["game_over_message"] = f"Jaque mate. Ganan {winner_name}"
                else:
                    state["game_over_message"] = f"Ahogado. Ganan {winner_name}"
            else:
                state["game_over"] = False
                state["game_over_message"] = None

            bump()

        async def animate_move():
            try:
                for i in range(1, steps + 1):
                    raw = i / steps

                    # Curva suave tipo ease-in-out.
                    eased = raw * raw * (3.0 - 2.0 * raw)

                    moving = state.get("moving")

                    if not moving:
                        return

                    moving["t"] = eased
                    bump()

                    await asyncio.sleep(step_delay)

            except Exception:
                pass

            finally:
                finalize_move()

        # Intentar lanzar la animación.
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(animate_move())
        except Exception:
            try:
                page.run_task(animate_move())
            except Exception:
                finalize_move()

    def reset_game(e):
        if state.get("animating"):
            return

        _reset_game_state(state)
        bump()

    # -----------------------------------------------------
    # Resize
    # -----------------------------------------------------
    def on_resize(e=None):
        bump()

    try:
        page.on_resize = on_resize
    except Exception:
        pass

    # -----------------------------------------------------
    # Construir controles
    # -----------------------------------------------------
    board_canvas = cv.Canvas(width=board_w, height=board_h)
    board_canvas.shapes = build_board_shapes()

    pieces_canvas = cv.Canvas(width=board_w, height=board_h)
    pieces_canvas.shapes = build_piece_shapes()

    board_stack = ft.Stack(
        width=board_w,
        height=board_h,
        controls=[
            board_canvas,
            pieces_canvas,
        ],
    )

    interactive_board = ft.GestureDetector(
        on_tap_up=on_board_tap,
        content=board_stack,
    )

    # Status dinámico con información del juego
    status = current_status

    turn_name = "Rojas (紅)" if state["turn"] == "red" else "Negras (黑)"
    turn_color = ft.Colors.RED_300 if state["turn"] == "red" else ft.Colors.GREY_300

    status_parts = [f"Turno: {turn_name}"]

    if status.get("in_check") and not status.get("game_over"):
        status_parts.append("¡Jaque!")

    if status.get("checkmate") or status.get("stalemate"):
        winner_side = status.get("winner")

        if winner_side is None:
            winner_side = "black" if state["turn"] == "red" else "red"

        winner_name = "Rojas" if winner_side == "red" else "Negras"

        if status.get("checkmate"):
            status_parts.append(f"Jaque mate. Ganan {winner_name}")
        else:
            status_parts.append(f"Ahogado. Ganan {winner_name}")

        turn_color = ft.Colors.GREEN_300

    status_value = "  ".join(status_parts)

    status_text = ft.Text(
        status_value,
        size=status_font,
        weight=ft.FontWeight.BOLD,
        color=turn_color,
    )

    reset_btn = ft.Button(
        "Reiniciar",
        icon=ft.Icons.REFRESH,
        on_click=reset_game,
    )

    left_controls = []

    if back_route is not None or on_back is not None:
        left_controls.append(
            ft.IconButton(
                icon=ft.Icons.ARROW_BACK,
                tooltip="Volver",
                on_click=handle_back,
            )
        )

    left_controls.append(status_text)

    left_bar = ft.Row(
        controls=left_controls,
        spacing=8,
    )

    top_bar = ft.Row(
        width=board_w,
        height=TOP_BAR_H,
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        controls=[
            left_bar,
            reset_btn,
        ],
    )

    board_view = ft.Column(
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        alignment=ft.MainAxisAlignment.CENTER,
        spacing=SPACING,
        controls=[
            top_bar,
            interactive_board,
        ],
    )

    return ft.Container(
        bgcolor=ft.Colors.BLUE_GREY_900,
        padding=12,
        content=board_view,
    )