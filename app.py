#!/usr/bin/env python
import sys
import os
import argparse
from argparse import ArgumentParser

sys.path.append("./src")

from config import PROJECT_PATH

from nicegui import ui, app
from log import logger

def setup() :
    app.add_static_files('/static', os.path.join(PROJECT_PATH, "static/"))

    # Import pages
    from webapp.pages import politician, main_page, party, about


setup()


ENV = os.environ.get("NICEGUI_ENV", "PROD")
is_dev = (ENV == "DEV")

print("env", ENV)

if __name__ in {"__main__", "__mp_main__"}:

    parser = ArgumentParser()
    parser.add_argument("-p", "--port", type=int, default=8080)

    args = parser.parse_args()

    logger.name = str(args.port)

    log_level = "debug" if ENV=="DEV" else "warning"



    # ton code async / thread
    ui.run(
        host="0.0.0.0",
        favicon="static/img/logo.png",
        port=args.port,
        show=False,
        prod_js=not is_dev,
        uvicorn_logging_level=log_level,
        reload=is_dev,
        uvicorn_reload_dirs="src")


