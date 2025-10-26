from dataclasses import dataclass, field
from typing import List, Optional, Dict
from dataclasses_json import dataclass_json, config
from datetime import datetime
import json


DB_PATH = "data/out/db.json"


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



@dataclass_json
@dataclass
class Party:
    id: str
    label: str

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
class Politician:
    id: str
    name: str
    image: Optional[str] = None
    wikipedia : Optional[str] = None
    description : Optional[str] = None
    parties: Dict[str, Party] = field(default_factory=dict)
    convictions: Dict[str, Conviction] = field(default_factory=dict)
    positions: List[Position] = field(default_factory=list)# key = statement id


def parse_json(path: str=DB_PATH) :
    print("Parsing JSON")
    with open(path, "r") as f:
        dicts = json.load(f)
    return {k: Politician.from_dict(v) for k, v in dicts.items()}