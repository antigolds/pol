from dataclasses import dataclass, field
from math import nan
from typing import List, Optional, Dict
from dataclasses_json import dataclass_json, config
from datetime import datetime
import json

from pandas import DataFrame
from pydantic import BaseModel, Field
from enum import Enum
from datetime import date
from glob import glob
import re

from config import DB_PATH, TOM_PARTIES, INTERMEDIATE_PATH, MIN_YEAR
from log import info
import numpy as np


# Fonctions utilitaires pour sérialiser / désérialiser en ISO
def datetime_encoder(dt: datetime) -> str:
    if dt is None :
        return None
    if isinstance(dt, str):
        return dt
    return dt.isoformat()  # ISO 8601

def datetime_decoder(dt_str: str) -> datetime:
    try:
        return date.fromisoformat(dt_str)
    except ValueError as e:
        print(f"unable to parse date {dt_str}", e)
        return None

def date_decoder(dt_str: str) -> date:
    try:
        return date.fromisoformat(dt_str)
    except ValueError as e:
        print(f"unable to parse date {dt_str}", e)
        return None


dt_config = config(encoder=datetime_encoder, decoder=date_decoder)

class EtatRecours(str, Enum):
    DEFINITIF = "definitif"
    APPEL = "appel"
    CASSATION = "cassation"

class Devise(str, Enum):
    FRANC = "franc"
    EURO = "euro"

def _format_duration(months: int):
    if months % 12 == 0 :
        return f"{months // 12} ans"
    return f"{months} mois"

def format_time_sursis(total_months, sursis_months, show_ferme=True) :
    if not total_months:
        total_months = 0
    if not sursis_months:
        sursis_months = 0
    total_months = int(total_months)
    sursis_months = int(sursis_months)

    if (total_months + sursis_months) == 0:
        return None

    formatted_total = _format_duration(total_months)

    if sursis_months == 0:
        return formatted_total + (" ferme" if show_ferme else "")
    if total_months == sursis_months :
        return formatted_total + " avec sursis"

    ftot = _format_duration(total_months)
    fsur = _format_duration(sursis_months)
    return f"{ftot} (dont {fsur} avec sursis)"



class Affaire(BaseModel):

    """Classe résumant l'état actuel / final des condamnations pour cet élu et pour une affaire donnée """

    date_condamnation: date = Field(description="Date de la dernière décision jurdique sur cette affaire")
    infraction: str = Field(description="Nom juridique de l'infraction")
    titre:str = Field(description="Nom de l'affaire")
    description: str = Field(description="Courte description de l'affaire")
    prison_total_months:int = Field(description="Peine de prison totale, en mois, sursis compris", default=0)
    prison_sursis_months:int = Field(description="Peine de prison, en mois, sursis uniquement", default=0)
    amende_total: int = Field(description="Amende totale, en euros", default=0)
    amende_sursis: int = Field(description="Amende, en euros, sursis uniquement", default=0)
    amende_devise: Devise = Field(description="Devise de l'amende.", default=Devise.EURO)
    ineligibilite_total_months: int = Field(description="Inélégibilité totale, sursis compris, en mois", default=0)
    ineligibilite_sursis_months: int = Field(description="Inélégibilité totale, sursis uniquement, en mois", default=0)
    autre_peine: Optional[str] = Field(description="Autre type de peine", default=None)
    etat_recours : EtatRecours = Field(description="Eventuel recours en cours", default=EtatRecours.DEFINITIF)


    def format_prison(self):
        return format_time_sursis(self.prison_total_months, self.prison_sursis_months)

    def format_ineligibilite(self):
        return format_time_sursis(self.ineligibilite_total_months, self.ineligibilite_sursis_months, show_ferme=False)

    def format_amende(self):

        devise = "F" if self.amende_devise == Devise.FRANC else "€"
        if (self.amende_total + self.amende_sursis) == 0:
            return None
        formated_total = f"{self.amende_total}" + devise

        if self.amende_sursis == 0:
            return formated_total

        if self.amende_total == self.amende_sursis:
            return formated_total + " avec sursis"

        ftot = str(self.amende_total) + devise
        fsur = str(self.amende_sursis) + devise

        return f"{ftot} (dont {fsur} avec sursis)"

