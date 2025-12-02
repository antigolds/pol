from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date
from typing import Dict, List
from urllib.parse import unquote

import dataclasses_json
from dataclasses_json import dataclass_json
from ai import extract_wiki_condamnation
from base_utils import _parse_id, _parse_date
from cache import cache
from infraction import classify_infraction
from log import warning, info, debug
from model import Party, Politician, Conviction, Position, PartyMemberShip, EnrichedAffaire, Devise
import json
import wikipedia
import re

from parse_membership import parse_line
from party import load_parties, Parties
from positions import compute_politician_position
from sparql import sparql
from wiki import get_thumbnail, get_summary, extract_sections, get_url
from wme_utils import get_infobox

wikipedia.set_lang("fr")

GET_CONVICTIONS_QUERY = f"get_convictions.sparql"
GET_CONVICTED_LIST_QUERY = f"get_convicted_list.sparql"

GET_POSITIONS_QUERY = f"get_positions.sparql"
GET_PARTY_QUERY = f"get_party.sparql"

JSON_PATH = "data/out/db.json"


def main():
    politicians = fetch_politicians_with_convictions()

    fetch_positions(politicians)

    fetch_wikipedia(politicians)

    to_json(politicians)

    print_results(politicians)


@cache()
def _wikipedia(url) :

    print("url", url)

    id = url.split("/")[-1]
    id = unquote(id)
    id = id.replace("_", " ")

    print(f"Fetching wikipedia info for {id}")

    summary = wikipedia.summary(id, sentences=3)
    #images = wikipedia.page(id).images

    return summary, None

def fetch_wikipedia(politicians: Dict[str, Politician]) :
    for politician in politicians.values() :
        if not politician.wikipedia :
            continue

        try:
            summary, images = _wikipedia(politician.wikipedia)

            politician.description = summary
            #if images :
            #    politician.image = images[0]
        except Exception as e :
            print(f"Failed to fetch wikipedia for {politician}", e)


@cache()
def get_convicted_list_from_wikidata() :
    """
    List french politicians with convictions from wikidata. returns dict WikiID => Page.
    """
    res= sparql(GET_CONVICTED_LIST_QUERY)

    def cleanup_wikiurl(uri):
        id = _parse_id(uri)
        id = unquote(id)
        return id.replace("_", " ")

    return {_parse_id(item["person"]) : cleanup_wikiurl(item["wikipedia"]) for item in res}


def fetch_politicians_with_convictions():

    with open(GET_CONVICTIONS_QUERY) as f:
        query = f.read()

    results = cached_sparql(query)

    # Results
    politicians: Dict[str, Politician] = {}
    parties: Dict[str, Party] = {}

    print(f"NB RDF : {len(results)}")

    for result in results:
        person_id = _parse_id(result["person"])
        person_label = result["personLabel"]

        # Politician
        if person_id not in politicians:
            politicians[person_id] = Politician(
                id=person_id,
                name=person_label)
        pol = politicians[person_id]

        # Party
        if "party" in result and "partyLabel" in result:
            party_id = _parse_id(result["party"])
            party_label = result["partyLabel"]
            if party_id not in parties:
                parties[party_id] = Party(id=party_id, label=party_label)
            if party_id not in pol.parties:
                pol.parties[party_id] = parties[party_id]

        # Wikipedia
        if "wikipedia" in result :
            pol.wikipedia = result["wikipedia"]

        # Image
        if "image" in result:
            pol.image = result["image"]

        # Condamnation
        convic_id = _parse_id(result["statement"])
        if convic_id not in pol.convictions:
            pol.convictions[convic_id] = Conviction(
                id=convic_id,
                label=result.get("offenseLabel", {}),
                sources=[],
                date=result.get("date", {})
            )
        # Ajouter la source si elle n'est pas déjà présente
        source_url = result.get("source", {})
        if source_url and source_url not in pol.convictions[convic_id].sources:
            pol.convictions[convic_id].sources.append(source_url)

    return politicians

def fetch_positions(politicians: Dict[str, Politician]):
    if not politicians:
        return

    with open(GET_POSITIONS_QUERY) as f:
        sparql_query = f.read()


    # Construire la clause VALUES avec tous les IDs
    values_clause = " ".join(f"wd:{pid}" for pid in politicians.keys())

    sparql_query = sparql_query.replace("<VALUES>", values_clause)


    results = cached_sparql(sparql_query)

    print(f"Nb position results {len(results)}")

    for result in results:
        person_id = _parse_id(result["person"])
        if person_id not in politicians:
            print(f"Not found !", person_id)
            continue  # sécurité, devrait toujours être présent

        pol = politicians[person_id]

        pos_id = _parse_id(result["position"])
        pos_label = result.get("positionLabel", {}).get("value", "")
        start_date = result.get("start", {}).get("value")
        end_date = result.get("end", {}).get("value")

        position_obj = Position(
            id=pos_id,
            label=pos_label,
            start=start_date,
            end=end_date,)
        pol.positions.append(position_obj)

