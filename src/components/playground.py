# components/playground.py
import flet as ft
from components.xiangqi_board import XiangqiBoard
from helpers.constants import PIECES_RED, PIECES_BLACK

@ft.component
def Playground():
    return ft.Column(
        expand=True,
        scroll=ft.ScrollMode.AUTO,
        spacing=0,
        controls=[
            # Barra superior
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.IconButton(
                        icon=ft.Icons.ARROW_BACK,
                        tooltip="Volver al inicio",
                        on_click=lambda _: ft.context.page.navigate("/"),
                    ),
                    ft.Text(
                        "Playground — Coloca piezas y juega contra Pikafish",
                        size=16,
                        weight=ft.FontWeight.BOLD,
                    ),
                    ft.Container(width=40),
                ],
            ),
            ft.Divider(height=1, color=ft.Colors.GREY_700),
            # Tablero
            ft.Container(
                expand=True,
                content=XiangqiBoard(
                    pieces_red=list(PIECES_RED),
                    pieces_black=list(PIECES_BLACK),
                ),
            ),
            ft.Container(height=20),
        ],
    )