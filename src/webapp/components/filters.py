from dataclasses import dataclass, field
from typing import Callable

from nicegui.elements import toggle
from nicegui.functions.refreshable import refreshable

import config
from log import info
from model import Affaire, EnrichedAffaire
from nicegui import ui
from collections import Counter

from webapp.data import get_data

MAX_VALUES = 6


class EnumFilter:
    """ Generic filter on enum values """

    def __init__(
            self,
            label:str,
            field:str,
            on_update: Callable = None,
            selected_ids = [],
            label_by_id:dict[str, str]=None):

        all_affaires = get_data().affaires

        self.label = label
        self.field = field
        self.labels = self._mk_labels(all_affaires, label_by_id)
        self.selection = set(selected_ids)
        self.more = False
        self.on_update = on_update

    @refreshable
    def display(self):
        ui.label(self.label).classes("font-bold")

        with ui.row():

            all_checked = not(self.selection)
            all_cb = ui.checkbox(text="Tous", value=all_checked).props("dense size='sm'")

            def all_change():
                if all_cb.value:
                    self.selection.clear()
                    self._do_update()

            all_cb.on("click", all_change)

            def on_cb_change(cb):
                if cb.value:
                    self.selection.add(cb.enum_id)
                else:
                    if cb.enum_id in self.selection:
                        self.selection.remove(cb.enum_id)
                self._do_update()


            ids = list(self.labels.keys())

            if not self.more:
                ids = ids[:MAX_VALUES]

            for id in ids:
                cb = ui.checkbox(
                    text=self.labels[id],
                    value=id in self.selection).props("dense size='sm'")
                cb.on("click", lambda e: on_cb_change(e.sender))
                cb.enum_id = id

            # "More" button
            if len(self.labels) > MAX_VALUES:
                label = "🞃 Plus " if not self.more else "🞁 Moins"
                more_btn = ui.button(label).props("flat inline")

                def on_more_click():
                    self.more = not self.more
                    self.display.refresh()

                more_btn.on("click", on_more_click)


    def filter(self, affaire: Affaire):
        if not self.selection:
            return True

        val = getattr(affaire, self.field, None)
        if isinstance(val, list):
            for item in val :
                if item in self.selection :
                    return True
            return False
        else:
            return val in self.selection

    def _mk_labels(self, all_affaires: list[EnrichedAffaire], labels_by_id:dict[str, str] = None):

        counts = Counter()
        for affaire in all_affaires:
            val = getattr(affaire, self.field, None)
            if isinstance(val, str):
                counts[val] += 1
            elif isinstance(val, list):
                counts.update(val)

        sorted_counts = sorted(counts.items(), key=lambda x: x[1], reverse=True)

        # Sorted labels
        return {id: labels_by_id[id] if labels_by_id else id for (id, _) in sorted_counts}

    def _do_update(self):
        self.display.refresh()
        self.on_update()

    def on_update(self, callback:Callable):
        self.on_update = callback


@dataclass
class Filters:

    def __init__(self, party_id=None):
        self.min_year = config.DEFAULT_MIN_YEAR
        self.max_year = config.MAX_YEAR
        self.affaires = get_data().affaires
        self.party_id = party_id
        self.filters = self.make_filters()


    def on_update(self):
        # To be defined by caller
        pass

    def filter_affaire(self, affaire):
        if not self._filter_year(affaire):
            return False
        for filter in self.filters:
            if not filter.filter(affaire):
                return False
        return True

    def _filter_year(self, affaire:Affaire):
        if self.min_year is not None and self.min_year > affaire.date_condamnation.year:
            return False
        if self.max_year is not None and self.max_year < affaire.date_condamnation.year:
            return False
        return True

    def filter_affaires(self, affaire: list[EnrichedAffaire]) -> list[EnrichedAffaire]:
        return [affaire for affaire in affaire if self.filter_affaire(affaire)]


    def make_filters(self) :

        res = []

        party_ids = [] if self.party_id is None else [self.party_id]

        party_filter = PartyFilter(selected_ids=party_ids)
        party_filter.on_update = self.do_update
        res.append(party_filter)

        res.append(EnumFilter(
            label="Recours",
            field="etat_recours",
            on_update=self.do_update))

        res.append(EnumFilter(
            label="Infraction",
            field="norm_infractions",
            on_update=self.do_update
        ))

        return res

    def display_date_range(self):
        ui.label("Date").classes("font-bold")

        def do_change(min_year=None, max_year=None):
            if min_year:
                self.min_year = int(min_year)
            if max_year:
                self.max_year = int(max_year)
            self.do_update()

        with ui.row():

            years = list(range(config.MIN_YEAR, config.MAX_YEAR+10, 10))
            years = years[::-1]

            ui.select(
                label="de",
                options=[str(year) for year in years if year < self.max_year],
                value=str(self.min_year),
                on_change=lambda e: do_change(min_year=e.value))

            ui.select(
                label="à",
                options=[str(year) for year in years if year > self.min_year],
                value=str(self.max_year),
                on_change=lambda e: do_change(max_year=e.value))

    def do_update(self):
        self.display.refresh()
        self.on_update()

    @refreshable
    def display(self) :
        """Display all filters"""



        with ui.card().classes("w-full") :
            self.display_date_range()

        for filter in self.filters :
            with ui.card():
                filter.display()


class PartyFilter(EnumFilter) :

    def __init__(self, selected_ids=[]):

        party_by_id = get_data().parties.party_by_id

        def party_label(id):
            name = party_by_id[id].shortname
            if "/" in name:
                name = name.split("/")[-1]
            return name

        label_by_id = {id: party_label(id) for id in party_by_id}

        super().__init__(
            label="Parti",
            label_by_id=label_by_id,
            field="party_id",
            selected_ids=selected_ids)





