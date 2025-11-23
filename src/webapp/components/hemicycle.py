from nicegui import ui
import random

from nicegui.element import Element
from nicegui.dependencies import Library, register_library

from model import EnrichedAffaire
from webapp.data import get_data

affaires = get_data().affaires


class Hemicycle(Element, component='hemicycle.vue'):

    def __init__(self, affaires:list[EnrichedAffaire], scale_from=[0, 100], scale_to=[4, 16], ) -> None:
        super().__init__()

        max_score  = scale_from[1]


        data = list({
            "nom": affaire.author.name,
            "score": min(affaire.score, max_score),
            "position": affaire.author.position * 0.9,
            "date": affaire.date_condamnation.year
        } for affaire in affaires)

        self._props['data'] = data
        self._props['scaleDomain'] = scale_from
        self._props['scaleRange'] = scale_to



Hemicycle(
    affaires=affaires,
    scale_from=[0, 200],
    scale_to=[3, 20]).style('width:100%')

ui.run()
