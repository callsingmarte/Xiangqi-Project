# helpers/rendering.py
import flet as ft
import flet.canvas as cv
from helpers.constants import COLS, ROWS


def render_board(s: dict) -> cv.Canvas:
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