from functools import lru_cache

from webapp.template import main_template
from nicegui import ui
import os
from async_lru import alru_cache

from webapp.utils import is_mobile

CURR_FOLDER = os.path.dirname(os.path.abspath(__file__))
MD_FILE = os.path.join(CURR_FOLDER, 'about.md')



@ui.page("/about", cache=True)
async def about():
    with main_template(title="à propos", with_sidebar=False) as template:
        md_content=load_markdown()
        ui.markdown(md_content)


@lru_cache
def load_markdown():
    with open(MD_FILE, encoding="utf-8") as f:
        return f.read()
