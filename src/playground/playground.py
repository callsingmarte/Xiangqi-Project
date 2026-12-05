import flet as ft
import flet.canvas as cv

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


def is_valid_placement(char, side, col, row):
    """Celdas legalmente alcanzables por la pieza en cualquier posición del juego."""
    if side == "red":
        # Rojas: se mueven hacia arriba (row decreciente), palacio rows 7-9
        if char in ("帥",):
            return 3 <= col <= 5 and 7 <= row <= 9
        if char in ("仕",):
            return 3 <= col <= 5 and 7 <= row <= 9
        if char in ("相",):
            return col in (0, 2, 4, 6, 8) and 5 <= row <= 9
        if char in ("兵",):
            return 0 <= row <= 6
        # 俥, 傌, 炮: cualquier celda
        return True
    else:
        # Negras: se mueven hacia abajo (row creciente), palacio rows 0-2
        if char in ("將",):
            return 3 <= col <= 5 and 0 <= row <= 2
        if char in ("士",):
            return 3 <= col <= 5 and 0 <= row <= 2
        if char in ("象",):
            return col in (0, 2, 4, 6, 8) and 0 <= row <= 4
        if char in ("卒",):
            return 3 <= row <= 9
        # 車, 馬, 砲: cualquier celda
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


@ft.component
def XiangqiBoard():
    state, set_state = ft.use_state(initial_state())

    def do_select(source):
        new = dict(state)
        new["selected"] = source
        set_state(new)

    def do_place(col, row):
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
                # Validar colocación inicial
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

    def do_return_to_tray(col, row):
        new = dict(state)
        new["pieces"] = dict(new["pieces"])
        new["tray"] = {"red": list(new["tray"]["red"]), "black": list(new["tray"]["black"])}
        if (col, row) in new["pieces"]:
            ch, side, _, _ = new["pieces"].pop((col, row))
            new["tray"][side].append((ch, side))
        new["selected"] = None
        set_state(new)

    def do_reset(e):
        set_state(initial_state())

    # ── Construir UI ──
    s = state

    def make_cell(col, row):
        def on_tap(e):
            if s["selected"] is None and (col, row) in s["pieces"]:
                do_select(("board", col, row))
            elif s["selected"] is not None:
                do_place(col, row)

        def on_double_tap(e):
            do_return_to_tray(col, row)

        return ft.GestureDetector(
            on_tap=on_tap,
            on_double_tap=on_double_tap,
            left=s["margin"] + col * s["cell"] - s["cell"] / 2,
            top=s["margin"] + row * s["cell"] - s["cell"] / 2,
            width=s["cell"], height=s["cell"],
            content=ft.Container(width=s["cell"], height=s["cell"]),
        )

    def make_placed_piece(char, side, col, row):
        sel = s["selected"]
        is_sel = (sel is not None and sel[0] == "board" and sel[1] == col and sel[2] == row)
        return ft.Container(
            left=s["margin"] + col * s["cell"] - 22,
            top=s["margin"] + row * s["cell"] - 22,
            content=piece_circle(char, side, 44, selected=is_sel),
        )

    def make_tray_piece(char, side, idx):
        sel = s["selected"]
        is_sel = (sel is not None and sel[0] == "tray" and sel[1] == side and sel[2] == idx)

        def on_tap(e, c=char, sd=side, i=idx):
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
            padding=ft.Padding.symmetric(),
            bgcolor=ft.Colors.GREY_800,
            border_radius=8,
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

    top_bar = ft.Row(
        width=s["board_w"], height=TOP_BAR_H,
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        controls=[
            ft.Text("Clic en una pieza para seleccionar, luego clic en el destino",
                    size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.AMBER_300),
            ft.Button("Reiniciar", icon=ft.Icons.REFRESH, on_click=do_reset),
        ],
    )

    return ft.Row(
        alignment=ft.CrossAxisAlignment.CENTER,
        spacing=SPACING,
        controls=[
            ft.Column(
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=SPACING,
                controls=[top_bar, board_stack],
            ),
            build_tray(),
        ],
    )
