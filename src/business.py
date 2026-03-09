import json
import re
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date
from typing import Dict, List
from urllib.parse import unquote

from dataclasses_json import dataclass_json

import wikipedia
from ai import extract_wiki_condamnation
from base_utils import _parse_id, _remove_parenthesis, _parse_date
from cache import cache
from config import ROOT_CAT, PARTY_REPLACED, ADD_LABELS, PARTY_LINKS, PARTY_SHORTNAMES, PARTY_POSITIONS, OUT_PATH
from infraction import classify_infraction
from log import warning, info, debug
from model import Politician, PartyMemberShip, EnrichedAffaire, Devise, Party
from parse_membership import parse_line
from party import Parties, save_parties
from positions import compute_politician_position, compute_party_position
from webapp.pages import politician
from wikidata import fetch_politicians_with_convictions, fetch_positions, fetch_party_memberships_from_wiki, sparql
from wikidata import filter_french_politician
from wikipedia import get_thumbnail, get_summary, get_url, extract_sections, get_cat_members, get_wikidata_id
from wme_utils import get_infobox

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



def _max_date(date1, date2) :
    if date1 is None or date2 is None :
        return None
    return max(date1, date2)

def add_party_memberships(parties : Parties, politician:Politician):
    """Add memberships from wikidata and infoboxes"""
    memberships = fetch_party_memberships_from_wiki(parties, politician.id)
    memberships += fetch_memberships_from_infoboxes(parties, politician)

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

def merge_politicians(wikidata, wikipedia)  :
    """ Retuns list <id, name>"""

    keys1 = set(wikidata.keys())
    keys2 = set(wikipedia.keys())

    intersection = keys1 & keys2
    res = dict(**wikidata)
    res.update(wikipedia)

    print("len wiki data", len(wikidata))
    print("len wikipedia", len(wikipedia))
    print("len intersection", len(intersection))
    print("len union", len(res))

    return list(dict(id=key, name=val) for key, val in res.items())


def dump_markdown(polit:Politician):
    filename = OUT_PATH + f"/markdown/{polit.id}-{polit.name}.md"
    with open(filename, "wt", encoding="utf-8") as f:
        f.write(polit.wiki_sections)

def fetch_affaires(politician: Politician):

    text = extract_sections(politician.name)
    politician.wiki_sections = text

    # Save the raw text as raw markdown
    dump_markdown(politician)

    res = extract_wiki_condamnation(politician.name, text)

    # Upgrade to enriched affaire
    affaires = list(EnrichedAffaire(**affaire.model_dump()) for affaire in res.affaires)

    # Set the output

    politician.affaires = affaires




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

def classify_infractions(politician):

    for affaire in politician.affaires:
        classify_infraction(affaire)


def fetch_metadata(politician : Politician):

    politician.image = get_thumbnail(politician.name)
    politician.description = get_summary(politician.name)

    politician.wikipedia = get_url(politician.name)
    fetch_affaires(politician)




def post_process_politician(politician: Politician, parties:Parties):

    # Cheap post process to do anyway
    add_party_memberships(parties, politician)
    compute_politician_position(politician, parties.parties)

    classify_infractions(politician)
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

def fetch_memberships_from_infoboxes(all_parties: Parties, politician: Politician) -> list[PartyMemberShip] :

    name = politician.name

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

    infobox = get_infobox(name, cache_newer_than=politician.last_wiki_update)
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


def get_convicted_list_from_wikipedia() -> Dict[str, str] :
    """
    List pages from Wikipedia of the category ROOT_CAT.
    Fetch their wikidata id and returns dict() if wikiid => wikipage

    return : Dict[id, name]
    """
    pages = get_cat_members(ROOT_CAT)
    res = {get_wikidata_id(page) : page for page in pages}

    # Filter only french politicians
    ids = list(res.keys())
    filtered_ids = set(filter_french_politician(ids))

    return {id : page for id, page in res.items() if id in filtered_ids}


GET_PARTY_LIST_QUERY= f"get_party_list.sparql"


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


        if id in PARTY_POSITIONS:
            positions = PARTY_POSITIONS[id]


        party = Party(
            id=id,
            name=name,
            shortname=shortname,
            start=start,
            end=end,
            labels=set(labels),
            logo=logo,
            positions=set(positions),
            wikipedia=list(wikipedias))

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
            party.wikipedia.insert(0, PARTY_LINKS[party.id])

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


def process_parties() -> Parties :
    "Fetcth partiesn, save them and return a Parties object"
    parties = fetch_parties()
    save_parties(parties)
    return Parties(parties)
