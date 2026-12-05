"""Basic Router — simplest example with flat routes."""

import flet as ft
from playground.playground import XiangqiBoard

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
                    ]
                ),
                ft.Router(
                    [
                        ft.Route(index=True, component=Home),
                        ft.Route(path="/playground", component=XiangqiBoard),
                    ]
                ),
            ]
        )
    )


if __name__ == "__main__":
    ft.run(lambda page: page.render(App))