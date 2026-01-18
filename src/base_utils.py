import re
from datetime import datetime

from unidecode import unidecode

from log import warning


def _parse_id(id) :
    if not "/" in id :
        return id
    else:
        return id.split("/")[-1]


def _parse_date(d):
    if not d:
        return None
    try:
        return datetime.fromisoformat(d.replace("Z", "")).date()
    except Exception:
        warning(f"Can't parse date : {d}")
        return None


def _remove_parenthesis(strval) :
    res= re.sub(r'\([^)]*\)', '', strval)
    return res.strip()


def strip_accents(s):
    return unidecode(s)

def chunk_list(lst, chunk_size):
    return [lst[i:i + chunk_size] for i in range(0, len(lst), chunk_size)]

