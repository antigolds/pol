from collections import defaultdict
from typing import Dict
from urllib.parse import unquote

from log import info, warning
from positions import compute_party_position
from sparql import sparql
from base_utils import _parse_id, _parse_date, _remove_parenthesis
from config import DATA_PATH, ADD_LABELS, PARTY_REPLACED, PARTY_SHORTNAMES, PARTY_LINKS
from model import Party
import os
import json
import re

GET_PARTY_LIST_QUERY= f"get_party_list.sparql"
PARTY_FILENAME = os.path.join(DATA_PATH, "out", "parties.json")

def fetch_parties() -> dict[str, Party]:

    items =  sparql(GET_PARTY_LIST_QUERY)
    res : Dict[str, Party] = dict()

    # key is replaced by value
    replaced = PARTY_REPLACED.copy()

    for item in items :

        id = _parse_id(item["party"])
        name = item['partyLabel']
        labels = [name]
        logo = item.get("logo", None)

        if "partyAltLabel" in item:
            alt_labels = item['partyAltLabel'].split(",")
            alt_labels = list(_remove_parenthesis(alt) for alt in alt_labels)
            labels += alt_labels


        if id in ADD_LABELS :
            labels.append(ADD_LABELS[id])

        # Keep track of replacements
        if "replaces" in item :
            key = _parse_id(item["replaces"])
            replaced[key] = id
        if "replacedBy" in item:
            replaced[id] =  _parse_id(item["replacedBy"])

        start = _parse_date(item["inception"])
        end = None if not "dissolution" in item else _parse_date(item["dissolution"])

        wikipedias = list()
        if "wikipedia" in item :
            wikipedias = [unquote(item['wikipedia'])]


        sorted_labels = list(sorted(labels, key=lambda val: len(val)))
        shortname = sorted_labels[0]

        # Positions
        positions = item["positions"]
        if positions:
            positions = list(position.strip() for position in item["positions"].split(","))
        else:
            positions = []

        party = Party(
            id=id,
            name=name,
            shortname=shortname,
            start=start,
            end=end,
            labels=labels,
            logo=logo,
            positions=positions,
            wikipedia=wikipedias)

        res[party.id] = party

    # Sort party by date
    res = dict(sorted(res.items(), key=lambda item: item[1].start))

    # Inverse list of replacements
    replaces = defaultdict(list)
    for key, val in replaced.items():
        replaces[val].append(key)

    # Compute position
    for party in res.values():
        compute_party_position(party)

        # Add links
        if party.id in PARTY_LINKS :
            party.wikipedia.append(PARTY_LINKS[party.id])

    # Merge parties
    for party in list(res.values()) :

        if not party.id in replaces:
            continue

        for replaced_id in replaces[party.id]:

            if not replaced_id in res :
                warning(f"Party {replaced_id} not found")
                continue

            replaced_party : Party = res[replaced_id]

            info(f"Merging {replaced_party.name} into {party.name}")
            party.absorb(replaced_party)

            del res[replaced_party.id]




    # Manually override shortnames
    for id, shortname in PARTY_SHORTNAMES.items() :
        res[id].shortname = shortname

    return res

def save_parties(parties:Dict[str, Party]):

    data = {party.id: party.to_dict() for party in parties.values()}
    with open(PARTY_FILENAME, "w") as f:
        json.dump(data, f, indent=2)


class Parties:
    def __init__(self, parties : Dict[str, Party]):
        self.parties = parties

        self.parties_by_label = defaultdict(set)

        self.party_by_id = parties.copy() # With alternat ids

        self.party_by_wikipedia = dict()

        for party in parties.values():
            for label in party.labels:
                self.parties_by_label[label.lower()].add(party.id)
            for wiki in party.wikipedia:
                self.party_by_wikipedia[wiki] = party
            for id in party.other_ids:
                self.party_by_id[id] = party

        self.label_pattern = r'(?<!\w)(' + '|'.join(re.escape(cle) for cle in self.parties_by_label.keys()) + r')(?!\w)'

def process_parties() -> Parties :
    "Fetcth partiesn, save them and return a Parties object"
    parties = fetch_parties()
    save_parties(parties)
    return Parties(parties)

def load_parties() -> Parties:
    with open(PARTY_FILENAME, "r") as f:
        data = json.load(f)
        res = {id: Party.from_dict(item) for id, item in data.items()}
        return Parties(res)


if __name__ == '__main__':
    process_parties()