EUR_FR = 6.5

class EnrichedAffaire(Affaire) :
    """Affaire after post process"""

    author:Optional["Politician"] = None
    party_id: Optional[str] = None
    party_label: Optional[str] = None
    party : Optional["Party"] = None
    party_sure: Optional[bool] = False
    norm_infractions : List[str] = field(default_factory=list)
    score:float = nan

    @property
    def prison_ferme(self):
        return (self.prison_total_months - self.prison_sursis_months) / 12

    @property
    def prison_sursis(self):
        return (self.prison_sursis_months) / 12

    @property
    def ineligibilite_ferme(self):
        return (self.ineligibilite_total_months - self.ineligibilite_sursis_months) / 12

    @property
    def ineligibilite_sursis(self):
        return self.ineligibilite_sursis_months / 12

    @property
    def amende_ferme_eur(self):
        res = self.amende_total - self.amende_sursis
        if self.amende_devise == Devise.FRANC:
            res /= EUR_FR
        return res

    @property
    def amende_sursis_eur(self):
        if self.amende_devise == Devise.FRANC:
            return self.amende_sursis / EUR_FR
        else:
            return self.amende_sursis



class Affaires(BaseModel):
    affaires : List[Affaire] = Field(default_factory=list)


@dataclass_json
@dataclass
class Conviction:
    id: str
    label: str
    sources: List[str]
    date: Optional[datetime] = field(metadata=dt_config)

@dataclass_json
@dataclass
class Position:
    id: str
    label: str
    start: Optional[datetime] = field(metadata=dt_config)
    end: Optional[datetime] = field(metadata=dt_config)

def max_date(date1, date2) :
    """ None is considered infinity """
    if date1 is None or date2 is None :
        return None
    return max(date1, date2)

@dataclass_json
@dataclass
class Party:
    id: str
    name: str
    shortname: str
    labels: set[str]
    start: Optional[date] = field(metadata=dt_config)
    end: Optional[date] = field(metadata=dt_config)
    logo: Optional[str]=None
    wikipedia : list[str] = field(default_factory=list)
    positions: set[str] = field(default_factory=set)
    other_ids: set[str] = field(default_factory=set)
    position : float = nan


    def absorb(self, prev_party):

        self.labels = self.labels | prev_party.labels
        self.wikipedia = self.wikipedia + prev_party.wikipedia

        info(f"{self.shortname} ({self.id}) absorbe {prev_party.shortname} ({prev_party.id})")
        info(f"Wikiepdia links : {self.wikipedia}")
        
        self.positions = self.positions | prev_party.positions

        self.end = max_date(self.end, prev_party.end)
        self.start = min(self.start, prev_party.start)

        positions = np.array([self.position, prev_party.position])
        self.position = float(np.nanmean(positions))

        self.other_ids.add(prev_party.id)



@dataclass_json
@dataclass
class PartyMemberShip:
    party_id:str = None
    party_label:str = None
    party: Party = None
    start:date = None
    end:date = None


def has_sanction(affaire : Affaire):
    return (affaire.amende_total > 0) or (affaire.ineligibilite_total_months > 0) or (affaire.prison_total_months > 0)





@dataclass_json
@dataclass
class Politician:
    id: str
    name: str
    image: Optional[str] = None
    wikipedia : Optional[str] = None
    last_wiki_update : Optional[datetime] = None
    description : Optional[str] = None
    memberships: List[PartyMemberShip] = field(default_factory=list)
    wiki_sections : str = None
    affaires : List[EnrichedAffaire] = field(default_factory=list)
    position: float = nan

    @staticmethod
    def parse_dict(data):

        affaires = list(EnrichedAffaire.model_validate(item) for item in data["affaires"])

        # sort by date
        affaires  = sorted(affaires, key=lambda affaire: affaire.date_condamnation)

        return Politician(
            id=data["id"],
            name=data["name"],
            wikipedia=data["wikipedia"],
            image=data["image"],
            description=data["description"],
            memberships=list(PartyMemberShip(**item) for item in data["memberships"]),
            wiki_sections=data["wiki_sections"],
            position=data["position"],
            affaires=affaires)


    def short_description(self, max_size=500):
        sentences = self.description.split(".")
        if len(sentences) < 1 :
            return ""
        res = sentences.pop(0)
        while len(res) < max_size and len(sentences) > 0:
            res += "." + sentences.pop(0)
        return res

    #positions: List[Position] = field(default_factory=list)# key = statement id


