from types import MethodType

from nicegui.functions.refreshable import refreshable

from log import info
from model import EnrichedAffaire
from webapp.components.filters import Filters
from webapp.components.hemicycle import Hemicycle
from webapp.data import get_data
from webapp.template import main_template
from nicegui import ui, app

from webapp.utils import format_affaire, format_parties, link_to_polit, format_party

ITEMS_PER_PAGE = 20

@ui.page("/")
def main_page():
    with main_template():

        ui.markdown("""
        > Car enfin le trait le plus visible dans l'homme juste est de ne point vouloir du tout gouverner les autres, 
        > et de se gouverner seulement lui-même. Cela décide tout. 
        > 
        > Autant dire que les pires gouverneront

        <div style="text-align:right">
            <b>Emile Chartier</b> dit <b>Alain</b>
        </div>
        """).classes("citation")

        format_filter_and_affaires()



def format_filter_and_affaires() :

    all_affaires = get_data().affaires

    @refreshable
    def affaires_component(filters:Filters) :

        affaires = filters.filter_affaires(all_affaires)

        total_pages = (len(affaires) + ITEMS_PER_PAGE - 1) // ITEMS_PER_PAGE  # arrondi vers le haut

        Hemicycle(affaires=affaires)

        @refreshable
        def show_page(page):
            start = page * ITEMS_PER_PAGE
            end = start + ITEMS_PER_PAGE

            for affaire in affaires[start:end]:
                format_item(affaire)

        def on_page_change(event):
            page_number = event.value  # récupérer le numéro de page
            show_page.refresh(page_number - 1)

        # Pagination NiceGUI
        if total_pages > 1 :
            ui.pagination(
                min=1, max=total_pages,
                on_change=on_page_change,
                direction_links=True)

        # Afficher la première page
        show_page(0)

        # Pagination NiceGUI
        if total_pages > 1:
            ui.pagination(
                min=1, max=total_pages,
                on_change=on_page_change,
                direction_links=True)


    filters = Filters(all_affaires=all_affaires)

    with ui.row():

        with ui.column():
            filters.display()

        with ui.column():
            affaires_component(filters)

    def update_filters(filters) :
        info("In update_filters")
        affaires_component.refresh(filters)

    # Bind the callback
    filters.on_update = MethodType(update_filters, filters)




def format_item(affaire:EnrichedAffaire):

        with ui.card().classes('m-2'):
            # if politician.image:
            #    ui.image(politician.image).classes("thumb")
            # ui.link(politician.name, f"/p/{politician.name}")
            # ui.markdown(f"{politician.short_description()}")

            with ui.element('a').props(f"href='{link_to_polit(affaire.author)}'").classes('realrow affaire-item'):

                # Colonne droite : titre + description
                with ui.element('div').classes('author'):

                    # Colonne gauche : photo
                    with ui.column():

                        if affaire.author.image:
                            ui.image(affaire.author.image).classes("thumb")

                        with ui.element("b"):
                            ui.label(affaire.author.name).classes("author")

                        if affaire.party:
                            format_party(affaire.party)

                with ui.element('div').classes('content'):
                    format_affaire(affaire)