from webapp.data import get_data
from webapp.template import main_template
from nicegui import ui, app

ITEMS_PER_PAGE = 10

@ui.page("/")
def main_page():
    with main_template():

        politicians = list(get_data().politicians.values())

        ui.markdown("""

        > Car enfin le trait le plus visible dans l'homme juste est de ne point vouloir du tout gouverner les autres, 
        > et de se gouverner seulement lui-même. Cela décide tout. 
        > 
        > Autant dire que les pires gouverneront

        <div style="text-align:right">
            <b>Emile Chartier</b> dit <b>Alain</b> [1868-1951]
        </div>

        """).classes("citation")

        # Paramètres
        total_pages = (len(politicians) + ITEMS_PER_PAGE - 1) // ITEMS_PER_PAGE  # arrondi vers le haut

        def show_page(page):
            cards_container.clear()
            start = page * ITEMS_PER_PAGE
            end = start + ITEMS_PER_PAGE
            for politician in politicians[start:end]:
                with cards_container:
                    with ui.card().classes('m-2'):
                        if politician.image:
                            ui.image(politician.image).classes("thumb")
                        ui.link(politician.name, f"/p/{politician.name}")
                        ui.markdown(f"{politician.short_description()}")

        def on_page_change(event):
            page_number = event.value  # récupérer le numéro de page
            show_page(page_number - 1)

        # Pagination NiceGUI
        ui.pagination(
            min=1, max=total_pages,
            on_change=on_page_change,
            direction_links=True)

        # Variable pour le conteneur des cartes
        cards_container = ui.column()

        # Pagination NiceGUI
        ui.pagination(
            min=1, max=total_pages,
            on_change=on_page_change,
            direction_links=True)

        # Afficher la première page
        show_page(0)