from collections import defaultdict
from typing import Dict

from config import DATA_PATH
from model import Party
import os
import json
import re

PARTY_FILENAME = os.path.join(DATA_PATH, "out", "parties.json")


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


def load_parties() -> Parties:
    with open(PARTY_FILENAME, "r") as f:
        data = json.load(f)
        res = {id: Party.from_dict(item) for id, item in data.items()}
        return Parties(res)








