from nicegui import ui, app

def format_sanctions(affaire):
    with ui.row().classes('gap-1'):
        amende = affaire.format_amende()
        if amende:
            ui.chip(icon="💶", text=amende, color=CHIP_COLOR).props("title='Amende'")

        prison = affaire.format_prison()
        if prison:
            ui.chip(text=f"{prison}", color=CHIP_COLOR).props("title='Prison'").classes("prison-icon")

        inel = affaire.format_ineligibilite()
        if inel:
            ui.chip(text=f"{inel}", color=CHIP_COLOR).props("title='Inéligibilité'").classes("no-vote")

CHIP_COLOR="123"