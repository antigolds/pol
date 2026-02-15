from langchain.agents import create_agent
from langchain_openai import ChatOpenAI
from setuptools.unicode_utils import try_encode

from cache import cache
from config import AI_TOKEN, AI_ENDPOINT, AI_MODEL
from langchain.agents.structured_output import ToolStrategy

from log import debug
from model import Affaires, Affaire

_llm = None


PROMPT_COMMON = """
* La date
* Le nom juridique de l'infraction (au sens nomenclature NATINF)
* Les peines (prison, inéligibilité, amende et autres), total et sursis 
* L'affaire éventuelle à laquelle appartient cette condamnation

Compile les différents jugements / appels d'une même affaire dans une unique instance "Affaire" 
et inscris y le dernier état des condamnations. Ne fournis que les peines restantes.
Attache l'état du dernier appel en cours (definitif, appel, cassation).

Laisse les infos inconnues / non mentionée à None/null.

Traite distinctement les sursis pour la peine de prison, d'inéligibilité et l'amende. Ne considère un sursi de l'une de 
ces condamantions que si elle lui est explicitement rattachée. Ainsi dans 'une peine de 3 ans de prison avec 1 an d'inéligibilité et 3000€ d'amende' : 
la peine d'inéligibilité et l'amende sont fermes.

N'inclue que les condamnations pour laquelle l'élu ({WHO}) est auteur (pas victime ou témoin, ...) 

Supprime toute affaire pour laquelle la personnalité a été totalement acquitée ou pas encore condamnée.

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


@cache()
def extract_wiki_condamnation(who, text) -> Affaires:
    """Parse wiki text and extract several affaire"""
    print(f"Extracting affaires with AI for {who}")

    prompt = PROMPT_WIKI.format(WHO=who)

    debug(prompt)
    return call_agent(prompt=prompt, out_format=Affaires, text=text)

@cache()
def extract_article_condamnation(who, text) -> Affaire:
    """Parse several articles and extract single affaire"""

    prompt = PROMPT_ARTICLES.format(WHO=who)
    return call_agent(prompt=prompt, out_format=Affaire, text=text)