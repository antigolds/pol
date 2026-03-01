from webapp.components.affaires_with_filters import format_filter_and_affaires
from webapp.template import main_template
from nicegui import ui
import os

CURR_FOLDER = os.path.dirname(os.path.abspath(__file__))
MD_FILE = os.path.join(CURR_FOLDER, 'about.md')

@ui.page("/about")
def main_page():
    with main_template(with_sidebar=False) as template:
        ui.markdown(load_markdown())

def load_markdown():
    with open(MD_FILE) as f:
        return f.read()
