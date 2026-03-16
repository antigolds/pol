from pytask import task, PathNode
from pathlib import Path

from base_utils import serialize_csv, load_from_csv
from business import fetch_parties, get_convicted_list_from_wikipedia, merge_politicians
from config import OUT_PATH
from party import PARTY_FILENAME, save_parties, serialize_parties
from wikidata import get_convicted_list_from_wikidata, get_politician_metadata

OUT_FOLDER = Path(OUT_PATH)
WIKIDATA_POLITICIANS = OUT_FOLDER / 'politicians_wikidata.csv'
WIKIPEDIA_POLITICIANS = OUT_FOLDER / 'politicians_wikipedia.csv'
MERGED_POLITICIANS = OUT_FOLDER / 'politicians_merged.csv'

@task(
    id="get_politicians_wikidata",
    produces=PathNode.from_path(WIKIDATA_POLITICIANS))
def get_politicians_wikidata_task() :
    res = get_convicted_list_from_wikidata()
    res = [dict(id=key, name=val) for key, val in res.items()]
    return serialize_csv(res)

@task(
    id="get_politicians_wikipedia",
    produces=PathNode.from_path(WIKIPEDIA_POLITICIANS))
def get_politicians_wikipedia_task() :
    res = get_convicted_list_from_wikipedia()
    res = [dict(id=key, name=val) for key, val in res.items()]
    return serialize_csv(res)

@task(
    id="merge_politicians",
    kwargs={
        "wikipedia_path": PathNode.from_path(WIKIPEDIA_POLITICIANS),
        "wikidata_path": PathNode.from_path(WIKIDATA_POLITICIANS)
    },
    produces=PathNode.from_path(MERGED_POLITICIANS))
def merge_politicians_task(
        wikipedia_path:Path,
        wikidata_path:Path) :
    """
    Merge politcians from wikipedia and wikidata.
    Add metdata from wikidata and filter ony french politicians
    """

    wikipedia = load_from_csv(wikipedia_path)
    wikidata = load_from_csv(wikidata_path)

    res = merge_politicians(wikipedia, wikidata)

    # Fetch metadata from Wikidata
    res = get_politician_metadata(res)

    return serialize_csv(res)