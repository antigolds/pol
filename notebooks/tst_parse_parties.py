#!/usr/bin/env python

from business import parse_memberships_from_infoboxes
from model import load_politicians
from party import fetch_parties, save_parties

parties = fetch_parties()
save_parties(parties)

polits = load_politicians()
parse_memberships_from_infoboxes(polits.values())


