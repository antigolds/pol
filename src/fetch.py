

from typing import Dict
from SPARQLWrapper import SPARQLWrapper, JSON
from os import path
from model import Party, Politician, Conviction, Position
import json

CURR_FOLDER = path.dirname(__file__)

GET_CONVICTIONS_QUERY = f"{CURR_FOLDER}/sparql/get_convictions.sparql"
GET_POSITIONS_QUERY = f"{CURR_FOLDER}/sparql/get_positions.sparql"

WIKIDATA_ENDPOINT= "https://query.wikidata.org/sparql"
JSON_PATH = "data/out/db.json"



def _parse_id(id) :
    if not "/" in id :
        return id
    else:
        return id.split("/")[-1]

def main():
    politicians = fetch_politicians_with_convictions()

    fetch_positions(politicians)

    to_json(politicians)

    print_results(politicians)


def fetch_politicians_with_convictions():

    with open(GET_CONVICTIONS_QUERY) as f:
        query = f.read()

    sparql = SPARQLWrapper(WIKIDATA_ENDPOINT)
    sparql.setQuery(query)
    sparql.setReturnFormat(JSON)
    results = sparql.query().convert()

    # Results
    politicians: Dict[str, Politician] = {}
    parties: Dict[str, Party] = {}

    print(f"NB RDF : {len(results["results"]["bindings"])}")

    for result in results["results"]["bindings"]:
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

    print(sparql_query)

    sparql = SPARQLWrapper("https://query.wikidata.org/sparql")
    sparql.setQuery(sparql_query)
    sparql.setReturnFormat(JSON)
    results = sparql.query().convert()

    print(f"Nb position results {len(results["results"]["bindings"])}")

    for result in results["results"]["bindings"]:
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