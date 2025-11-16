from webapp.data import get_data
from webapp.template import main_template
from nicegui import ui, app

from webapp.utils import format_sanctions


@ui.page("/p/{name}")
def politician_page(name) :

    politician = get_data().politicians[name]

    with main_template()  :

        with ui.row().style("padding:1em"):
            ui.link("⬅️ Retour", "/")

        ui.page_title(f"[Crapulopedia] Condamnations de {politician.name}")

        with ui.element('div').classes('realrow'):

            # Colonne gauche : photo
            ui.image(politician.image).classes("thumb")

            # Colonne droite : titre + description
            with ui.element('div').classes('content'):
                ui.label(name).classes("politician-name")
                ui.markdown(politician.short_description())
                ui.link("🌐 Page Wikipédia", politician.wikipedia)


        with ui.row():
            ui.markdown("## Condamnations")

        for affaire in politician.affaires:
            ui.markdown(f"### {affaire.titre} ({affaire.date_condamnation.year}) ")

            format_sanctions(affaire)

            ui.markdown(f"""{affaire.description}""")


