from nicegui import ui, app
from prometheus_client.decorator import contextmanager

from model import load_politicians


@contextmanager
def main_template():
    ui.markdown("""
    # [CrapuloPedia](/) 

    Base de données des élu•e•s condamné•e•s""").style('background-color: #f5f5f5;')

    with ui.element("div").style("background-color: #f5f5f5; max-width:800px; margin:auto"):
        yield

    ui.markdown("# Footer")

def format_sanctions(affaire):
    with ui.row().classes('gap-1'):
        amende = affaire.format_amende()
        if amende:
            ui.chip(icon="💶", text=amende, color=CHIP_COLOR).props("title='Amende'")

        prison = affaire.format_prison()
        if prison:
            ui.chip(text=f"🔒 {prison}", color=CHIP_COLOR).props("title='Prison'")

        inel = affaire.format_ineligibilite()
        if inel:
            ui.chip(text=f"🗳️⛔ {inel}", color=CHIP_COLOR).props("title='Inéligibilité'")

@ui.page("/")
def main_page():

    with main_template() :
        for politician in data.values():
            with ui.card():
                if politician.image:
                    ui.image(politician.image).style("max-width:100px")

                ui.link(politician.name, f"/p/{politician.name}")
                ui.markdown(f"""{politician.short_description()}""")

        ui.label('Hello NiceGUI 2')

CHIP_COLOR="123"





@ui.page("/p/{name}")
def politician_page(name) :

    with main_template()  :

        ui.page_title("Foo")

        politician = data[name]


        with ui.row().style('align-items: center; gap: 10px'):
            # Colonne gauche : photo
            ui.image(politician.image).style('max-width: 150px; border-radius: 8px')

            # Colonne droite : titre + description
            with ui.element("div").style('align-items: start; gap: 5px'):
                ui.label(name).style('font-weight: bold; font-size: 18px')
                ui.markdown(politician.short_description()).style('color: #555; font-size: 14px')
                ui.link("🌐 Page Wikipédia", politician.wikipedia)



        with ui.row():
            ui.markdown("## <i class='q-icon material-icons'> gavel </i> Condamnations")

        for affaire in politician.affaires:
            ui.markdown(f"### {affaire.titre} ({affaire.date_condamnation.year}) ")

            format_sanctions(affaire)

            ui.markdown(f"""{affaire.description}""")





data = load_politicians()

print("data", data)
app.add_static_files('css', './static/css')
#ui.add_head_html('''<link rel="stylesheet" type="text/css" href="css/main.css">''')
ui.run(title="CrapuloPedia")

