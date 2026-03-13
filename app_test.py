#!/usr/bin/env python
from nicegui import ui, app
import time

app.native.start_args['debug'] = True

@ui.page('/async/{name}', cache=True, extra_params=dict(foo=lambda _ : 'bar'))
async def asynch_cache_test(name, foo):
    ui.markdown(f"# async cache test : hello {name}")
    button = ui.button("Click me")
    button.on_click(lambda e: ui.label("Clicked"))


@ui.page('/async_slider', cache=True)
async def async_range():

    time.sleep(1)
    ui.markdown(f"# async slider")
    slider = ui.range(min=1, max=10, step=1, on_change=lambda e: ui.label("Changed"), throttle=1)

@ui.page('/sync/{name}', cache=True, extra_params=dict(foo=lambda _ : 'bar'))
def synch_cache_test(name, foo):
    ui.markdown(f"# Sync cache test hello {name}")
    button = ui.button("Click me")
    button.on_click(lambda e: ui.label("Clicked"))

@ui.page('/no_cache/{name}')
async def no_cache_test(name):
    ui.markdown(f"# No cache test hello {name}")
    button = ui.button("Click me")
    button.on_click(lambda e: ui.label("Clicked"))

@ui.page('/')
async def synx_cache_test():
    ui.link("sync test", "/sync/world")
    ui.link("async test", "/async/world")
    ui.link("no cache test", "/no_cache/world")
    ui.link("async slider", "/async_slider")

ui.run(
    show=False,
    prod_js=False,
    reload=False)