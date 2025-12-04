# server/gestionnaire.py
import threading
import json
import os
from typing import Optional
from tache import Tache

VALID_STATUTS = {"TODO", "DOING", "DONE"}

class GestionnaireTaches:
    def __init__(self):
        self._lock = threading.Lock()
        self._taches: dict[int, Tache] = {}
        self._next_id = 1

    def ajouter_tache(self, titre: str, description: str, auteur: str) -> Tache:
        if not titre:
            raise ValueError("titre required")
        with self._lock:
            t = Tache(self._next_id, titre, description or "", "TODO", auteur or "")
            self._taches[self._next_id] = t
            self._next_id += 1
            return t

    def supprimer_tache(self, id_: int) -> bool:
        with self._lock:
            if id_ in self._taches:
                del self._taches[id_]
                return True
            return False

    def lister_taches(self) -> list[dict]:
        with self._lock:
            return [t.to_dict() for t in sorted(self._taches.values(), key=lambda x: x.id)]

    def changer_statut(self, id_: int, statut: str) -> bool:
        if statut not in VALID_STATUTS:
            raise ValueError(f"invalid statut {statut}")
        with self._lock:
            t = self._taches.get(id_)
            if not t:
                return False
            t.statut = statut
            return True

    def trouver_tache(self, id_: int) -> Optional[dict]:
        with self._lock:
            t = self._taches.get(id_)
            return t.to_dict() if t else None

    # persistence (atomic)
    def sauvegarder(self, path: str):
        data = {"next_id": self._next_id, "taches": self.lister_taches()}
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)

    def charger(self, path: str):
        if not os.path.exists(path):
            return
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        with self._lock:
            self._taches = {}
            for item in data.get("taches", []):
                t = Tache(item["id"], item["titre"], item["description"], item["statut"], item["auteur"])
                self._taches[t.id] = t
            self._next_id = data.get("next_id", max(self._taches.keys())+1 if self._taches else 1)
