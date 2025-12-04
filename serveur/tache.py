
from dataclasses import dataclass, asdict

@dataclass
class Tache:
    id: int
    titre: str
    description: str
    statut: str  # "TODO"|"DOING"|"DONE"
    auteur: str

    def to_dict(self):
        return asdict(self)
