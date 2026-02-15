from nicegui import ui


class Sorter :

    def __init__(self):
        self.sort_key = "date_condamnation"
        self.on_update = None

    def show(self):
        res = ui.select(
            label="Tri",
            options=dict(
                date_condamnation="Date",
                prison_total_months="Prison",
                amende_ferme_eur="Amende",
                ineligibilite_total_months="Ineligibilité"),
            value=self.sort_key)

        def on_update() :
            self.sort_key = res.value
            self.on_update()

        res.on_value_change(on_update)

        return res

    def sorted_affaires(self, affaires):
        return sorted(affaires, key=lambda affaire: getattr(affaire, self.sort_key), reverse=True)


