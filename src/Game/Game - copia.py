import flet as ft
import flet.canvas as cv


# ---------------------------------------------------------
# Estado global simple por página
# ---------------------------------------------------------
_GAME_STATES = {}


def _use_state_compat(initial):
    """
    Compatibilidad básica para ft.use_state.

    Algunas versiones devuelven:
        value, setter

    Otras devuelven un objeto con:
        state.value
        state.set(value)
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


def _get_game_state(page):
    key = id(page)

    state = _GAME_STATES.get(key)

    if state is None:
        state = {
            "pieces": _get_initial_pieces(),
            "selected": None,
            "turn": "red",
            "tick": 0,
        }
        _GAME_STATES[key] = state

    return state


# ---------------------------------------------------------
# Componente
# ---------------------------------------------------------
@ft.component
def XiangqiBoard(page=None, back_route=None, on_back=None):
    page = page or ft.context.page

    # Este tick solo sirve para forzar re-render.
    _tick, set_tick = _use_state_compat(0)

    # Estado persistente del juego.
    state = _get_game_state(page)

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

        return shapes

    # -----------------------------------------------------
    # Dibujar piezas
    # -----------------------------------------------------
    def build_piece_shapes():
        scale_ratio = cell / 56.0

        r_outer = 22 * scale_ratio
        r_inner = 18.5 * scale_ratio
        r_sel = 26 * scale_ratio
        font_sz = max(8, 20 * scale_ratio)

        shapes = []

        pieces = state["pieces"]
        selected = state["selected"]

        for (col, row), (char, side) in pieces.items():
            px = margin + col * cell
            py = margin + row * cell

            color = "#B71C1C" if side == "red" else "#1A1A1A"

            if selected == (col, row):
                shapes.append(
                    cv.Circle(
                        px,
                        py,
                        r_sel,
                        paint=ft.Paint(
                            color="#FFD54F",
                            style=ft.PaintingStyle.FILL,
                        ),
                    )
                )

            shapes.extend(
                [
                    cv.Circle(
                        px,
                        py,
                        r_outer,
                        paint=ft.Paint(
                            color="#FFF8E7",
                            style=ft.PaintingStyle.FILL,
                        ),
                    ),
                    cv.Circle(
                        px,
                        py,
                        r_outer,
                        paint=ft.Paint(
                            color=color,
                            stroke_width=max(1.0, 2 * scale_ratio),
                            style=ft.PaintingStyle.STROKE,
                        ),
                    ),
                    cv.Circle(
                        px,
                        py,
                        r_inner,
                        paint=ft.Paint(
                            color=color,
                            stroke_width=max(0.6, 1 * scale_ratio),
                            style=ft.PaintingStyle.STROKE,
                        ),
                    ),
                    cv.Text(
                        px,
                        py,
                        value=char,
                        style=ft.TextStyle(
                            size=font_sz,
                            weight=ft.FontWeight.BOLD,
                            color=color,
                        ),
                        alignment=ft.Alignment.CENTER,
                    ),
                ]
            )

        return shapes

    # -----------------------------------------------------
    # Interacción
    # -----------------------------------------------------
    def on_board_tap(e):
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

        # Mover o capturar.
        pieces[clicked_pos] = pieces.pop(selected)
        state["selected"] = None
        state["turn"] = "black" if turn == "red" else "red"
        bump()

    def reset_game(e):
        state["pieces"] = _get_initial_pieces()
        state["selected"] = None
        state["turn"] = "red"
        bump()

    # -----------------------------------------------------
    # Resize
    # -----------------------------------------------------
    def on_resize(e=None):
        # No actualizamos controles directamente.
        # Solo forzamos re-render.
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

    if state["turn"] == "red":
        status_value = "Turno: Rojas (紅)"
        status_color = ft.Colors.RED_300
    else:
        status_value = "Turno: Negras (黑)"
        status_color = ft.Colors.GREY_300

    status_text = ft.Text(
        status_value,
        size=status_font,
        weight=ft.FontWeight.BOLD,
        color=status_color,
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