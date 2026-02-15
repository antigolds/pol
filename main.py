#!/usr/bin/env python
import sys
from dataclasses import dataclass
from enum import Enum, StrEnum

sys.path.insert(0, "./src")

from log import info, warning, error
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

class Update(StrEnum):
    IGNORE = "ignore"
    FORCE = "force"
    NORMAL = "normal"



def _process_intermediate(politician : Politician, update:Update) :

    intermediate_filename = politican_filename(politician, intermediate=True)

    def _load():
        nonlocal politician, intermediate_filename
        wiki_update = politician.last_wiki_update
        politician = load_politician(intermediate_filename, raw=True)
        politician.last_wiki_update = wiki_update
        return politician

    if os.path.exists(intermediate_filename):

        if update == Update.IGNORE:
            info("Ignoring updates, loading existing file")
            return _load()
        elif update == Update.FORCE:
            info("Forced update")
        elif politician.last_wiki_update.timestamp() < os.path.getmtime(intermediate_filename):
            info(f"File {intermediate_filename} already exists, loading it.")
            # Load from disk
            return _load()
        else:
            warning(f"File {intermediate_filename} exist but it outdated compared to {politician.last_wiki_update}.")
    else:
        info(f"No intermediate file found. {intermediate_filename}")

    print(f"Fetching remote data for ... {politician.name}")

    # Process from the web
    fetch_metadata(politician)
    save_politician(politician, intermediate_filename)

    return politician

def _process_single(parties:Parties, politician : Politician, update:Update) :

    politician = _process_intermediate(politician, update=update)

    # Post process anyway
    post_process_politician(politician, parties)


    # Save to final destination
    out_filename = politican_filename(politician, intermediate=False)
    save_politician(politician, out_filename)


def process_single(
        parties:Parties,
        politician : Politician,
        update:Update):
    try:
        _process_single(parties, politician, update=update)
    except Exception as e:
        error(f"Error processing {politician.name} : {e}")

def fetch_last_politician_updates(politicians: list[Politician]):
    last_updates = get_last_update(list(polit.name for polit in politicians))
    for polit, last_update in zip(politicians, last_updates):
        polit.last_wiki_update = last_update
    return politicians


def main(parallel=False, id=None, update=Update.NORMAL):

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
            process_single(
                parties, polit,
                update=update)

if __name__ == '__main__':

    parser = argparse.ArgumentParser()
    parser.add_argument('--id', type=str)
    parser.add_argument('--update', type=Update, choices=[Update.NORMAL, Update.FORCE, Update.IGNORE], default=Update.IGNORE)

    args = parser.parse_args()

    main(
        id=args.id,
        update=args.update)