from types import MethodType

from nicegui import ui
from nicegui.functions.refreshable import refreshable

from log import info
from model import EnrichedAffaire
from webapp.components.filters import Filters
from webapp.components.hemicycle import Hemicycle
from webapp.components.sorter import Sorter
from webapp.data import get_data
from webapp.utils import link_to_polit, format_party, format_affaire

ITEMS_PER_PAGE = 20


def format_filter_and_affaires(sidebar, party_id=None) :

    all_affaires = get_data().affaires

    @refreshable
    def affaires_component(filters:Filters) :

        affaires = filters.filter_affaires(all_affaires)

        total_pages = (len(affaires) + ITEMS_PER_PAGE - 1) // ITEMS_PER_PAGE  # arrondi vers le haut

        Hemicycle(affaires=affaires)

        elus_ids = set(affaire.author.id for affaire in affaires)
        with ui.element("div").classes("graph-title"):

            ui.html(f"Personnalités politiques condamnées [<b>{filters.min_year}</b> - <b>{filters.max_year}</b>]")
            ui.html(f"Extraction <b>Wikipedia</b> - <b>Tous mandats</b> confondus")
            ui.html(f"<b>{len(affaires)}</b> condamnations. <b>{len(elus_ids)}</b> personnes")

        sorter = Sorter()

        @refreshable
        def show_page(page):
            start = page * ITEMS_PER_PAGE
            end = start + ITEMS_PER_PAGE
            sorted_affaires = sorter.sorted_affaires(affaires)
            for affaire in sorted_affaires[start:end]:
                format_item(affaire)


        sorter.on_update = show_page.refresh

        def on_page_change(event):
            page_number = event.value
            show_page.refresh(page_number - 1)

        sorter.show()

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


    filters = Filters(party_id=party_id)

    with sidebar:
        filters.display()


    affaires_component(filters)

    def update_filters(filters) :
        affaires_component.refresh(filters)

    # Bind the callback
    filters.on_update = MethodType(update_filters, filters)


def format_item(affaire:EnrichedAffaire):

        with ui.card().classes('m-2'):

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