def to_json(politicians) :
    with open(JSON_PATH, "w") as f:
        dicts = {key: person.to_dict() for key, person in politicians.items()}
        json.dump(dicts, f, indent=2)


def print_results(politicians:Dict[str, Politician]) :
    n_convic = 0
    n_source = 0
    for polit in politicians.values():
        for conviction in polit.convictions.values():
            n_convic += 1
            n_source += len(conviction.sources)
            print(f"{polit.name}\t{conviction.date}\t{conviction.label}")

    print(f"Nb convictions: {n_convic}, Nb sources: {n_source}")

if __name__ == '__main__':
    main()

@cache()
def fetch_party_memberships_from_wiki(parties:Parties, person_id:str) -> list[PartyMemberShip]:

    results = sparql(GET_PARTY_QUERY, PERSON_ID=person_id)

    memberships = []
    for res in results:

        party_uri = res["party"]
        party_id = _parse_id(party_uri)

        if not party_id in parties.party_by_id:
            warning(f"Party {party_id} not found in list of parties")
            continue


        party = parties.party_by_id[party_id]

        memberships.append(
            PartyMemberShip(
                start=_parse_date(res.get("start", None)),
                end= _parse_date(res.get("end", None)),
                party_id=party.id,
                party_label=party.name))

    return memberships


def _max_date(date1, date2) :
    if date1 is None or date2 is None :
        return None
    return max(date1, date2)

def add_party_memberships(parties : Parties, politician:Politician):
    """Add memberships from wikidata and infoboxes"""
    memberships = fetch_party_memberships_from_wiki(parties, politician.id)
    memberships += fetch_memberships_from_infoboxes(parties, politician.name)

    # Add start/end date of parties to missing start/end membership
    for membership in memberships:
        party = parties.party_by_id[membership.party_id]
        if membership.start is None:
            membership.start = party.start
        if membership.end is None:
            membership.end = party.end

    # Merge memberships of same party
    memberships_by_party = defaultdict(list)
    for membership in memberships:
        memberships_by_party[membership.party_id].append(membership)

    res : list[PartyMemberShip] = list()

    for party_id, memberships in memberships_by_party.items():

        party = parties.party_by_id[party_id]
        mindate, maxdate = None, date(1900, 1, 1)
        for membership in memberships:
            if membership.start is not None and (mindate is None or membership.start < mindate):
                mindate = membership.start

            maxdate = _max_date(membership.end, maxdate)

        res.append(PartyMemberShip(
            start=mindate,
            end=maxdate,
            party_id=party.id,
            party_label=party.name))

    politician.memberships = res

def merge_politicians(wikidata, wikipedia) -> List[Politician]:

    keys1 = set(wikidata.keys())
    keys2 = set(wikipedia.keys())

    intersection = keys1 & keys2
    res = dict(**wikidata)
    res.update(wikipedia)

    print("len wiki data", len(wikidata))
    print("len wikipedia", len(wikipedia))
    print("len intersection", len(intersection))
    print("len union", len(res))

    res = list(Politician(id=key, name=val) for key, val in res.items())

    return res


def fetch_affaires(name):

    text = extract_sections(name)
    res = extract_wiki_condamnation(name, text)

    # Upgrade to enriched affaire
    affaires = list(EnrichedAffaire(**affaire.model_dump()) for affaire in res.affaires)

    # Classify all infractions
    for affaire in affaires:
        classify_infraction(affaire)

    return text, affaires


def months_difference(start_date, end_date, curr_date):

    def diff_in_months(d1, d2):
        """Retourne la différence en mois entre deux dates"""
        return abs((d1.year - d2.year) * 12 + (d1.month - d2.month))

    # Si curr_date est dans l'intervalle
    if (start_date is None or curr_date >= start_date) and (end_date is None or curr_date <= end_date):
        return 0

    # Si curr_date est avant l'intervalle
    if start_date is not None and curr_date < start_date:
        return diff_in_months(curr_date, start_date)

    # Si curr_date est après l'intervalle
    if end_date is not None and curr_date > end_date:
        return diff_in_months(curr_date, end_date)

    # Cas ouvert et curr_date dans l'intervalle théorique
    return 0

def get_party(politician, date):

    if len(politician.memberships) == 1:
        return politician.memberships[0].party_id, True

    candidates = list(member for member in politician.memberships if (member.start < date) and ((member.end is None) or (date < member.end)))

    if len(candidates) == 0:
        return None, True

    if len(candidates) == 1:
        return candidates[0].party_id, True

    # Sort in start order
    candidates = sorted(candidates, key=lambda member: member.start)

    # Get latest one
    return candidates[-1].party_id, False

def assign_affaires(parties: Parties, polit:Politician):

    for affaire in polit.affaires:
        party_id, sure = get_party(politician=polit, date=affaire.date_condamnation)

        if party_id is None:
            affaire.party_id = None
            affaire.party_label = None
            affaire.party_sure = True
            continue

        party = parties.party_by_id[party_id]
        affaire.party_id = party.id
        affaire.party_label = party.name
        affaire.party_sure = sure

