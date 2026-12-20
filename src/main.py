"""Basic Router — simplest example with flat routes."""

import flet as ft
import asyncio
from playground.playground import XiangqiBoard as playGroundBoard
from Game.Game import XiangqiBoard
from Training.Training import TrainingPage
from services.pikafish_service import PikafishService


@ft.component
def Home():
    return ft.Text("Home page", size=24)


@ft.component
def App():
    return ft.SafeArea(
        expand = True,
        content=ft.Column(
            [            
    
                ft.Row(
                    [
                        ft.Button(
                            "Home",
                            on_click=lambda: ft.context.page.navigate("/"),
                        ),
                        ft.Button(
                            "Playground",
                            on_click=lambda: ft.context.page.navigate("/playground"),
                        ),
                        ft.Button(
                            "Game",
                            on_click=lambda: ft.context.page.navigate("/Game"),
                        ),
                        ft.Button(
                            "Training",
                            on_click=lambda: ft.context.page.navigate("/Training"),
                        ),
                    ]
                ),
                ft.Router(
                    [
                        ft.Route(index=True, component=Home),
                        ft.Route(path="/playground", component=playGroundBoard),
                        ft.Route(path="/Game", component=XiangqiBoard),
                        ft.Route(path="/Training", component=TrainingPage),
                    ]
                ),
            ]
        ),
    )


async def main(page: ft.Page):
    # ── Arranque del motor ──────────────────────────────────────────
    engine = PikafishService.get_instance()
    await engine.start()

    # ── Cierre limpio al cerrar la ventana ──────────────────────────
    page.on_close = lambda e: asyncio.create_task(engine.stop())

    # ── Render ──────────────────────────────────────────────────────
    page.render(App)


if __name__ == "__main__":
    ft.run(main)