from webapp.components.affaires_with_filters import format_filter_and_affaires
from webapp.template import main_template
from nicegui import ui


@ui.page("/")
def main_page():
    with main_template() as template:

        ui.markdown("""
        > Car enfin le trait le plus visible dans l'homme juste est de ne point vouloir du tout gouverner les autres, 
        > et de se gouverner seulement lui-même. Cela décide tout. 
        > 
        > Autant dire que les pires gouverneront

        <div style="text-align:right">
            <b>Emile Chartier</b> dit <b>Alain</b>
        </div>
        """).classes("citation")

        format_filter_and_affaires(template["sidebar"])