def assign_scores(politician: Politician):
    for affaire in politician.affaires:
        affaire.score = compute_score(affaire)

def compute_score(affaire: EnrichedAffaire):
    ineligibilite_ferme = affaire.ineligibilite_total_months - affaire.ineligibilite_sursis_months
    prison_ferme = affaire.prison_total_months - affaire.prison_sursis_months
    amende_ferme = affaire.amende_total - affaire.amende_sursis

    score_ineligibilite = ineligibilite_ferme + affaire.ineligibilite_sursis_months / 4
    score_prison = prison_ferme + affaire.prison_sursis_months / 4
    score_amende = amende_ferme + affaire.amende_sursis / 4

    if affaire.amende_devise == Devise.FRANC:
        score_amende /= 6.5

    return score_prison * 3 + score_ineligibilite


def add_metadata(parties:Parties, politician : Politician):

    politician.image = get_thumbnail(politician.name)
    politician.description = get_summary(politician.name)

    add_party_memberships(parties, politician)

    compute_politician_position(politician, parties.parties)

    politician.wikipedia = get_url(politician.name)
    text, affaires = fetch_affaires(politician.name)

    politician.wiki_sections = text
    politician.affaires = affaires

    assign_affaires(parties, politician)
    assign_scores(politician)


@dataclass_json
@dataclass
class Section:
    name:str
    sections : list["Section"] = field(default_factory=list)
    fields : dict = field(default_factory=dict)


    def find_field_rec(self, search):
        searh_fields = search.lower().split()
        for field_key, val in self.fields.items():
            if all(field in field_key.lower() for field  in searh_fields) :
                return val
        for section in self.sections:
            res = section.find_field_rec(search)
            if res :
                return res
        return None


def add_links(part):
    """Add agains links within a value as a false markdown syntax [text]{url}"""
    res = part["value"]
    if not "links" in part:
        return res

    replacements = {link["text"]: link["url"] for link in part["links"] if "text" in link}

    for text, url in replacements.items():
        markdown = f"[{text}]{{{url}}}"
        res = res.replace(text, markdown)
    return res

def parse_section(data):
    """Transform wikipedia infobox triplet into usable structures"""

    name = data.get("name")
    res = Section(name=name)

    if "has_parts" in data:
        parts = data["has_parts"]
        for part in parts:
            if part["type"] == "section" :
                res.sections.append(parse_section(part))
            elif part["type"] == "field":
                value = part["value"]
                if "name" in part :
                    res.fields[part["name"]] = add_links(part)
                else:
                    res.fields[value] = None

    return res




def absorb_slash(text: str) -> str:
    """
    "A/ B" ==> "A"
    """
    pattern = re.compile(r'(\b\w+)\s*/\s*\w+', flags=re.IGNORECASE)
    return re.sub(pattern, r'\1', text)

def close_parenthesis(text: str) -> str:
    """
    fooo (bar) ==> foo(bar)
    """
    pattern = re.compile(r'\s*\(')
    return re.sub(pattern, r'(', text)


# False Markdown syntax [text]{url}
MARKDOWN_LINK_RE = re.compile(r'\[([^\]]+)\]\{([^\}]+)\}')

def fetch_memberships_from_infoboxes(all_parties: Parties, name) :

    def _replace_link(match) :
        """Lookup link"""

        text, url = match.groups()

        if url in all_parties.party_by_wikipedia :
            return all_parties.party_by_wikipedia[url].id
        else:
            warning(f"Link not found in list of parties: {url}")
            return "NOT_FOUND"

    def replace_links(text) :
        return re.sub(MARKDOWN_LINK_RE, _replace_link, text)

    def replace_keys(text: str) -> str:
        if text is None :
            return None

        def replace_labels(match):
            key = match.group(0).lower()
            parties = all_parties.parties_by_label[key]
            if len(parties) == 0 :
                warning(f"Should not happen, no mapping for {key}")
                return key
            elif len(parties) > 1 :
                warning(f"Several matches for {key} : {list(party for party in parties)}")

            return list(parties)[0]

        return re.sub(all_parties.label_pattern, replace_labels, text, flags=re.IGNORECASE)

    res = []

    infobox = get_infobox(name)
    if infobox is None:
        warning(f"No infobox found for {name}")
        return res

    infobox = parse_section(infobox)
    partis_str = infobox.find_field_rec("parti politique")

    info(f"Initial list of parties for {name} : {partis_str}")

    if partis_str is None:
        info(f"No party membership found for {name}")
        return res

    partis_str = replace_links(partis_str)
    partis_str = replace_keys(partis_str)
    partis_str = absorb_slash(partis_str)
    partis_str = close_parenthesis(partis_str)

    memberships = parse_line(partis_str)

    debug(f"Memberships :{memberships}")

    for qid, start, end in memberships:
        membership = PartyMemberShip(
            start=start,
            end=end,
            party_id=qid,
            party_label=all_parties.parties[qid].name)

        res.append(membership)

    info(f"Parsed parties for {name} : {res}")

    return res




