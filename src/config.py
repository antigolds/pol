import os

from dotenv import load_dotenv
from os import environ

load_dotenv()

WIKI_AGENT = "Crapulopedia (raph@rjo.name)"
ROOT_CAT = "Catégorie:Personnalité_politique_condamnée_à_une_peine_d'inéligibilité_en_France"
CONDEMN_WORDS = ['condamn', 'appel', 'cassation', 'relax']
AI_ENDPOINT = os.environ.get("AI_ENDPOINT")
AI_TOKEN = os.environ.get("AI_TOKEN")
AI_MODEL = os.environ.get("AI_MODEL")

DB_PATH = f"./data/out/politicians/"