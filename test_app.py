#!/usr/bin/env python
from nicegui import ui, app

app.native.start_args['debug'] = True

@ui.page('/', stateless=True)
def main_page():
    ui.markdown("# title")
    button = ui.button("Click me")
    button.on_click(lambda e: ui.label("Clicked"))


ui.run(
    show=False,
    prod_js=False,
    reload=True,
)