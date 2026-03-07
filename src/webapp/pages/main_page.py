from config import TITLE, SUBTITLE, DOMAIN
from webapp.components.affaires_with_filters import format_filter_and_affaires
from webapp.template import main_template
from nicegui import ui
from webapp.utils import is_mobile


@ui.page("/", cache=True, extra_params=dict(is_mobile=is_mobile))
async def main_page(is_mobile):

    with main_template(
            title=DOMAIN,
            description=SUBTITLE,
            is_mobile=is_mobile) as template:

        ui.markdown("""
        Le site [Casier Politique](/) est une base de données des condamnations des élu·e·s au pénal, classées par année, parti et infraction.
        
        <a href="/about" class="q-btn bg-primary text-white q-px-sm q-py-sm" style="cursor: pointer; text-decoration: none;">
            en savoir plus ...
        </a>
        """).classes("introduction")



        format_filter_and_affaires(template["sidebar"])




