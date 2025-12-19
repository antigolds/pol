#!/usr/bin/env python
import sys

from log import info

sys.path.insert(0, "./src")

import argparse
from concurrent.futures.process import ProcessPoolExecutor
from functools import partial

from business import merge_politicians, add_metadata, process_parties, get_convicted_list_from_wikipedia
from wikidata import get_convicted_list_from_wikidata
from config import DB_PATH
from model import Politician, save_politician
from party import Parties
import os

def process_single(parties:Parties, politician : Politician, force_update=True):

    filename = f"{DB_PATH}/{politician.name}.{politician.id}.json"
    if os.path.exists(filename) and not force_update:
        info(f"File {filename} already exists, skipping.")
        return

    print(f"Processing ... {politician.name}")


    add_metadata(parties, politician)
    save_politician(politician, filename)




def main(parallel=False, id=None, force=False):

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
            process_single(parties, polit, force_update=force)

if __name__ == '__main__':

    parser = argparse.ArgumentParser()
    parser.add_argument('--id', type=str)
    parser.add_argument('--force', action='store_true', type=bool)

    args = parser.parse_args()

    main(id=args.id, force=args.force)