def _dumper(obj) :
    if hasattr(obj, "to_dict"):
        return obj.to_dict()
    if isinstance(obj, BaseModel):
        return obj.model_dump()
    if isinstance(obj, date):
        return obj.isoformat()

    raise Exception(f"Can't serialize {type(obj)}")

def politican_filename(politician:Politician, intermediate:bool) :
    out = INTERMEDIATE_PATH if intermediate else DB_PATH
    return f"{out}/{politician.name}.{politician.id}.json"

def save_politician(politician:Politician, filename):
    with open(filename, "w") as f :
        json.dump(politician, f, indent=4, default=_dumper)

def _remove_parenthesis(value) :
    return re.sub(r"\(.*?\)", "", value)



def load_politician(filename, min_year=None, filter_tom=True, raw=False) :
    with open(filename, "r") as f:
        data = json.load(f)
        res = Politician.parse_dict(data)

        # Sort by date
        res.affaires = sorted(
            res.affaires,
            key=lambda affaire: affaire.date_condamnation, reverse=True)

        if raw :
            return res

        #Attach self as author in all affaires
        for affaire in res.affaires:
            affaire.author = res

        # Remove affaires without sanctions
        affaires = list(affaire for affaire in res.affaires if has_sanction(affaire))

        # Remove affaires without party
        # Skip affaires without party
        affaires = list(affaire for affaire in affaires if affaire.party_id is not None)

        # Remove affaire from tom
        if filter_tom :
            def _filter_tom(affaire) :
                if affaire.party_id in TOM_PARTIES :
                    info(f"Filtering affaire '{affaire.titre}' from '{affaire.author.name}' TOM party '{affaire.party_label}'")
                    return False
                return True
            affaires = list(affaire for affaire in affaires if _filter_tom(affaire))


        # Filter on year
        if min_year:
            affaires = list(
                affaire for affaire in affaires if affaire.date_condamnation.year >= min_year)

        res.affaires = affaires
        res.name = _remove_parenthesis(res.name)

        return res


def load_politicians(min_year=None, filter_tom=True) -> Dict[str, Politician]:
    files = glob(f"{DB_PATH}/*.json")
    res = dict()

    for filename in files:
        polit = load_politician(filename, min_year=min_year, filter_tom=filter_tom)

        # Skip politicians without remaining affaires
        if len(polit.affaires) == 0:
            info(f"Empty affaires for {polit.name}. Skipping")
            continue

        res[polit.id] = polit

    return res


def load_affaires(min_year=MIN_YEAR) -> list[EnrichedAffaire]:
    res = list(affaire for polit in load_politicians().values() for affaire in polit.affaires)
    if min_year :
        res = list(affaire for affaire in res if affaire.date_condamnation.year >= min_year)
    return res


def load_affaires_as_df(min_year=MIN_YEAR):

    affaires = load_affaires(min_year=min_year)
    res = []

    for affaire in affaires :

        item = dict()
        res.append(item)

        item["politician"] = affaire.author.name
        item["affaire"] = affaire.titre
        item["annee"] = affaire.date_condamnation.year
        item["prison_total"] = affaire.prison_total_months
        item["prison_sursis"] = affaire.prison_sursis_months
        item["amende_total"] = affaire.amende_total
        item["amende_sursis"] = affaire.amende_sursis
        item["ineligibilite_total"] = affaire.ineligibilite_total_months
        item["ineligibilite_sursis"] = affaire.ineligibilite_sursis_months
        item["party"] = affaire.party_label
        item["party_sure"] = affaire.party_sure
        item["position"] = affaire.author.position
        item["score"] = affaire.score
        item["recours"] =affaire.etat_recours

    res = DataFrame.from_dict(res)
    res["prison_ferme"] = res.prison_total - res.prison_sursis
    res["amende_ferme"] = res.amende_total - res.amende_sursis
    res["ineligibilite_ferme"] = res.ineligibilite_total - res.ineligibilite_sursis

    return res


