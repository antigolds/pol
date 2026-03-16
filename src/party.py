from collections import defaultdict
from typing import Dict

from config import DATA_PATH
from model import Party
import os
import json
import re

PARTY_FILENAME = os.path.join(DATA_PATH, "out", "parties.json")


def sort_set(js_val, key=None):
    if key == "wikipedia":
        return js_val

    if isinstance(js_val, list):
        if len(js_val) > 1 and isinstance(js_val[0], str):
            return sorted(js_val)
        else:
            return list(sort_set(val for val in js_val))
    elif isinstance(js_val, dict):
        return {key:sort_set(val, key=key) for key, val in js_val.items()}
    return js_val


def serialize_parties(parties:Dict[str, Party]):

    data = {party.id: party.to_dict() for party in parties.values()}
    data = sort_set(data)
    return json.dumps(data, indent=2)


def save_parties(parties:Dict[str, Party]):
    with open(PARTY_FILENAME, "w") as f:
        f.write(serialize_parties(parties))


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


def load_parties() -> Parties:
    with open(PARTY_FILENAME, "r") as f:
        data = json.load(f)
        res = {id: Party.from_dict(item) for id, item in data.items()}
        return Parties(res)








