from model import load_politician
from glob import glob
from log import info, warning
import os

from webapp.pages import politician

FOLDER_1="data/out/politicians"
FOLDER_2="data/out/politicians/v1"




for file1 in glob(os.path.join(FOLDER_1,"*.json")):

    polit1 = load_politician(file1)

    file2 = os.path.join(FOLDER_2, os.path.basename(file1))

    polit2 = load_politician(file2)

    if len(polit1.affaires) != len(polit2.affaires):
        warning(f"Len affaires differ for {polit1.name} : {len(polit1.affaires)} != {len(polit2.affaires)}")
        continue

    for affaire1, affaire2 in zip(polit1.affaires, polit2.affaires):

        nom_affaire = affaire1.titre

        def compare_val(attr):

            val1 = getattr(affaire1, attr)
            val2 = getattr(affaire2, attr)
            if val1 != val2:
                warning(f"{attr} differ for {polit1.name} / {nom_affaire} : {val1} != {val2}")

        compare_val("date_condamnation")
        compare_val("amende_total")
        compare_val("amende_sursis")
        compare_val("prison_total_months")
        compare_val("prison_sursis_months")
        compare_val("ineligibilite_total_months")
        compare_val("ineligibilite_sursis_months")
        compare_val("etat_recours")







