import os

from SPARQLWrapper import SPARQLWrapper, JSON

from cache import cache
from config import PROJECT_PATH

SPARQL_PATH = os.path.join(PROJECT_PATH, "src", "sparql_queries")
WIKIDATA_ENDPOINT= "https://query.wikidata.org/sparql"


@cache()
def sparql(query_filename, **params) :

    filename = os.path.join(SPARQL_PATH, query_filename)

    print(f"Running sparql query {query_filename}")
    with open(filename) as f:
        query = f.read()

    for key, val in params.items():
        query = query.replace(key, val)

    sparql = SPARQLWrapper(WIKIDATA_ENDPOINT)
    sparql.setQuery(query)
    sparql.setReturnFormat(JSON)
    res = sparql.query().convert()["results"]["bindings"]

    # We only care about values
    return list({key:val["value"] for key, val in item.items()} for item in res)
