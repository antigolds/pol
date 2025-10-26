from nicegui import ui, app
from model import parse_json


@ui.page("/")
def main_page() :

    for politician in data.values():
        with ui.card():
            if politician.image:
                ui.image(politician.image).style("max-width:100px")

            ui.markdown(f"""
            ## {politician.name}
            
            {politician.description}
            
            """)

    ui.label('Hello NiceGUI!')



data = parse_json()
app.add_static_files('css', './static/css')
#ui.add_head_html('''<link rel="stylesheet" type="text/css" href="css/main.css">''')
ui.run(title="CrapuloPedia")

