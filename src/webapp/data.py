from typing import Dict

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





def get_data():
    global _data
    if _data is None:
        polit = load_politicians()
        parties = load_parties()
        _data = Data(politicians=polit, parties=parties)
    return _data
