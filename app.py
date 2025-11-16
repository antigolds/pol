#!/usr/bin/env python
import sys
sys.path.append("./src")

from nicegui import ui, app

def setup_and_run() :
    app.add_static_files('/static', './static/')

    # Import pages
    from webapp.pages import politician, main_page

    ui.run()


# Main
setup_and_run()

