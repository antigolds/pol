from typing import List

from babel.messages.pofile import read_po
from cachier import cachier
from langchain.agents import create_agent
from langchain_openai import ChatOpenAI
from config import AI_TOKEN, AI_ENDPOINT, AI_MODEL
from pydantic import BaseModel, Field
from langchain.agents.structured_output import ToolStrategy
from datetime import date
from enum import Enum

_llm = None


PROMPT_COMMON = """
* La date
* Le motif juridique de la condamnation
* Les peines (prison, inéligibilité, amende et autres), total et sursis 
* L'affaire éventuelle à laquelle appartient cette condamnation

Compile les différents jugements / appels d'une même affaire dans une unique instance "Affaire" 
et inscris y le dernier état des condamnaations. Ne fournis que les peines restantes.
Attache l'état du dernier appel en cours (definitif, appel, cassation).

Lisse les infos inconnues / non mentionée à None/null.

Supprime toute affaire pour lequel la personnalité a été totalement acquitée ou pas encore condamnée.

Renvoie le tout sous forme structurée.

================================================================
"""

PROMPT_WIKI="""
Le message qui suit est un extrait de la fiche Wikipedia de {WHO}, 
contenant uniquement les parties mentionnant des condamnations (contenant le terme 'condamn').  

Tu dois extraire la liste exhaustive des condamnations de cet élu et fournir :""" + PROMPT_COMMON

PROMPT_ARTICLES="""
Le text suivant compile des articles de presse en rapport à une affaire juridique concernant {WHO}. 
Tu dois extraire la liste des condamnations de cet élu et fournir :""" + PROMPT_COMMON


class EtatRecours(str, Enum):
    DEFINITIF = "definitif"
    APPEL = "appel"
    CASSATION = "cassation"

class Affaire(BaseModel):

    """Classe résumant l'état actuel / final des condamnations pour cet élu et pour une affaire donnée """

    date_condamnation: date = Field(description="Date de la dernière décision jurdique sur cette affaire", default=None)
    infraction: str = Field(description="Nom juridique de l'infraction", default=None)
    titre:str = Field(description="Nom de l'affaire", default=None)
    description: str = Field(description="Courte description de l'affaire", default=None)
    prison_total_months:int = Field(description="Peine de prison totale, en mois, sursis compris", default=None)
    prison_sursis_months:int = Field(description="Peine de prison, en mois, sursis uniquement", default=None)
    amende_total: int = Field(description="Amende totale, en euros", default=None)
    amende_sursis: int = Field(description="Amende, en euros, sursis uniquement", default=None)
    ineligibilite_total_months: int = Field(description="Inélégibilité totale, sursis compris, en mois", default=None)
    ineligibilite_sursis_months: int = Field(description="Inélégibilité totale, sursis uniquement, en mois", default=None)
    autre_peine: str = Field(description="Autre type de peine", default=None)
    etat_recours : EtatRecours = Field(description="Eventuel recours en cours", default=None)

class Affaires(BaseModel):
    condamnations : List[Affaire] = Field(default_factory=list)


def get_llm():

    global _llm

    if _llm is None:

        _llm = ChatOpenAI(
            model = AI_MODEL,
            api_key = AI_TOKEN,
            base_url = AI_ENDPOINT)

    return _llm

def call_agent(prompt, out_format, text) :

    agent = create_agent(
            model = get_llm(),
            system_prompt = prompt,
            response_format = ToolStrategy(out_format))

    res = agent.invoke({
        "messages": [
            {"role": "user",
             "content": text}]
    })

    return res["structured_response"]


@cachier()
def extract_wiki_condamnation(who, text) -> Affaires:

    """Parse wiki text and extract several affaire"""

    prompt = PROMPT_WIKI.format(WHO=who)
    return call_agent(prompt=prompt, out_format=Affaires, text=text)

@cachier()
def extract_article_condamnation(who, text) -> Affaire:
    """Parse several articles and extract single affaire"""

    prompt = PROMPT_ARTICLES.format(WHO=who)
    return call_agent(prompt=prompt, out_format=Affaire, text=text)