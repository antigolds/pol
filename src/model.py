from dataclasses import dataclass, field
from typing import List, Optional, Dict
from dataclasses_json import dataclass_json
from datetime import datetime
import json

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
    date: Optional[datetime]

@dataclass_json
@dataclass
class Position:
    id: str
    label: str
    start: Optional[datetime]
    end: Optional[datetime]

@dataclass_json
@dataclass
class Politician:
    id: str
    name: str
    parties: Dict[str, Party] = field(default_factory=dict)
    convictions: Dict[str, Conviction] = field(default_factory=dict)
    positions: List[Position] = field(default_factory=list)# key = statement id


def parse_json(path: str) :
    with open(path, "r") as f:
        dicts = json.load(f)
    return {k: Politician.from_dict(v) for k, v in dicts.items()}