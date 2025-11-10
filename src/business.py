

from typing import Dict, List
from SPARQLWrapper import SPARQLWrapper, JSON
from os import path
from urllib.parse import unquote

from ai import extract_wiki_condamnation
from cache import cache
from model import Party, Politician, Conviction, Position, PartyMemberShip
import json
import wikipedia
from datetime import datetime

from wiki import get_thumbnail, get_summary, extract_sections, get_url

wikipedia.set_lang("fr")


CURR_FOLDER = path.dirname(__file__)

GET_CONVICTIONS_QUERY = f"{CURR_FOLDER}/sparql/get_convictions.sparql"
GET_CONVICTED_LIST_QUERY = f"{CURR_FOLDER}/sparql/get_convicted_list.sparql"
GET_POSITIONS_QUERY = f"{CURR_FOLDER}/sparql/get_positions.sparql"
GET_PARYY_QUERY = f"{CURR_FOLDER}/sparql/get_party.sparql"

WIKIDATA_ENDPOINT= "https://query.wikidata.org/sparql"
JSON_PATH = "data/out/db.json"


def _parse_id(id) :
    if not "/" in id :
        return id
    else:
        return id.split("/")[-1]

def _parse_date(d):
    if not d:
        return None
    try:
        return datetime.fromisoformat(d.replace("Z", "")).date()
    except Exception:
        return None

def main():
    politicians = fetch_politicians_with_convictions()

    fetch_positions(politicians)

    fetch_wikipedia(politicians)

    to_json(politicians)

    print_results(politicians)


@cache()
def _wikipedia(url) :

    print("url", url)

    id = url.split("/")[-1]
    id = unquote(id)
    id = id.replace("_", " ")

    print(f"Fetching wikipedia info for {id}")

    summary = wikipedia.summary(id, sentences=3)
    #images = wikipedia.page(id).images

    return summary, None

def fetch_wikipedia(politicians: Dict[str, Politician]) :
    for politician in politicians.values() :
        if not politician.wikipedia :
            continue

        try:
            summary, images = _wikipedia(politician.wikipedia)

            politician.description = summary
            #if images :
            #    politician.image = images[0]
        except Exception as e :
            print(f"Failed to fetch wikipedia for {politician}", e)

@cache()
def sparql(query_filename, **params) :

    with open(query_filename) as f:
        query = f.read()

    for key, val in params.items():
        query = query.replace(key, val)

    sparql = SPARQLWrapper(WIKIDATA_ENDPOINT)
    sparql.setQuery(query)
    sparql.setReturnFormat(JSON)
    return sparql.query().convert()["results"]["bindings"]

@cache()
def get_convicted_list_from_wikidata() :
    """
    List french politicians with convictions from wikidata. returns dict WikiID => Page.
    """
    res= sparql(GET_CONVICTED_LIST_QUERY)

    def cleanup_wikiurl(uri):
        id = _parse_id(uri)
        id = unquote(id)
        return id.replace("_", " ")

    return {_parse_id(item["person"]["value"]) : cleanup_wikiurl(item["wikipedia"]["value"]) for item in res}

    print(res)

def fetch_politicians_with_convictions():

    with open(GET_CONVICTIONS_QUERY) as f:
        query = f.read()

    results = cached_sparql(query)

    # Results
    politicians: Dict[str, Politician] = {}
    parties: Dict[str, Party] = {}

    print(f"NB RDF : {len(results)}")

    for result in results:
        person_id = _parse_id(result["person"]["value"])
        person_label = result["personLabel"]["value"]

        # Politician
        if person_id not in politicians:
            politicians[person_id] = Politician(
                id=person_id,
                name=person_label)
        pol = politicians[person_id]

        # Party
        if "party" in result and "partyLabel" in result:
            party_id = _parse_id(result["party"]["value"])
            party_label = result["partyLabel"]["value"]
            if party_id not in parties:
                parties[party_id] = Party(id=party_id, label=party_label)
            if party_id not in pol.parties:
                pol.parties[party_id] = parties[party_id]

        # Wikipedia
        if "wikipedia" in result :
            pol.wikipedia = result["wikipedia"]["value"]

        # Image
        if "image" in result:
            pol.image = result["image"]["value"]

        # Condamnation
        convic_id = _parse_id(result["statement"]["value"])
        if convic_id not in pol.convictions:
            pol.convictions[convic_id] = Conviction(
                id=convic_id,
                label=result.get("offenseLabel", {}).get("value", ""),
                sources=[],
                date=result.get("date", {}).get("value")
            )
        # Ajouter la source si elle n'est pas déjà présente
        source_url = result.get("source", {}).get("value")
        if source_url and source_url not in pol.convictions[convic_id].sources:
            pol.convictions[convic_id].sources.append(source_url)

    return politicians

