import json
from concurrent.futures.process import ProcessPoolExecutor
from concurrent.futures.thread import ThreadPoolExecutor
from datetime import date
from typing import List

from anyio.abc import Listener
from pydantic import BaseModel

from business import get_convicted_list_from_wikidata, merge_politicians, add_metadata
from config import DB_PATH
from model import Politician, save_politician
from wiki import get_convicted_list_from_wikipedia
from wme_utils import get_infobox


def process_single(politician : Politician):
    print(f"Processing ... {politician.name}")
    add_metadata(politician)

    #get_infobox(politician.name)

    filename = f"{DB_PATH}/{politician.name}.{politician.id}.json"
    save_politician(politician, filename)
    return None



def main(parallel=True):

    # Get from wikidata
    data_dict = get_convicted_list_from_wikidata()

    # Get from wikipedia
    wiki_dict = get_convicted_list_from_wikipedia()

    # Merge them
    politicians = merge_politicians(data_dict, wiki_dict)

    # Add metadata in parallel
    if parallel :
        with ProcessPoolExecutor() as executor:
            executor.map(process_single, politicians)
    else:
        for polit in politicians:
            process_single(polit)

if __name__ == '__main__':
    main()