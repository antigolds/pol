#!/usr/bin/env python
import sys

sys.path.append("nicegui")

from nicegui import ui

ui.page('/')
def main_page():
    ui.button("Click me")

ui.run()