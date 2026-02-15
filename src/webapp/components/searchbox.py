from nicegui import ui
import asyncio

from webapp.data import get_data
from webapp.utils import link_to_polit, link_to_party

_options = None

class OptionType:
    POLITICIAN="politican"
    PARTY="party"

def get_options():
    global _options

    if _options is None:
        data = get_data()

        # Politicians
        _options = {(OptionType.POLITICIAN, polit.id): polit.name for polit in data.politicians.values()}

        # Party
        for party in data.parties.parties.values():
            for i, label in enumerate(party.labels):
                _options[(OptionType.PARTY, party.id, i)] = label

    return _options

def on_change(e):

    data = get_data()

    value = e.sender.value
    type = value[0]
    id = value[1]

    if type == OptionType.POLITICIAN:
        polit = data.politicians[id]
        url = link_to_polit(polit)
        ui.navigate.to(url)
    else:
        party = data.parties.parties[id]
        url = link_to_party(party)
        ui.navigate.to(url)



def searchbox():
    options = get_options()
    ui.select(options, label="🔎 parti, politicien", with_input=True, on_change=on_change).classes("searchbox")


ui.run()