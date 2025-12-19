from base_utils import strip_accents
from model import EnrichedAffaire

INFRACTIONS = {
    "Abus de bien sociaux" : "abus sociaux",
    "Escroquerie" : "escroquerie",
    "Corruption": "corruption",
    "Contestation de crime contre l'humanité" : "Contestation humanité",
    "Diffamation": "diffamation",
    "Discrimination" : "discrimination",
    "Détournement de fonds publics" : "detournement fond",
    "Emploi fictif" : "fictif",
    "Faux et usage de faux" : "usage faux",
    "Favoritisme": "favoritisme",
    "Fraude fiscale": "fraude fiscale",
    "Harcélement" : "harcèlement",
    "Injure publique" : "injure",
    "Irrégularité compte campagne" : "compte campagne",
    "Prise illégale d'intéret": "illégale intéret",
    "Provocation à la haine raciale" : "haine raciale",
    "Subordination de témoins": "subordination",
    "Violences" : "violence",
    "Abus de confiance" : "abus confiance",
    "Meurtre" : "meurtre",
    "Rébellion": "rebellion"
}


_infractions_words = { infrac: list(strip_accents(word.lower()) for word in val.split()) for infrac, val in INFRACTIONS.items()}

def classify_infraction(affaire: EnrichedAffaire):
    res = set()

    for infrac, words  in _infractions_words.items():

        def matches(value):
            value = strip_accents(value.lower())
            return all(word in value for word in words)

        if matches(affaire.infraction) :
            res.add(infrac)
            continue
        if matches(affaire.titre):
            res.add(infrac)
            continue
        #if matches(affaire.description):
        #    res.add(infrac)
        #    continue

    affaire.norm_infractions = list(res)
