from base_utils import strip_accents
from model import EnrichedAffaire
import re

INFRACTIONS = {
    "Blanchiment d'argent": "blanchiment",
    "Abus de bien sociaux" : "abus sociaux",
    "Escroquerie" : "escroquerie",
    "Corruption": "corruption",
    "Contestation de crime contre l'humanité" : "contestation humanité",
    "Apologie de crime contre l'humanité" : "apologie crime humanité",
    "Diffamation": "diffamation",
    "Discrimination" : "discrimination",
    "Détournement de fonds publics" : ["detournement fond", "detournement bien"],
    "Emploi fictif" : "emplo fictif",
    "Faux et usage de faux" : "usage faux",
    "Favoritisme": "favoritisme",
    "Fraude fiscale": "fraude fiscale",
    "Harcélement" : "harcèlement",
    "Injure publique" : ["injure", "insulte", "outrage"],
    "Irrégularité compte campagne" : "compte campagne",
    "Prise illégale d'intéret": "illégale intéret",
    "Provocation à la haine raciale" : ["haine raciale", "provocation haine"],
    "Subordination de témoins": "subordination",
    "Violences" : ["violence", "voie fait"],
    "Abus de confiance" : "abus confiance",
    "Meurtre" : "meurtre ~apologie",
    "Rébellion": "rebellion",
    "Vol" : "'vol'",
    "Subornation de témoin": "subornation",
    "Financement illégal de campagne": "financement campagne",
    "Agression sexuelle": ["'viol'", "agression sexuelle"]
}


def split_words(words) :
    return list(strip_accents(word.lower()) for word in words.split())

def word_in_phrase(word, phrase):

    neg = False

    if "~" in word:
        neg= True
        word = word.replace("~", "")


    if "'" in word:
        # Exact word
        word = word.replace("'", "")
        pattern = fr"\b{word}\b"

        # Vérification
        return (re.search(pattern, phrase) is not None) ^ neg
    else:
        return (word in phrase) ^neg



def classify_infraction(affaire: EnrichedAffaire):
    res = set()

    for infrac, list_words  in INFRACTIONS.items():

        if isinstance(list_words, str):
            list_words = [list_words]

        list_words = list(split_words(words) for words in list_words)

        def matches(value):
            value = strip_accents(value.lower())
            for words in list_words:
                if all(word_in_phrase(word, value) for word in words):
                    return True
            return False

        if matches(affaire.infraction) :
            res.add(infrac)
            continue
        #if matches(affaire.titre):
        #    res.add(infrac)
        #    continue
        #if matches(affaire.description):
        #    res.add(infrac)
        #    continue

    affaire.norm_infractions = list(res)
