import wikipediaapi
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

@cache()
def extract_sections(title, words=CONDEMN_WORDS, whole_section=True) :

    print("Fetching sections from wikipedia")

    page  = wapi.page(title)

    if isinstance(words, str):
        words = [words]

    def sec_rec(section, level=1) :

        result = ""

        # Has subsection ? Then don't perse the text
        if len(section.sections) > 0 :
            for sub_sec in section.sections:
                result += sec_rec(sub_sec, level + 1)

        else:

            if whole_section :
                match = False
                for word in words:
                    if word.lower() in section.text.lower() :
                        match = True
                if match:
                    result += "\n" + section.text

            else:
                lines = section.text.split("\n")
                for line in lines :
                    match= False
                    for word in words:
                        if word.lower() in line.lower() :
                            match = True
                    if match :
                        result += "\n" + line

        if len(result) > 0 :
            title = "\n" + ("#" * level) + " " + section.title
            return title + "\n" + result
        else:
            return ""

    return sec_rec(page, 1)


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