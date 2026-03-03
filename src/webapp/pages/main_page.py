
from webapp.components.affaires_with_filters import format_filter_and_affaires
from webapp.template import main_template
from nicegui import ui

@ui.page("/", cache=True)
def main_page():
    with main_template() as template:

        ui.markdown("""
        Le site [Casier Politique](/) est une base de données des condamnations des élu•e•s au pénal, classées par année, parti et infraction.
        
        <a href="/about" class="q-btn bg-primary text-white q-px-sm q-py-sm" style="cursor: pointer; text-decoration: none;">
            en savoir plus ...
        </a>
        """).classes("introduction")



        format_filter_and_affaires(template["sidebar"])




