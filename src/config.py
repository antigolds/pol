import os

from dotenv import load_dotenv
from datetime import datetime

load_dotenv()

NAN = float('nan')

WIKI_AGENT = "Crapulopedia (raph@rjo.name)"
ROOT_CAT = "Catégorie:Personnalité_politique_condamnée"
CONDEMN_WORDS = ['condamn', 'appel', 'cassation', 'relax', 'ligibilit', 'prison', 'sanction']

AI_ENDPOINT = os.environ.get("AI_ENDPOINT")
AI_TOKEN = os.environ.get("AI_TOKEN")
AI_MODEL = os.environ.get("AI_MODEL")

PROJECT_PATH=os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA_PATH =os.path.join(PROJECT_PATH, "data")
print("Project path", PROJECT_PATH)


OUT_PATH = os.path.join(DATA_PATH, "out")
DB_PATH = os.path.join(DATA_PATH, "out/politicians/")
INTERMEDIATE_PATH=os.path.join(DATA_PATH, "out/politicians_intermediate")

ADD_LABELS = {
    "Q27978402" : "LFI",
    "Q109932430" : "REC"
}

# Override missing poisitions
PARTY_POSITIONS ={
    "Q3142484" : ["extrême gauche"] # Parti comumniste Breton
}

# Additional links
PARTY_LINKS = {
    "Q613786" : "https://fr.wikipedia.org/wiki/Europe_Écologie_Les_Verts",
    "Q23731823" : "https://fr.wikipedia.org/wiki/La_République_en_marche",
    "Q20012759" : "https://fr.wikipedia.org/wiki/Les_Républicains_(parti_français)",
    "Q111606973": "https://fr.wikipedia.org/wiki/Parti_communiste_français"
}

PARTY_REPLACED = {
    # FN => RN
    "Q107877569" : "Q205150", # Merge FN in RN
    "Q3088504" : "Q205150", # RN nouvelle calédonie
    "Q20666713" : "Q205150", # Jeanne => RN
    "Q30728539" : "Q205150", # Comité Jeanne => RN

    # UMP, PRP => LR
    "Q173152" : "Q20012759", # UMP => LR
    "Q1052584" : "Q20012759", # RPR => LR

    # PS nouvelle calédonie
    "Q3366726" : "Q170972",
    "Q3366743" : "Q170972",

    # PC
    "Q104186796" : "Q111606973"
}

# Filter out TOM parties
TOM_PARTIES = [
    "Q3419935", # Rassemblement pour la Calédonie
    "Q3133988", # Here Aia
    "Q3513932", # Tahoera
    "Q23691290", # Tapura Huiraatira
    "Q17768655", # EA Api
    "Q2827744", # Ai'a Api
    "Q39075176" # Rassemblement caledonien
]

# Position sur l'hémicycle
POSITIONS = {
    "extrême gauche": -1.0,
    'extrême droite': 1.0,
    'droite radicale': 0.9,
    'gauche radicale': -0.9,
    'droite': 0.6,
    'gauche': -0.6,
    'centrisme': 0,
    'centre gauche': -0.3,
    'centre droit': 0.3,
    'indépendance': NAN,
    'attrape-tout': NAN,
}

PARTY_COLOR = {
    "Q205150" : "#663300", # RN
    "Q109932430" : "#000", # R!
    "Q20012759" : "#000099", # LR
    "Q170972" : "#ff6699", # PS
    "Q27978402" :"#9933ff", # LFI
    "Q613786" : "#339933", # EELV
    "Q587370" : "#ff6600", # MODEM
    "Q23731823" : "#99ccff", # LREM
    "Q111606973": "#ee0000", # PC
    "Q827415" : "#ff6600", # UDF
}
LEGEND_LABELS = {
    "Q205150" : "RN", # RN
    "Q109932430" : "R!", # R!
    "Q20012759" : "LR", # LR
    "Q170972" : "PS", # PS
    "Q27978402" :"LFI", # LFI
    "Q613786" : "EELV", # EELV
    "Q587370" : "MODEM", # MODEM
    "Q23731823" : "LREM", # LREM
    "Q111606973": "PC", # PC
    "Q827415" : "UDF", # UDF
}

COLOR_LEGEND = {color: LEGEND_LABELS[id] for id, color in PARTY_COLOR.items()}

OTHER_COLOR = "lightgrey"

MIN_YEAR = 1954
MIN_BIRTH_YEAR = 1900
DEFAULT_MIN_YEAR = 1985
MAX_YEAR = datetime.today().year + 1


# Override shortnames manually
PARTY_SHORTNAMES = {
    "Q205150": "FN/RN",
    "Q20012759" : "RPR/UMP/LR",
    "Q613786" : "EELV",
    "Q109932430" : "R!"
}
DOMAIN="casier-politique.fr"
TITLE = "Casier Politique"
SUBTITLE= "Base de données des condamnations des personnalités politiques"
