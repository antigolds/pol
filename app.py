#!/usr/bin/env python
import sys
import os
import argparse
from argparse import ArgumentParser

sys.path.append("./src")

from config import PROJECT_PATH

from nicegui import ui, app

def setup() :
    app.add_static_files('/static', os.path.join(PROJECT_PATH, "static/"))

    # Import pages
    from webapp.pages import politician, main_page, party, about


setup()


ENV = os.environ.get("NICEGUI_ENV", "PROD")
prod_js =ENV!="DEV"

print("env", ENV)
print('prod_js', prod_js)

if __name__ in {"__main__", "__mp_main__"}:

    parser = ArgumentParser()
    parser.add_argument("-p", "--port", type=int, default=8080)

    args = parser.parse_args()

    print("PORT", args.port)

    # ton code async / thread
    ui.run(
        host="0.0.0.0",
        favicon="static/img/logo.png",
        port=args.port,
        #show=ENV=="DEV",
        prod_js=prod_js,
        reload=ENV=="DEV")


