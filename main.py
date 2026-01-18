#!/usr/bin/env python
import sys

sys.path.insert(0, "./src")

from log import info, warning
import argparse
from concurrent.futures.process import ProcessPoolExecutor
from functools import partial
from wikipedia import get_last_update
from business import merge_politicians, add_metadata, process_parties, get_convicted_list_from_wikipedia
from wikidata import get_convicted_list_from_wikidata
from config import DB_PATH
from model import Politician, save_politician
from party import Parties
import os

def process_single(parties:Parties, politician : Politician, force_update=True):

    filename = f"{DB_PATH}/{politician.name}.{politician.id}.json"
    if os.path.exists(filename) and not force_update:

        if politician.last_wiki_update.timestamp() > os.path.getmtime(filename) :
            warning(f"File {filename} is outputdated compared to {politician.last_wiki_update}.")
        else:
            info(f"File {filename} already exists, skipping.")

        return

    print(f"Processing ... {politician.name}")


    add_metadata(parties, politician)
    save_politician(politician, filename)


def fetch_last_politician_updates(politicians: list[Politician]):
    last_updates = get_last_update(list(polit.name for polit in politicians))
    for polit, last_update in zip(politicians, last_updates):
        polit.last_wiki_update = last_update
    return politicians


def main(parallel=False, id=None, force=False):

    # Get from wikidata
    data_dict = get_convicted_list_from_wikidata()

    # Get from wikipedia
    wiki_dict = get_convicted_list_from_wikipedia()

    # Merge them
    politicians = merge_politicians(data_dict, wiki_dict)

    # Fetch last updates, in bulk
    politicians= fetch_last_politician_updates(politicians)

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
    parser.add_argument('--force', action='store_true')

    args = parser.parse_args()

    main(id=args.id, force=args.force)