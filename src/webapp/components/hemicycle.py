from math import nan, isnan

from charset_normalizer.utils import any_specified_encoding
from nicegui import ui, app
from nicegui.element import Element

from config import PARTY_COLOR, OTHER_COLOR, PROJECT_PATH
from log import info, warning
from model import EnrichedAffaire
from webapp.data import get_data
import numpy as np
import os
from webapp.template import main_template
from webapp.utils import link_to_polit, party_color


class Hemicycle(Element, component='hemicycle.vue'):

    def __init__(
            self,
            affaires:list[EnrichedAffaire],
            from_quantile=0.95,
            max_score=9.0,
            scale_to=[5, 32],
            score_mapping=dict(
                prison_ferme=1.0,
                prison_sursis=0.2)) -> None:
        super().__init__()

        data = []

        for affaire in affaires:

            # Compute score for this affaire
            scores = np.array([getattr(affaire, key) * val for key, val in score_mapping.items()])
            score = np.nansum(scores)

            item = {
                "score": score,
                "position": (affaire.party.position if (affaire.party and not isnan(affaire.party.position))else affaire.author.position) * 0.9,
                "date": affaire.date_condamnation.year,
                "url" : link_to_polit(affaire.author),
                "color": party_color(affaire.party)}

            lines = dict()
            lines["Parti"] = ", ".join(f"<b>{member.party.shortname}</b>" if (member.party == affaire.party) else member.party.shortname for member in affaire.author.memberships)
            lines["Prison"] = affaire.format_prison()
            lines["Amende"] = affaire.format_amende()
            lines["Inéligibilité"] = affaire.format_ineligibilite()
            if affaire.norm_infractions:
                lines["Infractions"] = ", ".join(affaire.norm_infractions)

            tooltip = f"<strong>{affaire.author.name}</strong><br>\n"
            tooltip += f"{affaire.titre} ({affaire.date_condamnation.year})<br>\n"

            for name, value in lines.items():
                if value is None:
                    continue
                tooltip +=f"<b>{name}:</b> {value}<br>\n"


            if affaire.author.image :
                item["tooltip"] = f"<div class='photo'><img src='{affaire.author.image}' class='thumb' /></div>"
            else:
                item["tooltip"] = ""

            item["tooltip"] += f"<div class='content' >{tooltip}</div>"

            data.append(item)


        # Compute stats on score
        if max_score == 0.0 :
            scores = [item["score"] for item in data]
            if from_quantile == 1.0 :
                max_score = np.nanmax(scores)
            else:
                max_score = float(np.nanquantile(scores, from_quantile))

        #info(f"Computed scale from {max_score}")

        for item in data:
            item["score"] = min(max_score, item["score"])

        self._props['data'] = data
        self._props['scaleDomain'] = [0, max_score]
        self._props['scaleRange'] = scale_to


