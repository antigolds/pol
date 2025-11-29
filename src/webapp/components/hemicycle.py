from math import nan, isnan

from charset_normalizer.utils import any_specified_encoding
from nicegui import ui
from nicegui.element import Element

from config import PARTY_COLOR, OTHER_COLOR
from log import info
from model import EnrichedAffaire
from webapp.data import get_data
import numpy as np

class Hemicycle(Element, component='hemicycle.vue'):

    def __init__(self, affaires:list[EnrichedAffaire], from_quantile=0.95, max_score=0.0, scale_to=[4, 50], score_mapping=dict(prison_ferme=1.0)) -> None:
        super().__init__()

        data = []

        for affaire in affaires:

            # Skip affaires without party
            if affaire.party is None:
                continue

            # Compute score for this affaire
            scores = np.array([getattr(affaire, key) * val for key, val in score_mapping.items()])
            score = np.nansum(scores)

            item = {
                "score": score,
                "position": (affaire.party.position if (affaire.party and not isnan(affaire.party.position))else affaire.author.position) * 0.9,
                "date": affaire.date_condamnation.year,
                "color": PARTY_COLOR.get(affaire.party_id, OTHER_COLOR) if affaire.party_id else OTHER_COLOR}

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


            item["tooltip"] = tooltip


            data.append(item)

        # Compute stats on score
        if max_score == 0.0 :
            scores = [item["score"] for item in data]
            if from_quantile == 1.0 :
                max_score = np.nanmax(scores)
            else:
                max_score = float(np.nanquantile(scores, from_quantile))

        info(f"Computed scale from {max_score}")

        for item in data:
            item["score"] = min(max_score, item["score"])

        self._props['data'] = data
        self._props['scaleDomain'] = [0, max_score]
        self._props['scaleRange'] = scale_to

if __name__ in {"__main__", "__mp_main__"}:

    affaires = get_data().affaires

    sliders = dict()

    def slider(name, min=0.0, max=1.0, default=0.0):
        ui.label(name)
        sliders[name] = ui.slider(min=min, max=max, step=(max-min)/20, value=default).props('label-always')

    slider("prison", default=1.0)
    slider("amende")
    slider("inel")
    slider("sursis", default=0.3)
    slider("quantile", default=0.95, min=0.5, max=1.0)
    slider("max_score", default=0.0, min=0.0, max=20)
    slider("min_size", max=100, default=5)
    slider("max_size", max=100, default=50)



    container = ui.column()

    def update_hemicycle(e=None):
        container.clear()
        sursis_val = sliders["sursis"].value
        with container:
            Hemicycle(
                affaires=affaires,
                score_mapping=dict(
                    prison_ferme=sliders["prison"].value,
                    prison_sursis=sliders["prison"].value * sursis_val,
                    ineligibilite_ferme=sliders["inel"].value,
                    ineligibilite_sursis=sliders["inel"].value * sursis_val,
                    amende_ferme_eur=sliders["amende"].value,
                    amende_sursis_eur=sliders["amende"].value * sursis_val,
                ),
                from_quantile=sliders["quantile"].value,
                max_score=sliders["max_score"].value,
                scale_to=[sliders["min_size"].value, sliders["max_size"].value]).style('width:100%')

    for slider in sliders.values():
        print("Updating")
        slider.on("update:model-value", update_hemicycle)

    update_hemicycle()
    ui.run()
