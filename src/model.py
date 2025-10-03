from dataclasses import dataclass, field
from typing import List, Optional, Dict
from dataclasses_json import dataclass_json

@dataclass_json
@dataclass
class Party:
    id: str
    label: str

@dataclass_json
@dataclass
class Conviction:
    wikidata_statement: str
    label: str
    sources: List[str]
    date: Optional[str]

@dataclass_json
@dataclass
class Politician:
    id: str
    nom: str
    party: Optional[Party]
    convictions: Dict[str, Conviction] = field(default_factory=dict)  # key = statement id