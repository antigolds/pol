from config import TITLE
from webapp.components.affaires_with_filters import format_filter_and_affaires
from webapp.data import get_data
from webapp.template import main_template
from nicegui import ui
from webapp.utils import is_mobile


@ui.page("/parti/{id}_{name:path}", cache=True, extra_params={"is_mobile": is_mobile})
async def party_page(id, name, is_mobile) :

    party = get_data().parties.parties[id]

    with main_template(
            title=f"[{TITLE}] Condamnations des membres de {party.shortname}",
            is_mobile=is_mobile) as template :

        with ui.row().style("padding:2em"):
            ui.link("⬅️ Retour", "/")

        with ui.element('div').classes('realrow'):

            # Colonne gauche : photo
            if party.logo :
                ui.image(party.logo).classes("thumb")

            # Colonne droite : titre + description
            with ui.element('div').classes('content'):
                ui.label(name).classes("politician-name")

                ui.markdown(f"Condamnations des élus du parti **{party.name}**")

                wikis = list(party.wikipedia)
                if len(wikis) > 0:
                    ui.link("🌐 Page Wikipédia", wikis[0])

        format_filter_and_affaires(
            template["sidebar"],
            party_id=id)




