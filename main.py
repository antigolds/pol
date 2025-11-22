#!/usr/bin/env python
import sys
sys.path.insert(0, "./src")

import argparse
import json
from concurrent.futures.process import ProcessPoolExecutor
from concurrent.futures.thread import ThreadPoolExecutor
from datetime import date
from functools import partial
from typing import List

from anyio.abc import Listener
from pydantic import BaseModel

from business import get_convicted_list_from_wikidata, merge_politicians, add_metadata
from config import DB_PATH
from model import Politician, save_politician
from party import Parties, process_parties
from wiki import get_convicted_list_from_wikipedia

def process_single(parties:Parties, politician : Politician):
    print(f"Processing ... {politician.name}")

    add_metadata(parties, politician)

    filename = f"{DB_PATH}/{politician.name}.{politician.id}.json"
    save_politician(politician, filename)
    return None



def main(parallel=False, id=None):

    # Get from wikidata
    data_dict = get_convicted_list_from_wikidata()

    # Get from wikipedia
    wiki_dict = get_convicted_list_from_wikipedia()

    # Merge them
    politicians = merge_politicians(data_dict, wiki_dict)

    if id :
        politicians = list(polit for polit in politicians if polit.id == id)

    # Fetch list of parties
    parties = process_parties()

    # Add metadata in parallel
    if parallel :
        with ProcessPoolExecutor() as executor:
            executor.map(
                partial(process_single, parties),
                politicians)
    else:
        for polit in politicians:
            process_single(parties, polit)

if __name__ == '__main__':

    parser = argparse.ArgumentParser()
    parser.add_argument('--id', type=str)

    args = parser.parse_args()

    main(id=args.id)