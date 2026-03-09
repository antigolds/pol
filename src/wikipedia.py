from types import SimpleNamespace

import requests
import wikipediaapi
from wikipediaapi import WikipediaPageSection

from base_utils import chunk_list
from cache import cache
from config import WIKI_AGENT, CONDEMN_WORDS
from datetime import datetime

from model import Politician

LANG = "fr"
WIKI_URL = "https://fr.wikipedia.org/w/api.php"

wapi = wikipediaapi.Wikipedia(
    user_agent=WIKI_AGENT,
    language=LANG,
    extract_format=wikipediaapi.ExtractFormat.WIKI)

@cache()
def get_cat_members(cat_name):
    """List all pages members of a Wikimedia category"""

    def _rec(cat):
        res = []
        for c in cat.categorymembers.values():
            if c.ns == wikipediaapi.Namespace.CATEGORY :
                res += _rec(c)
            else:
                res += [c.title]
        return res
    cat = wapi.page(cat_name)
    return _rec(cat)


LAST_UPDATE_LIMIT=50

def get_last_update(title) :

    if isinstance(title, list):
        titles = title
    else :
        titles = [title]

    if len(titles) > LAST_UPDATE_LIMIT:
        res = []
        for chunk in chunk_list(titles, LAST_UPDATE_LIMIT):
            res += get_last_update(chunk)
        return res

    url = WIKI_URL
    params = {
        "action": "query",
        "prop": "revisions",
        "rvprop": "timestamp|user|comment",
        "titles": "|".join(titles),
        "format": "json"
    }

    if len(titles)==1:
        params.update({"rvlimit": 1})

    headers = {
        "User-Agent": WIKI_AGENT
    }

    r = requests.get(url, params=params, headers=headers)

    result = r.json()["query"]

    normalized = {item:item for item in titles}
    if "normalized" in result:
            for item in result["normalized"]:
                normalized[item["from"]] = item["to"]

    def to_date(page) :
        if "revisions" not in page:
            return None
        latest = page["revisions"][0]
        return datetime.fromisoformat(latest["timestamp"])

    res = {page["title"]: to_date(page) for  page in result["pages"].values()}

    # To list, with same order, taking into account normmization
    res = list(res[normalized[_title]] for _title in titles)

    if isinstance(title, list):
        return res
    else :
        return res[0]





def _get_section_text(section: WikipediaPageSection) :
    """There's a bug in Wikipedia API that it in section.text the congtent of the subsections """
    if len(section.sections) == 0:
        return section.text
    lines = section.text.split("\n")
    first_title = section.sections[0].title
    res = ""
    for line in lines:
        if line == first_title:
            break
        res += "\n" + line
    return res

def _extract_text(section : WikipediaPageSection, words, whole_section = True, level=0):
    """Extract text for given section only"""
    result = ""

    text = _get_section_text(section)

    if whole_section:
        match = False
        for word in words:
            if word.lower() in text.lower():
                match = True
        if match:
            result += "\n" + text

    else:
        lines = text.split("\n")
        for line in lines:
            match = False
            for word in words:
                if word.lower() in line.lower():
                    match = True
            if match:
                result += "\n" + line

    if len(result) > 0:
        title = "\n" + ("#" * level) + " " + section.title
        return title + "\n" + result
    else:
        return ""

@cache()
def get_sections(title):
    page = wapi.page(title)
    return SimpleNamespace(sections=page.sections, text=page.text)



def extract_sections(title, words=CONDEMN_WORDS, whole_section=True) :

    print("Fetching sections from wikipedia")

    page = get_sections(title)

    def _rec(section, level=1) :

        result = _extract_text(section, words, whole_section=whole_section, level=level)

        # Has subsection ? Then don't parse the text
        for sub_sec in section.sections:
            result += _rec(sub_sec, level + 1)

        return result

    return _rec(page, 1)




@cache()
def get_summary(title) :
    page = wapi.page(title)
    return page.summary


@cache()
def get_url(title) :
    page = wapi.page(title)
    return page.fullurl

@cache()
def get_wikidata_id(titre):

    url = f"https://{LANG}.wikipedia.org/w/api.php"
    params = {
        "action": "query",
        "titles": titre,
        "prop": "pageprops",
        "format": "json"
    }

    headers = {"User-Agent": WIKI_AGENT}

    response = requests.get(url, params=params, headers=headers)

    try:
        data = response.json()
    except:
        raise ValueError("invalid json ", response.text)

    pages = data["query"]["pages"]
    wikidata_id = list(pages.values())[0]["pageprops"]["wikibase_item"]

    return wikidata_id

@cache()
def get_thumbnail(title, size=400):

    url = f"https://{LANG}.wikipedia.org/w/api.php"
    params = {
        "action": "query",
        "titles": title,
        "prop": "pageimages",
        "format": "json",
        "pithumbsize" : size,
    }
    headers = {
        "User-Agent": WIKI_AGENT
    }

    r = requests.get(url, params=params, headers=headers)
    r.raise_for_status()
    data = r.json()

    pages = data.get("query", {}).get("pages", {})
    if not pages:
        return None

    page = next(iter(pages.values()))
    thumbnail = page.get("thumbnail", {})
    return thumbnail.get("source")