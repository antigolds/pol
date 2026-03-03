#!/usr/bin/env python
import sys
import os

sys.path.append("./src")

from config import PROJECT_PATH

from nicegui import ui, app

def setup() :
    app.add_static_files('/static', os.path.join(PROJECT_PATH, "static/"))

    # Import pages
    from webapp.pages import politician, main_page, party, about


setup()

PORT = int(os.environ.get("NICEGUI_PORT", 8080))

print("port", PORT)

if __name__ in {"__main__", "__mp_main__"}:

    ui.run(
        host="0.0.0.0",
        favicon="static/img/logo.png",
        port=PORT,
        reload=True)



