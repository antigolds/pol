import re
import calendar
from datetime import date
from unidecode import unidecode

# --- utilitaires généraux ----------------------------------------------

def strip_accents(s):
    return unidecode(s)

def norm(s):
    # normalise les tirets
    return s.replace('–','-').replace('—','-')

def parse_month_name(token):
    """
    Vérifie si le token commence comme un nom ou abréviation de mois
    """
    t = strip_accents(token.lower().strip().rstrip('.'))
    t3 = t[:3]

    for i in range(1,13):
        full = strip_accents(calendar.month_name[i].lower())
        abbr = strip_accents(calendar.month_abbr[i].lower())
        if full.startswith(t) or full.startswith(t3):
            return i
        if abbr.startswith(t) or abbr.startswith(t3):
            return i
    return None

def last_day_of_month(y,m):
    return calendar.monthrange(y,m)[1]

# --- parseurs de dates --------------------------------------------------

def parse_month_year(expr):
    e = strip_accents(expr.lower().strip())

    # jour mois année
    m = re.search(r'(\d{1,2})(?:er)?\s+([a-zA-Z\.]+)\s+(\d{4})', e)
    if m:
        d = int(m.group(1))
        mon = parse_month_name(m.group(2))
        yr = int(m.group(3))
        if mon:
            dd = date(yr, mon, d)
            return (dd, dd)

    # mois année
    m = re.search(r'([a-zA-Z\.]+)\s+(\d{4})', e)
    if m:
        mon = parse_month_name(m.group(1))
        yr = int(m.group(2))
        if mon:
            start = date(yr, mon, 1)
            end = date(yr, mon, last_day_of_month(yr, mon))
            return (start, end)

    return None

def parse_simple_year(expr):
    m = re.search(r'(\d{4})', expr)
    if m:
        y = int(m.group(1))
        return (date(y,1,1), date(y,12,31))
    return None

def parse_range(expr):
    e = norm(expr)
    if '-' not in e:
        return None

    left, right = [x.strip() for x in e.split('-',1)]

    # ? - YYYY
    if left == '?' and re.search(r'\d{4}', right):
        y = int(re.search(r'\d{4}', right).group(0))
        return (None, date(y,12,31))

    # YYYY - ?
    if right == '?' and re.search(r'\d{4}', left):
        y = int(re.search(r'\d{4}', left).group(0))
        return (date(y,1,1), None)

    # YYYY - YYYY
    m1 = re.search(r'\d{4}', left)
    m2 = re.search(r'\d{4}', right)
    if m1 and m2:
        y1 = int(m1.group(0))
        y2 = int(m2.group(0))
        return (date(y1,1,1), date(y2,12,31))

    return None

def parse_relative(expr):
    e = strip_accents(expr.lower().strip())

    # depuis / à partir
    if "depui" in e or "part" in e:
        m = re.search(r'(\d{4})', e)
        if m:
            y = int(m.group(1))
            return (date(y,1,1), None)

    # jusqu'...
    if "jusq" in e:
        m = re.search(r'(\d{4})', e)
        if m:
            y = int(m.group(1))
            return (None, date(y,12,31))

    return None

def parse_parenthesis(content):
    c = content.strip()

    for parser in (parse_range, parse_month_year, parse_relative, parse_simple_year):
        r = parser(c)
        if r:
            return r

    return (None, None)

# ------------------------------------------------------------------------
#  PARSE UNE LIGNE ENTIÈRE → liste de (Qxxx, date_obj|None, date_obj|None)
# ------------------------------------------------------------------------

def parse_line(line):
    out = []
    line = norm(line)

    pattern = re.compile(r'(Q\d+)(?:\s*\(\s*([^)]+)\s*\))?')

    for m in pattern.finditer(line):
        qid = m.group(1)
        dates = m.group(2)

        if dates:
            start, end = parse_parenthesis(dates)
        else:
            start, end = (None, None)

        out.append((qid, start, end))

    return out
