#!/usr/bin/env python
import sys

sys.path.insert(0, "./src")

from log import info, warning
import argparse
from concurrent.futures.process import ProcessPoolExecutor
from functools import partial
from wikipedia import get_last_update
from business import merge_politicians, fetch_metadata, process_parties, get_convicted_list_from_wikipedia, \
    post_process_politician
from wikidata import get_convicted_list_from_wikidata
from config import DB_PATH
from model import Politician, save_politician, politican_filename, load_politician
from party import Parties
import os

def process_single(parties:Parties, politician : Politician, force_update=True):

    intermediate_filename = politican_filename(politician, intermediate=True)

    if os.path.exists(intermediate_filename) and not force_update:

        if politician.last_wiki_update.timestamp() > os.path.getmtime(intermediate_filename) :
            warning(f"File {intermediate_filename} is outputdated compared to {politician.last_wiki_update}.")
        else:
            info(f"File {intermediate_filename} already exists, skipping.")

        print(f"Processing ... {politician.name}")

        fetch_metadata(politician)

        # Load from disk
        wiki_update = politician.last_wiki_update
        politician = load_politician(intermediate_filename, raw=True)
        politician.last_wiki_update = wiki_update

    else:

        # Process from the web
        fetch_metadata(politician)

    # Post process anyway
    post_process_politician(politician, parties)


    # Save to final destination
    out_filename = politican_filename(politician, intermediate=False)
    save_politician(politician, out_filename)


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