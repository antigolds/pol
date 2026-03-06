from config import TITLE
from webapp.data import get_data
from webapp.template import main_template
from nicegui import ui, html

from webapp.utils import format_affaire, format_parties


@ui.page("/p/{id}_{name}", cache=True)
async def politician_page(id, name) :

    politician = get_data().politicians_by_id[id]

    with main_template(
            title=f"[{TITLE}] Condamnations de {politician.name}",
            with_sidebar=False) :

        with ui.row().style("padding:1em"):
            ui.link("⬅️ Retour", "/")


        with ui.element('div').classes('realrow'):

            # Colonne gauche : photo
            if politician.image :
                ui.image(politician.image).classes("thumb")

            # Colonne droite : titre + description
            with ui.element('div').classes('content'):
                ui.label(name).classes("politician-name")

                format_parties(politician)

                html.p(politician.short_description()).classes("p-2")
                ui.link("🌐 Page Wikipédia", politician.wikipedia)


        with ui.row().style("border-top: 2px gray solid; margin-top:1em;"):

            ui.markdown("### Condamnations")

        for affaire in politician.affaires:

            format_affaire(affaire)


