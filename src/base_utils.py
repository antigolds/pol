import re
from datetime import datetime

from six import StringIO
from unidecode import unidecode

from log import warning
import csv
import sys
import traceback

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

def _sort_list_of_dict(items:list[dict]):
    if not items:
        return []

    keys = list(items[0].keys())
    return sorted(items, key=lambda d: tuple(d.get(k) for k in keys))

def serialize_csv(items: list[dict]) -> str:
    res = StringIO()

    items = _sort_list_of_dict(items)

    writer = csv.DictWriter(res, fieldnames=items[0].keys())
    writer.writeheader()
    writer.writerows(items)
    return res.getvalue()
    return _sort_list_of_dict(res)

def dump_result(outfile,  items):
    with open(outfile, "w") as f:
        f.write(serialize_csv(items))

def load_from_csv(filename) :
    with open(str(filename), "r") as f:
        reader = csv.DictReader(f)
        return list(reader)


def get_error_line() :
    exc_type, exc_value, exc_traceback = sys.exc_info()
    tb = traceback.extract_tb(exc_traceback)
    last_trace = tb[-1]
    filename = last_trace.filename
    line_number = last_trace.lineno
    return str(tb)
    return f"{filename}:{line_number}"

