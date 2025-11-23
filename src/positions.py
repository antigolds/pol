from model import EnrichedAffaire, Politician, Party
from config import POSITIONS
import numpy as np

def compute_party_position(party:Party):
    """Compute position of party as mean of all positions mentionned in WikiData"""

    positions = np.array(list(POSITIONS[position] for position in party.positions))
    party.position = float(np.nanmean(positions))

def compute_politician_position(politician:Politician, parties_by_id: dict[str, Party]):
    """Compute position of politician as mean of positions of party memberships"""
    parties = list(parties_by_id[member.party_id] for member in politician.memberships)
    positions = np.array(list(party.position for party in parties))
    politician.position = float(np.nanmean(positions))
