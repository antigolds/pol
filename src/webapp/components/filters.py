from dataclasses import dataclass, field

from nicegui.functions.refreshable import refreshable

import config
from log import info
from model import Affaire, EnrichedAffaire
from nicegui import ui
from datetime import datetime
from collections import Counter

from webapp.data import get_data

MAX_PARTIES = 10

@dataclass
class Filters:



    def __init__(self, all_affaires: list[Affaire]):
        self.min_year = config.MIN_YEAR
        self.max_year = config.MAX_YEAR
        self.affaires = all_affaires
        self.more_parties = False
        self.parties = {}

    def on_update(self):
        # To be defined by caller
        pass

    def filter_affaire(self, affaire):
        if not self._filter_year(affaire):
            return False
        if not self._filter_parties(affaire):
            return False
        return True

    def _filter_year(self, affaire:Affaire):
        if self.min_year is not None and self.min_year > affaire.date_condamnation.year:
            return False
        if self.max_year is not None and self.max_year < affaire.date_condamnation.year:
            return False
        return True

    def _filter_parties(self, affaire:EnrichedAffaire):
        if not self.parties:
            return True
        return self.parties.get(affaire.party_id, False)



    def filter_affaires(self, affaire: list[Affaire]) -> list[Affaire]:
        return [affaire for affaire in affaire if self.filter_affaire(affaire)]

    def display_parties(self) :
        party_count = Counter(affaire.party_id for affaire in self.affaires)

        # Sort by count
        sorted_parties = sorted(party_count.items(), key=lambda x: x[1], reverse=True)
        parties_by_id = get_data().parties.party_by_id


        def party_label(id) :
            name = parties_by_id[id].shortname
            if "/" in name :
                name = name.split("/")[-1]

            return f"{name}"

        with ui.row():

            all = not (self.parties)
            all_cb = ui.checkbox(text="Tous", value=all).props("dense size='sm'")
            def all_change():
                if all_cb.value :
                    self.parties.clear()
                    self.do_update()
            all_cb.on("click", all_change)

            def on_cb_change(cb):
                if cb.value:
                    self.parties[cb.party_id] = True
                else:
                    if cb.party_id in self.parties:
                        del self.parties[cb.party_id]
                self.do_update()


            @refreshable
            def display_parties():

                nonlocal sorted_parties

                parties = list(party for party, nb in sorted_parties)

                if not self.more_parties:
                    parties = parties[:MAX_PARTIES]

                for id in parties:
                    cb = ui.checkbox(
                        text=party_label(id),
                        value=self.parties.get(id, False)).props("dense size='sm'")
                    cb.on("click", lambda e: on_cb_change(e.sender))
                    cb.party_id = id

                # "More" button
                if len(sorted_parties) > MAX_PARTIES:
                    label = "⏬ Plus " if not self.more_parties else "⏫ Moins"
                    more_btn = ui.button(label).props("flat")

                    def on_more_click():
                        self.more_parties = not self.more_parties
                        display_parties.refresh()

                    more_btn.on("click", on_more_click)

            display_parties()





    def display_date_range(self):
        date_range = ui.range(
            min=config.MIN_YEAR,
            max=config.MAX_YEAR,
            value=dict(
                min=self.min_year,
                max=self.max_year)).props("label")


        def on_change():
            self.min_year = date_range.value["min"]
            self.max_year = date_range.value["max"]
            self.do_update()

        date_range.on("change", on_change)


    def do_update(self):
        info("In do_update")
        self.display.refresh()
        self.on_update()

    @refreshable
    def display(self) :
        """Display all filters"""

        with ui.element("div").classes("sidebar"), ui.card() :

            ui.label("Date").classes("font-bold")
            self.display_date_range()

            ui.label("Parti").classes("font-bold")
            self.display_parties()



