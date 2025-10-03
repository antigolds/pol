

from typing import Dict
from SPARQLWrapper import SPARQLWrapper, JSON
from os import path
from model import Party, Politician, Conviction
import json

CURR_FOLDER = path.dirname(__file__)
QUERY_PATH = f"{CURR_FOLDER}/query.sparql"
WIKIDATA_ENDPOINT= "https://query.wikidata.org/sparql"


def main():

    with open(QUERY_PATH) as f:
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
        person_id = result["person"]["value"]
        person_label = result["personLabel"]["value"]

        # Party
        party = None
        if "party" in result and "partyLabel" in result:
            party_id = result["party"]["value"]
            party_label = result["partyLabel"]["value"]
            if party_id not in parties:
                parties[party_id] = Party(id=party_id, label=party_label)
            party = parties[party_id]

        # Politician
        if person_id not in politicians:
            politicians[person_id] = Politician(
                id=person_id,
                nom=person_label,
                party=party
            )
        pol = politicians[person_id]

        # Condamnation
        statement_id = result["statement"]["value"]
        if statement_id not in pol.convictions:
            pol.convictions[statement_id] = Conviction(
                wikidata_statement=statement_id,
                label=result.get("offenseLabel", {}).get("value", ""),
                sources=[],
                date=result.get("date", {}).get("value")
            )
        # Ajouter la source si elle n'est pas déjà présente
        source_url = result.get("source", {}).get("value")
        if source_url and source_url not in pol.convictions[statement_id].sources:
            pol.convictions[statement_id].sources.append(source_url)

    #dicts = {key: person.to_dict() for key, person in politicians.items()}
    #print(json.dumps(dicts, indent=2))

    n_convic = 0
    n_source = 0
    for polit in politicians.values():
        for conviction in polit.convictions.values():
            n_convic += 1
            n_source += len(conviction.sources)
            print(f"{polit.nom}\t{conviction.date}\t{conviction.label}")

    print(f"Nb convictions: {n_convic}, Nb sources: {n_source}")


if __name__ == '__main__':
    main()