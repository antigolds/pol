import wikipediaapi
from wikipediaapi import WikipediaPageSection

from config import WIKI_AGENT, ROOT_CAT, CONDEMN_WORDS
from cache import cache
import requests

LANG = "fr"

wapi = wikipediaapi.Wikipedia(
    user_agent=WIKI_AGENT,
    language=LANG,
    extract_format=wikipediaapi.ExtractFormat.WIKI)

@cache()
def get_cat_members(cat_name):
    """List all pages members of a Wikimedia category"""

    def rec(cat):
        res = []
        for c in cat.categorymembers.values():
            if c.ns == wikipediaapi.Namespace.CATEGORY :
                res += get_cat_members(c)
            else:
                res += [c.title]
        return res
    cat = wapi.page(cat_name)
    return rec(cat)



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
def extract_sections(title, words=CONDEMN_WORDS, whole_section=True) :

    print("Fetching sections from wikipedia")

    page  = wapi.page(title)

    if isinstance(words, str):
        words = [words]

    def _rec(section, level=1) :

        result = _extract_text(section, words, whole_section=whole_section, level=level)

        # Has subsection ? Then don't parse the text
        for sub_sec in section.sections:
            result += _rec(sub_sec, level + 1)

        return result

    return _rec(page, 1)


@cache()
def get_convicted_list_from_wikipedia():
    """
    List pages from Wikipedia of the category ROOT_CAT.
    Fetch their wikidata id and returns dict() if wikiid => wikipage
    """
    pages = get_cat_members(ROOT_CAT)
    return {get_wikidata_id(page) : page for page in pages}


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