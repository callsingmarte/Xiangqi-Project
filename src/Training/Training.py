import flet as ft


# ---------------------------------------------------------
# Compatibilidad básica para ft.use_state, igual que Game.py
# ---------------------------------------------------------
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


# ---------------------------------------------------------
# Componente TrainingPage
# ---------------------------------------------------------
@ft.component
def TrainingPage(page=None, back_route=None, on_back=None):
    """
    Componente de entrenamiento/práctica.

    Sigue el mismo estilo de invocación que Game.py:

        TrainingPage()

        TrainingPage(page=page)

        TrainingPage(page=page, back_route="/")

        TrainingPage(on_back=lambda e: page.go("/"))
    """

    # Obtener page si no se pasó explícitamente.
    try:
        page = page or ft.context.page
    except Exception:
        page = None

    # Estado de la pestaña activa.
    selected_index, set_selected_index = _use_state_compat(0)

    # -----------------------------------------------------
    # Actualización defensiva
    # -----------------------------------------------------
    def safe_update():
        try:
            if page is not None and not getattr(page, "closed", False):
                page.update()
        except Exception:
            pass

    # -----------------------------------------------------
    # FilePicker para la pestaña Checkmate
    # -----------------------------------------------------
    selected_path_final, set_selected_path_final = _use_state_compat("")

    # def on_file_picked_final(e):
    #     if getattr(e, "files", None):
    #         set_selected_path_final(e.files[0].path)
    #     safe_update()
    async def on_file_picked_final(e):

        files = await ft.FilePicker().pick_files(
            allow_multiple=False,
            allowed_extensions=["txt", "pgn"],
        )

        if files:
            set_selected_path_final(files[0].name)
        else:
            set_selected_path_final("")

        safe_update()


    # -----------------------------------------------------
    # Selección de pestaña
    # -----------------------------------------------------
    def select_tab(index):
        try:
            set_selected_index(index)
        except Exception:
            pass

        safe_update()

    # -----------------------------------------------------
    # Volver
    # -----------------------------------------------------
    def handle_back(e):
        if on_back is not None:
            on_back(e)
            return

        if back_route is not None and page is not None:
            if hasattr(page, "navigate"):
                page.navigate(back_route)
            elif hasattr(page, "go"):
                page.go(back_route)

    # -----------------------------------------------------
    # Contenido de las pestañas
    # -----------------------------------------------------
    def build_checkmate_content():
        return ft.Container(
            expand=True,
            bgcolor="#FFEBEE",
            padding=15,
            alignment=ft.Alignment.TOP_LEFT,
            content=ft.Column(
                expand=True,
                spacing=15,
                horizontal_alignment=ft.CrossAxisAlignment.START,
                controls=[
                    # Primera fila: controles superiores
                    ft.Row(
                        alignment=ft.MainAxisAlignment.START,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=30,
                        controls=[
                            # Primer Dropdown
                            ft.Row(
                                spacing=10,
                                controls=[
                                    ft.Text(
                                        "Mate en fase final",
                                        size=16,
                                        color="#B71C1C",
                                    ),
                                    ft.Dropdown(
                                        width=150,
                                        options=[
                                            ft.dropdown.Option("Opcion 1"),
                                            ft.dropdown.Option("Opcion 2"),
                                            ft.dropdown.Option("Opcion 3"),
                                            ft.dropdown.Option("Opcion 4"),
                                        ],
                                    ),
                                ],
                            ),

                            # Segundo Dropdown
                            ft.Row(
                                spacing=10,
                                controls=[
                                    ft.Text(
                                        "Mate en fase media",
                                        size=16,
                                        color="#B71C1C",
                                    ),
                                    ft.Dropdown(
                                        width=150,
                                        options=[
                                            ft.dropdown.Option("Opcion 1"),
                                            ft.dropdown.Option("Opcion 2"),
                                            ft.dropdown.Option("Opcion 3"),
                                            ft.dropdown.Option("Opcion 4"),
                                        ],
                                    ),
                                ],
                            ),

                            ft.Container(width=80),

                            # Botón y archivo seleccionado
                            ft.Row(
                                spacing=10,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                controls=[
                                    ft.Button(
                                        "Seleccionar",
                                        icon=ft.Icons.UPLOAD_FILE,
                                        on_click=on_file_picked_final,
                                    ),
                                    ft.Text(
                                        selected_path_final,
                                        size=14,
                                        color="#B71C1C",
                                    ),
                                ],
                            ),

                            # # Botón de selección
                            # ft.Button(
                            #     "Seleccionar",
                            #     icon=ft.Icons.UPLOAD_FILE,
                            #     on_click=on_file_picked_final,
                            # ),
                            # ft.Text(
                            #     selected_path_final,
                            #     size=14,
                            #     color="#B71C1C",
                            # ),
                        ],
                    ),

                    # Segunda fila: archivo seleccionado
                    # ft.Row(
                    #     controls=[
                    #         ft.Text(
                    #             selected_path_final,
                    #             size=14,
                    #             color="#B71C1C",
                    #         ),
                    #     ],
                    # ),
                ],
            ),
        )

    def build_optimal_position_content():
        return ft.Container(
            expand=True,
            bgcolor="#E8F5E9",
            alignment=ft.Alignment.CENTER,
            content=ft.Text(
                "Optimiza la posición de tus piezas.",
                size=24,
                color="#1B5E20",
            ),
        )

    def build_classic_books_content():
        return ft.Container(
            expand=True,
            bgcolor="#EFEBE9",
            alignment=ft.Alignment.CENTER,
            content=ft.Text(
                "Lee libros clásicos de Xiangqi.",
                size=24,
                color="#3E2723",
            ),
        )

    # -----------------------------------------------------
    # Construir una pestaña superior
    # -----------------------------------------------------
    def build_tab_item(label, index, active_bgcolor, active_text_color):
        is_active = selected_index == index

        text_color = active_text_color if is_active else "#CFD8DC"
        bg_color = active_bgcolor if is_active else "#37474F"

        tab_box = ft.Container(
            content=ft.Text(
                label,
                size=14,
                color=text_color,
                weight=ft.FontWeight.BOLD,
                text_align=ft.TextAlign.CENTER,
            ),
            padding=10,
            alignment=ft.Alignment.CENTER,
            bgcolor=bg_color,
            border_radius=8,
            expand=True,
        )

        def on_tap(e, idx=index):
            select_tab(idx)

        # Si existe GestureDetector, se usa como control clicable.
        if hasattr(ft, "GestureDetector"):
            return ft.GestureDetector(
                on_tap=on_tap,
                content=tab_box,
                expand=True,
            )

        # Fallback por si la versión de Flet no tuviera GestureDetector.
        try:
            tab_box.on_click = on_tap
        except Exception:
            pass

        return tab_box

    # -----------------------------------------------------
    # Barra de pestañas superior
    # -----------------------------------------------------
    tab_bar = ft.Row(
        controls=[
            build_tab_item(
                "Checkmate",
                0,
                "#EF5350",
                "#FFFFFF",
            ),
            build_tab_item(
                "Optimal Position",
                1,
                "#66BB6A",
                "#FFFFFF",
            ),
            build_tab_item(
                "Classic Books",
                2,
                "#8D6E63",
                "#FFFFFF",
            ),
        ],
        spacing=8,
    )

    # -----------------------------------------------------
    # Contenido activo
    # -----------------------------------------------------
    if selected_index == 0:
        active_content = build_checkmate_content()
    elif selected_index == 1:
        active_content = build_optimal_position_content()
    else:
        active_content = build_classic_books_content()

    # -----------------------------------------------------
    # Barra superior opcional
    # -----------------------------------------------------
    left_controls = []

    if back_route is not None or on_back is not None:
        left_controls.append(
            ft.IconButton(
                icon=ft.Icons.ARROW_BACK,
                tooltip="Volver",
                on_click=handle_back,
            )
        )

    top_bar = ft.Row(
        controls=left_controls,
        spacing=8,
    )

    # -----------------------------------------------------
    # Vista principal
    # -----------------------------------------------------
    training_view = ft.Column(
        expand=True,
        spacing=10,
        controls=[
            top_bar,
            tab_bar,
            active_content,
        ],
    )

    return ft.Container(
        bgcolor=ft.Colors.BLUE_GREY_900,
        padding=12,
        expand=True,
        content=training_view,
    )