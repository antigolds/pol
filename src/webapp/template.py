import time

from nicegui import ui
from prometheus_client.decorator import contextmanager

import config
from webapp.components.searchbox import searchbox
from config import *
from webapp.utils import base_url


@contextmanager
def main_template(title, with_sidebar=True, description=None, is_mobile=False, intro=None):

    ui.add_head_html(f'<link rel="stylesheet" type="text/css" href="/static/css/main.css">')

    preview_img_url = base_url() + "static/img/preview.jpg"

    tags = {
        "og:title" : title,
        "og:description" : description or title,
        "og:type" : "article",
        "og:image" : preview_img_url}

    for tag, value in tags.items():
        ui.add_head_html(f'<meta property={tag} content="{value}" >')
    ui.add_head_html('<meta name="twitter:card" content="summary_large_image">')

    ui.page_title(title)

    with ui.header(fixed=False):
        with ui.element("div").classes("header"):
            with ui.row().classes('items-center').classes('justify-center'):
                ui.html(f'<h1><a href="/"><img src="/static/img/logo.png" class="icon"/>{config.TITLE}</a></h1>', sanitize=False)
                ui.badge('bêta', color="#F54927")
            ui.label(SUBTITLE).classes("subtitle")

            searchbox()

        if intro:
            with ui.element("div").classes("header-intro"):
                ui.label(intro)
                ui.link("En savoir plus ...", "/about").classes("intro-btn")

    sidebar=None
    if with_sidebar:

        sidebar = ui.left_drawer(
            value=not is_mobile,
            fixed=False).props("width=400")

        def hide_sidebar():
            sidebar.value = False
        def show_sidebar():
            sidebar.value = True

        with sidebar:
            ui.button('Fermer', icon="close", on_click=hide_sidebar).props('size=sm')

        filter_btn = ui.button('Filtres', icon="filter_alt", on_click=show_sidebar).props('size=sm').classes('filter-btn')
        filter_btn.bind_visibility_from(sidebar, "value", backward=lambda v: not v)

    with ui.element("div").classes("main-content"):
        yield dict(sidebar=sidebar)

    with ui.footer(fixed=False):
        ui.markdown("Casier Politique | [à propos  / méthodologie](/about) | [source & données](https://codeberg.org/raphael-jolivet/crapulopedia) ").style("margin:auto")
