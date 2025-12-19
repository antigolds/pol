from typing import Dict

from config import MIN_YEAR
from model import load_politicians, Politician, Party
from party import load_parties, Parties

_data = None

class Data :
    def __init__(
            self,
            politicians : Dict[str, Politician],
            parties: Parties):

        self.politicians = politicians
        self.affaires = list(affaire for polit in politicians.values() for affaire in polit.affaires)
        self.parties = parties
        self.politicians_by_name = {polit.name : polit for polit in politicians.values()}
        self.politicians_by_id = {polit.id: polit for polit in politicians.values()}

        # Attach real party
        for polit in politicians.values() :
            for member in polit.memberships:
                member.party = parties.party_by_id[member.party_id]

        for affaire in self.affaires:
            if affaire.party_id :
                affaire.party = self.parties.party_by_id[affaire.party_id]


def get_data():
    global _data
    if _data is None:
        politicians = load_politicians(min_year=MIN_YEAR)
        parties = load_parties()

        # Attach real party to memebership and affaire
        _data = Data(
            politicians=politicians,
            parties=parties)
    return _data
