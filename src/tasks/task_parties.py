
from pytask import task, PathNode
from pathlib import Path

from business import fetch_parties
from party import PARTY_FILENAME, save_parties, serialize_parties


@task(
    id="get_parties",
    produces=PathNode.from_path(Path(PARTY_FILENAME)))
def get_parties() :
    """Fetch all parties and save them"""
    parties = fetch_parties()
    return serialize_parties(parties)