def fetch_positions(politicians: Dict[str, Politician]):
    if not politicians:
        return

    with open(GET_POSITIONS_QUERY) as f:
        sparql_query = f.read()


    # Construire la clause VALUES avec tous les IDs
    values_clause = " ".join(f"wd:{pid}" for pid in politicians.keys())

    sparql_query = sparql_query.replace("<VALUES>", values_clause)


    results = cached_sparql(sparql_query)

    print(f"Nb position results {len(results)}")

    for result in results:
        person_id = _parse_id(result["person"]["value"])
        if person_id not in politicians:
            print(f"Not found !", person_id)
            continue  # sécurité, devrait toujours être présent

        pol = politicians[person_id]

        pos_id = _parse_id(result["position"]["value"])
        pos_label = result.get("positionLabel", {}).get("value", "")
        start_date = result.get("start", {}).get("value")
        end_date = result.get("end", {}).get("value")

        position_obj = Position(
            id=pos_id,
            label=pos_label,
            start=start_date,
            end=end_date,)
        pol.positions.append(position_obj)

def to_json(politicians) :
    with open(JSON_PATH, "w") as f:
        dicts = {key: person.to_dict() for key, person in politicians.items()}
        json.dump(dicts, f, indent=2)


def print_results(politicians:Dict[str, Politician]) :
    n_convic = 0
    n_source = 0
    for polit in politicians.values():
        for conviction in polit.convictions.values():
            n_convic += 1
            n_source += len(conviction.sources)
            print(f"{polit.name}\t{conviction.date}\t{conviction.label}")

    print(f"Nb convictions: {n_convic}, Nb sources: {n_source}")

if __name__ == '__main__':
    main()

@cache()
def fetch_party_memberships(person_id) :

    results = sparql(GET_PARYY_QUERY, PERSON_ID=person_id)

    memberships = []
    for res in results:
        party_uri = res["party"]["value"]
        party_id = party_uri.split("/")[-1]
        party_label = res.get("partyLabel", {}).get("value", "")
        start_raw = res.get("start", {}).get("value")
        end_raw = res.get("end", {}).get("value")

        start = _parse_date(start_raw)
        end = _parse_date(end_raw)

        memberships.append(
            PartyMemberShip(
                start=start,
                end=end,
                party=Party(id=party_id, label=party_label)))

    return memberships


def merge_politicians(wikidata, wikipedia) -> List[Politician]:

    keys1 = set(wikidata.keys())
    keys2 = set(wikipedia.keys())

    intersection = keys1 & keys2
    res = dict(**wikidata)
    res.update(wikipedia)

    print("len wiki data", len(wikidata))
    print("len wikipedia", len(wikipedia))
    print("len intersection", len(intersection))
    print("len union", len(res))

    res = list(Politician(id=key, name=val) for key, val in res.items())

    return res

@cache()
def fetch_affaires(name):

    text = extract_sections(name)
    affaires = extract_wiki_condamnation(name, text)

    return text, affaires.affaires



def add_metadata(politician : Politician):

    politician.image = get_thumbnail(politician.name)
    politician.description = get_summary(politician.name)
    politician.memberships = fetch_party_memberships(politician.id)
    politician.wikipedia = get_url(politician.name)
    text, affaires = fetch_affaires(politician.name)
    politician.wiki_sections = text
    politician.affaires = affaires

