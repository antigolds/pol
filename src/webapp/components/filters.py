from dataclasses import dataclass

import config
from log import info
from model import Affaire
from nicegui import ui
from datetime import datetime


@dataclass
class Filters:
    min_year:int = None
    max_year:int = None

    def on_update(self):
        # To be defined by caller
        pass


    def filter_affaire(self, affaire:Affaire):
        if self.min_year is not None and self.min_year > affaire.date_condamnation.year:
            return False
        if self.max_year is not None and self.max_year < affaire.date_condamnation.year:
            return False
        return True

    def filter_affaires(self, affaire: list[Affaire]) -> list[Affaire]:
        return [affaire for affaire in affaire if self.filter_affaire(affaire)]




def display_filters():

    max_year = datetime.today().year + 1

    components = []

    filters = Filters()

    with ui.column() :
        ui.label("Date")
        date_range = ui.range(min=config.MIN_YEAR, max=max_year, value=dict(min=config.MIN_YEAR, max=max_year)).props("label")
        components.append(date_range)

    def do_update() :
        info("In do_update")
        filters.min_year= date_range.value["min"]
        filters.max_year= date_range.value["max"]
        filters.on_update()


    for component in components:
        component.on("change", do_update)

    return filters

