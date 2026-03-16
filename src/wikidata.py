import os
import time
from collections import defaultdict
from typing import List, Dict
from urllib.error import HTTPError
from urllib.parse import unquote

from SPARQLWrapper import SPARQLWrapper, JSON, POST

from base_utils import _parse_id, _parse_date, dump_result
from cache import cache
from config import PROJECT_PATH, MIN_BIRTH_YEAR, OUT_PATH
from log import warning
from model import Politician, Party, Conviction, Position, PartyMemberShip
from party import Parties
import csv

SPARQL_PATH = os.path.join(PROJECT_PATH, "src", "sparql_queries")
WIKIDATA_ENDPOINT= "https://query.wikidata.org/sparql"


GET_CONVICTIONS_QUERY = f"get_convictions.sparql"
GET_CONVICTED_LIST_QUERY = f"get_convicted_list.sparql"
GET_POLITICIANS_METADATA = f"get_politicians_metadata.sparql"
GET_POSITIONS_QUERY = f"get_positions.sparql"
GET_PARTY_QUERY = f"get_party.sparql"


def sparql(query_filename, max_retries=5, default_wait=5, groupby=None, **params) :

    filename = os.path.join(SPARQL_PATH, query_filename)

    print(f"Running sparql query {query_filename}")
    with open(filename) as f:
        query = f.read()

    for key, val in params.items():
        query = query.replace(key, str(val))

    def do_query() :
        sparql = SPARQLWrapper(WIKIDATA_ENDPOINT)
        sparql.setQuery(query)
        sparql.setMethod(POST)
        sparql.setReturnFormat(JSON)
        res = sparql.query().convert()["results"]["bindings"]

        rows = [{k: v["value"] for k, v in item.items()} for item in res]

        # Normalize columns
        all_cols = set()
        for r in rows:
            all_cols.update(r.keys())

        for r in rows:
            for col in all_cols:
                if not col in r:
                    r[col] = None

        if not groupby:
            return rows

        grouped = defaultdict(lambda: defaultdict(set))
        for row in rows:
            key = row[groupby]
            for col, val in row.items():
                grouped[key][col].add(val)

        # Collapse singletons to scalars
        final_res = []
        for key_vals in grouped.values():
            processed = {col: list(vals)[0] if len(vals) == 1 else list(vals)
                         for col, vals in key_vals.items()}
            final_res.append(processed)

        return final_res

    for attempt in range(max_retries):
        try:
            return do_query()

        except HTTPError as e:
            # Gestion du code 429 Too Many Requests
            if e.code == 429:
                retry_after = int(e.headers.get("Retry-After", 5))
                print(f"[429] Too many request, retrying after {retry_after} sec")
                time.sleep(retry_after)
                continue
            else:
                raise
    raise("Too many attempts of too many requests")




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

    return {_parse_id(item["person"]) : cleanup_wikiurl(item["wikipedia"]) for item in res}


def get_politician_metadata(politicians: List[dict]) :

    politicians = {item["id"]: item for item in politicians}

    ids_clause = " ".join(f"wd:{id}" for id in politicians.keys())

    results = sparql(
        GET_POLITICIANS_METADATA,
        IDS=ids_clause,
        groupby="id")

    # Merge results
    for res in results:
        id =_parse_id(res["id"])
        polit = politicians[id]
        for key in res.keys():
            if key == "id":
                continue
            polit[key] = res[key]

    return list(politicians.values())





def fetch_politicians_with_convictions():

    with open(GET_CONVICTIONS_QUERY) as f:
        query = f.read()

    results = cached_sparql(query)

    # Results
    politicians: Dict[str, Politician] = {}
    parties: Dict[str, Party] = {}

    print(f"NB RDF : {len(results)}")

    for result in results:
        person_id = _parse_id(result["person"])
        person_label = result["personLabel"]

        # Politician
        if person_id not in politicians:
            politicians[person_id] = Politician(
                id=person_id,
                name=person_label)
        pol = politicians[person_id]

        # Party
        if "party" in result and "partyLabel" in result:
            party_id = _parse_id(result["party"])
            party_label = result["partyLabel"]
            if party_id not in parties:
                parties[party_id] = Party(id=party_id, label=party_label)
            if party_id not in pol.parties:
                pol.parties[party_id] = parties[party_id]

        # Wikipedia
        if "wikipedia" in result :
            pol.wikipedia = result["wikipedia"]

        # Image
        if "image" in result:
            pol.image = result["image"]

        # Condamnation
        convic_id = _parse_id(result["statement"])
        if convic_id not in pol.convictions:
            pol.convictions[convic_id] = Conviction(
                id=convic_id,
                label=result.get("offenseLabel", {}),
                sources=[],
                date=result.get("date", {})
            )
        # Ajouter la source si elle n'est pas déjà présente
        source_url = result.get("source", {})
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
        person_id = _parse_id(result["person"])
        if person_id not in politicians:
            print(f"Not found !", person_id)
            continue  # sécurité, devrait toujours être présent

        pol = politicians[person_id]

        pos_id = _parse_id(result["position"])
        pos_label = result.get("positionLabel", {}).get("value", "")
        start_date = result.get("start", {}).get("value")
        end_date = result.get("end", {}).get("value")

        position_obj = Position(
            id=pos_id,
            label=pos_label,
            start=start_date,
            end=end_date,)
        pol.positions.append(position_obj)


@cache()
def fetch_party_memberships_from_wiki(parties:Parties, person_id:str) -> list[PartyMemberShip]:

    results = sparql(GET_PARTY_QUERY, PERSON_ID=person_id)

    memberships = []
    for res in results:

        party_uri = res["party"]
        party_id = _parse_id(party_uri)

        if not party_id in parties.party_by_id:
            warning(f"Party {party_id} not found in list of parties")
            continue


        party = parties.party_by_id[party_id]

        memberships.append(
            PartyMemberShip(
                start=_parse_date(res.get("start", None)),
                end= _parse_date(res.get("end", None)),
                party_id=party.id,
                party_label=party.name))

    return memberships
