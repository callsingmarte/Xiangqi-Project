# components/move_history.py
import flet as ft


def MoveHistory(moves, width=180, height=400):
    """
    Componente Flet que muestra el historial de movimientos.
    """
    if not moves:
        return ft.Container(
            width=width,
            height=height,
            padding=10,
            bgcolor=ft.Colors.GREY_900,
            border_radius=8,
            content=ft.Text(
                "Historial de movimientos",
                size=12,
                color=ft.Colors.GREY_500,
                weight=ft.FontWeight.BOLD,
            ),
        )

    controls = [
        ft.Text(
            "Movimientos",
            size=13,
            color=ft.Colors.WHITE_70,
            weight=ft.FontWeight.BOLD,
        )
    ]

    for move in moves:
        row_controls = [
            ft.Text(f"{move['number']}.", size=11, color=ft.Colors.GREY_400, width=22),
        ]
        side_color = ft.Colors.RED_300 if move["side"] == "red" else ft.Colors.GREY_300
        notation_text = move["notation"]
        if move.get("captured"):
            notation_text += f" ×{move['captured']}"
        row_controls.append(
            ft.Text(notation_text, size=11, color=side_color, weight=ft.FontWeight.W_500),
        )
        controls.append(
            ft.Row(controls=row_controls, spacing=4, alignment=ft.MainAxisAlignment.START),
        )

    return ft.Container(
        width=width,
        height=height,
        padding=ft.Padding.symmetric(vertical=8, horizontal=8),
        bgcolor=ft.Colors.GREY_900,
        border_radius=8,
        clip_behavior=ft.ClipBehavior.HARD_EDGE,
        content=ft.Column(
            width=width,
            scroll=ft.ScrollMode.AUTO,
            spacing=1,
            controls=controls,
        ),
    )