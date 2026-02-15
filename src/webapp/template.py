from nicegui import ui
from prometheus_client.decorator import contextmanager

import config
from webapp.components.searchbox import searchbox
from config import *

@contextmanager
def main_template(with_sidebar=True):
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
            value=True,
            fixed=True).props("width=400")

    with ui.element("div").classes("main-content"):
        yield dict(sidebar=sidebar)

    with ui.footer(fixed=False):
        ui.markdown("# Footer")
