from nicegui import ui
from prometheus_client.decorator import contextmanager

from webapp.components.searchbox import searchbox


@contextmanager
def main_template():
    ui.add_head_html('''<link rel="stylesheet" type="text/css" href="/static/css/main.css">''')
    ui.page_title("Crapulopedia")

    with ui.element("div").classes("header"):
        ui.html('<h1><a href="/"><img src="/static/img/logo.png" class="icon"/>CrapuloPédia</a></h1>', sanitize=False)
        ui.label("""Base de de données des élu•e•s condamné•e•s""").classes("subtitle")

        searchbox()

    with ui.element("div").classes("main-content"):
        yield

    with ui.element("div").classes("footer"):
        ui.markdown("# Footer")
