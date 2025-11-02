from nicegui import ui, app
from model import load_data


@ui.page("/")
def main_page():
    for politician in data.values():
        with ui.card():
            if politician.image:
                ui.image(politician.image).style("max-width:100px")

            ui.link(politician.name, f"/p/{politician.name}")
            ui.markdown(f"""{politician.short_description()}""")

    ui.label('Hello NiceGUI 2')

@ui.page("/p/{name}")
def politician_page(name) :

    ui.page_title("Foo")

    politician = data[name]

    ui.markdown(f"# {name}")

    if politician.image:
        ui.image(politician.image).style("max-width:100px")

    ui.markdown(f"""{politician.short_description()}""")

    ui.markdown("# Condamnations")

    for affaire in politician.affaires:
        ui.markdown(f"### {affaire.titre} : 🗓️ {affaire.date_condamnation} ")

        with ui.row().classes('gap-1'):
            amende = affaire.format_amende()
            if amende :
                ui.chip(icon="💶", text=amende)
            prison = affaire.format_prison()
            if prison:
                ui.chip(text=f"🔒 {prison}")
            inel = affaire.format_ineligibilite()
            if inel:
                ui.chip(text=f"🗳️⛔ {inel}")


        ui.markdown(f"""{affaire.description}""")





data = load_data()

print("data", data)
app.add_static_files('css', './static/css')
#ui.add_head_html('''<link rel="stylesheet" type="text/css" href="css/main.css">''')
ui.run(title="CrapuloPedia")

