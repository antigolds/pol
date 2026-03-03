from nicegui import ui
from prometheus_client.decorator import contextmanager

import config
from webapp.components.searchbox import searchbox
from config import *

@contextmanager
def main_template(with_sidebar=True, is_mobile=False):
    ui.add_head_html('''<link rel="stylesheet" type="text/css" href="/static/css/main.css">''')
    ui.page_title(config.TITLE)

    with ui.header(fixed=False):
        with ui.element("div").classes("header"):
            ui.html(f'<h1><a href="/"><img src="/static/img/logo.png" class="icon"/>{config.TITLE}</a></h1>', sanitize=False)
            ui.label(SUBTITLE).classes("subtitle")

            searchbox()

    sidebar=None
    if with_sidebar:

        sidebar = ui.left_drawer(
            value=not is_mobile,
            fixed=True).props("width=400")

        def hide_sidebar():
            sidebar.value = False
        def show_sidebar():
            sidebar.value = True

        with sidebar:
            ui.button('Fermer', icon="close", on_click=hide_sidebar).props('size=sm')

        filter_btn = ui.button('Filtres', icon="filter_alt", on_click=show_sidebar).props('size=sm')
        filter_btn.bind_visibility_from(sidebar, "value", backward=lambda v: not v)

    with ui.element("div").classes("main-content"):
        yield dict(sidebar=sidebar)

    with ui.footer(fixed=False):
        ui.markdown("Casier Politique - [à propos](/about)")
