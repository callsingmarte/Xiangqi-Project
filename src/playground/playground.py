import flet as ft
import flet.canvas as cv

PIECES_RED = ["帅", "仕", "仕", "相", "相", "傌", "傌", "俥",
              "俥", "砲", "砲", "兵", "兵", "兵", "兵", "兵"]
PIECES_BLACK = ["将", "士", "士", "象", "象", "马", "马", "车",
                "车", "炮", "炮", "卒", "卒", "卒", "卒", "卒"]

CELL = 60
PAD = 30
COLS = 9
ROWS = 10
BOARD_W = COLS * CELL + 2 * PAD
BOARD_H = ROWS * CELL + 2 * PAD
GROUP = "xiangqi"


def px(col): return PAD + col * CELL
def py(row): return PAD + row * CELL
def cell_px(col): return PAD + col * CELL + CELL // 2
def cell_py(row): return PAD + row * CELL + CELL // 2


def piece_circle(char: str, color: str) -> ft.Container:
    return ft.Container(
        width=50,
        height=50,
        border_radius=25,
        bgcolor="#F5DEB3",
        border=ft.Border.all(2, color),
        alignment=ft.Alignment.CENTER,
        content=ft.Text(char, size=24, color=color, weight=ft.FontWeight.BOLD),
    )


def build_board_canvas() -> cv.Canvas:
    stroke = ft.Paint(stroke_width=2, style=ft.PaintingStyle.STROKE, color="#3E2723")
    fill = ft.Paint(style=ft.PaintingStyle.FILL, color="#F5DEB3")
    shapes = []
    shapes.append(cv.Rect(0, 0, BOARD_W, BOARD_H, border_radius=4, paint=fill))
    for r in range(ROWS):
        shapes.append(cv.Line(px(0), py(r), px(COLS - 1), py(r), paint=stroke))
    for c in range(COLS):
        if c == 0 or c == COLS - 1:
            shapes.append(cv.Line(px(c), py(0), px(c), py(ROWS - 1), paint=stroke))
        else:
            shapes.append(cv.Line(px(c), py(0), px(c), py(4), paint=stroke))
            shapes.append(cv.Line(px(c), py(5), px(c), py(ROWS - 1), paint=stroke))
    shapes.append(cv.Line(px(3), py(0), px(5), py(2), paint=stroke))
    shapes.append(cv.Line(px(5), py(0), px(3), py(2), paint=stroke))
    shapes.append(cv.Line(px(3), py(7), px(5), py(9), paint=stroke))
    shapes.append(cv.Line(px(5), py(7), px(3), py(9), paint=stroke))
    river_style = ft.TextStyle(size=18, color="#3E2723")
    shapes.append(cv.Text(x=px(3.5) - 20, y=py(4) + 15, value="楚  河", style=river_style))
    shapes.append(cv.Text(x=px(3.5) - 20, y=py(4) + 40, value="漢  界", style=river_style))
    return cv.Canvas(shapes=shapes, width=BOARD_W, height=BOARD_H)


@ft.component
def Playground():
    placed, set_placed = ft.use_state([])

    def is_occupied(col: int, row: int, exclude_idx: int = -1) -> bool:
        return any(
            i != exclude_idx and p[2] == col and p[3] == row
            for i, p in enumerate(placed)
        )

    # --- DragTarget por celda libre del tablero ---
    def make_cell_target(col: int, row: int) -> ft.Container:
        def on_accept(e: ft.DragTargetEvent):
            char, color = e.src.data
            if not is_occupied(col, row):
                set_placed(placed + [(char, color, col, row)])

        return ft.Container(
            left=cell_px(col) - CELL // 2,
            top=cell_py(row) - CELL // 2,
            width=CELL,
            height=CELL,
            content=ft.DragTarget(
                group=GROUP,
                on_accept=on_accept,
                content=ft.Container(width=CELL, height=CELL),
            ),
        )

    occupied_cells = {(p[2], p[3]) for p in placed}
    cell_targets = [
        make_cell_target(c, r)
        for r in range(ROWS)
        for c in range(COLS)
        if (c, r) not in occupied_cells
    ]

    # --- Piezas ya colocadas: pan con commit al soltar ---
    def make_placed_piece(idx: int, char: str, color: str, col: int, row: int):
        offset = [0.0, 0.0]

        def on_pan_start(ev: ft.DragStartEvent):
            offset[0] = 0.0
            offset[1] = 0.0

        def on_pan_update(ev: ft.DragUpdateEvent):
            offset[0] += ev.local_delta.x
            offset[1] += ev.local_delta.y

        def on_pan_end(ev: ft.DragEndEvent):
            new_x = cell_px(col) + offset[0]
            new_y = cell_py(row) + offset[1]
            target_col = max(0, min(COLS - 1, round((new_x - PAD - CELL // 2) / CELL)))
            target_row = max(0, min(ROWS - 1, round((new_y - PAD - CELL // 2) / CELL)))
            if not is_occupied(target_col, target_row, exclude_idx=idx):
                items = list(placed)
                items[idx] = (char, color, target_col, target_row)
                set_placed(items)

        return ft.GestureDetector(
            on_pan_start=on_pan_start,
            on_pan_update=on_pan_update,
            on_pan_end=on_pan_end,
            content=piece_circle(char, color),
            left=cell_px(col) - 25,
            top=cell_py(row) - 25,
        )

    placed_controls = [
        make_placed_piece(i, char, color, col, row)
        for i, (char, color, col, row) in enumerate(placed)
    ]

    board_stack = ft.Stack(
        width=BOARD_W,
        height=BOARD_H,
        controls=[
            build_board_canvas(),
            *cell_targets,
            *placed_controls,
        ],
    )

    # --- Bandeja: Draggable + DragTarget (para devolver piezas) ---
    def make_tray_piece(char: str, color: str) -> ft.Container:
        def on_accept(e: ft.DragTargetEvent):
            # e.src.data = (char, color) de la pieza que se devuelve
            ret_char, ret_color = e.src.data
            # Buscar la primera pieza colocada con ese char y color y eliminarla
            items = list(placed)
            for i, (c, col, cc, rr) in enumerate(items):
                if c == ret_char and col == ret_color:
                    items.pop(i)
                    set_placed(items)
                    break

        return ft.DragTarget(
            group=GROUP,
            on_accept=on_accept,
            content=ft.Draggable(
                group=GROUP,
                data=(char, color),
                content=piece_circle(char, color),
                content_feedback=piece_circle(char, color),
            ),
        )

    def tray_row(pieces: list[str], color: str) -> ft.Row:
        return ft.Row(
            controls=[make_tray_piece(p, color) for p in pieces[:8]],
            spacing=6,
            alignment=ft.CrossAxisAlignment.CENTER,
        )

    def tray_row2(pieces: list[str], color: str) -> ft.Row:
        return ft.Row(
            controls=[make_tray_piece(p, color) for p in pieces[8:]],
            spacing=6,
            alignment=ft.CrossAxisAlignment.CENTER,
        )

    return ft.Column(
        scroll=ft.ScrollMode.AUTO,
        expand=True,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        spacing=10,
        controls=[
            ft.Column(
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=6,
                controls=[tray_row(PIECES_BLACK, "#000000"), tray_row2(PIECES_BLACK, "#000000")],
            ),
            board_stack,
            ft.Column(
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=6,
                controls=[tray_row(PIECES_RED, "#B71C1C"), tray_row2(PIECES_RED, "#B71C1C")],
            ),
        ],
    )   