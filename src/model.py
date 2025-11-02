from dataclasses import dataclass, field
from typing import List, Optional, Dict
from dataclasses_json import dataclass_json, config
from datetime import datetime
import json
from pydantic import BaseModel, Field
from enum import Enum
from datetime import date
from glob import glob
import re

from zmq.sugar import device

from config import DB_PATH


# Fonctions utilitaires pour sérialiser / désérialiser en ISO
def datetime_encoder(dt: datetime) -> str:
    if dt is None :
        return None
    if isinstance(dt, str):
        return dt
    return dt.isoformat()  # ISO 8601

def datetime_decoder(dt_str: str) -> datetime:
    try:
        return datetime.fromisoformat(dt_str)
    except ValueError as e:
        print(f"unable to parse date {dt_str}", e)
        return None


dt_config = config(encoder=datetime_encoder, decoder=datetime_decoder)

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

    date_condamnation: date = Field(description="Date de la dernière décision jurdique sur cette affaire", default=None)
    infraction: str = Field(description="Nom juridique de l'infraction", default=None)
    titre:str = Field(description="Nom de l'affaire", default=None)
    description: str = Field(description="Courte description de l'affaire", default=None)
    prison_total_months:int = Field(description="Peine de prison totale, en mois, sursis compris", default=0)
    prison_sursis_months:int = Field(description="Peine de prison, en mois, sursis uniquement", default=0)
    amende_total: int = Field(description="Amende totale, en euros", default=0)
    amende_sursis: int = Field(description="Amende, en euros, sursis uniquement", default=0)
    amende_devise: Devise = Field(description="Devise de l'amende.", default=Devise.EURO)
    ineligibilite_total_months: int = Field(description="Inélégibilité totale, sursis compris, en mois", default=0)
    ineligibilite_sursis_months: int = Field(description="Inélégibilité totale, sursis uniquement, en mois", default=0)
    autre_peine: str = Field(description="Autre type de peine", default=None)
    etat_recours : EtatRecours = Field(description="Eventuel recours en cours", default=None)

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

@dataclass_json
@dataclass
class Party:
    id: str
    label: str

@dataclass_json
@dataclass
class PartyMemberShip:
    party:Party
    start:date = None
    end:date = None

@dataclass_json
@dataclass
class Politician:
    id: str
    name: str
    image: Optional[str] = None
    wikipedia : Optional[str] = None
    description : Optional[str] = None
    memberships: List[PartyMemberShip] = field(default_factory=list)
    wiki_sections : str = None
    affaires : List[Affaire] = field(default_factory=list)

    @staticmethod
    def parse_dict(data):
        return Politician(
            id=data["id"],
            name=data["name"],
            wikipedia=data["wikipedia"],
            description=data["description"],
            memberships=list(PartyMemberShip(**item) for item in data["memberships"]),
            wiki_sections=data["wiki_sections"],
            affaires=list(Affaire.model_validate(item) for item in data["affaires"]))


    def short_description(self, nb_sentences= 3):
        sentences = self.description.split(".")
        sentences = sentences[:nb_sentences]
        return ". ".join(sentences)

    #positions: List[Position] = field(default_factory=list)# key = statement id


def _dumper(obj) :
    if hasattr(obj, "to_dict"):
        return obj.to_dict()
    if isinstance(obj, BaseModel):
        return obj.model_dump()
    if isinstance(obj, date):
        return obj.isoformat()

    raise Exception(f"Can't serialize {type(obj)}")

def save_politician(politician:Politician, filename):
    with open(filename, "w") as f :
        json.dump(politician, f, indent=4, default=_dumper)

def _remove_parenthesis(value) :
    return re.sub(r"\(.*?\)", "", value)

def load_politician(filename) :
    with open(filename, "r") as f:
        data = json.load(f)
        res = Politician.parse_dict(data)
        res.name = _remove_parenthesis(res.name)
        return res



def load_data() :
    files = glob(f"{DB_PATH}/*.json")
    res = dict()

    for filename in files:
        polit = load_politician(filename)
        res[polit.name] = polit

    return res

