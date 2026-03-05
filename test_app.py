#!/usr/bin/env python
from nicegui import ui, app

app.native.start_args['debug'] = True

@ui.page('/async/{name}', cache=True, extra_params=dict(foo=lambda _ : 'bar'))
async def asynch_cache_test(name, foo):
    ui.markdown(f"# Sync cache test : hello {name}")
    button = ui.button("Click me")
    button.on_click(lambda e: ui.label("Clicked"))


@ui.page('/sync/{name}', cache=True, extra_params=dict(foo=lambda _ : 'bar'))
async def synch_cache_test(name, foo):
    ui.markdown(f"# Async cache test hello {name}")
    button = ui.button("Click me")
    button.on_click(lambda e: ui.label("Clicked"))

@ui.page('/')
async def synx_cache_test():
    ui.link("sync test", "/sync/world")
    ui.link("async test", "/async/world")

ui.run(
    show=False,
    prod_js=False,
    reload=True)