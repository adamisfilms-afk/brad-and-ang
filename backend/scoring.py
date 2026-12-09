"""Loads the vectors once and answers rank questions. Rank 1 = the secret itself."""
import hashlib, json, os, unicodedata
from datetime import date
from functools import lru_cache
import numpy as np

DATA_DIR = os.environ.get("DATA_DIR", os.path.join(os.path.dirname(__file__), "..", "data"))
LAUNCH = date(2026, 12, 1)
SALT = os.environ.get("SECRET_SALT", "brad-or-angelina")


def fold(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c)).lower()


class Engine:
    def __init__(self):
        self.people = json.load(open(os.path.join(DATA_DIR, "people.json")))
        self.meta = json.load(open(os.path.join(DATA_DIR, "meta.json")))
        self.vecs = np.load(os.path.join(DATA_DIR, "embeddings.npy"))
        self.index = {p["id"]: i for i, p in enumerate(self.people)}
        self.secret_pool = [i for i, p in enumerate(self.people) if p.get("secret_ok")]
        self.total = len(self.people)

    # ---- game ids -> secret index (stateless, server-side only) ----
    def _pick(self, seed: str) -> int:
        h = int(hashlib.sha256(f"{SALT}:{seed}".encode()).hexdigest(), 16)
        return self.secret_pool[h % len(self.secret_pool)]

    def secret_for(self, game: str) -> int:
        if game.startswith("d-"):
            date.fromisoformat(game[2:])  # validates
            return self._pick(game)
        if game.startswith("p-") and 4 <= len(game) <= 40:
            return self._pick(game)
        raise ValueError("bad game id")

    @staticmethod
    def daily_number(d: date) -> int:
        return (d - LAUNCH).days + 1

    # ---- ranks ----
    @lru_cache(maxsize=256)
    def ranks(self, secret: int):
        sims = self.vecs @ self.vecs[secret]
        sims[secret] = 2.0  # secret always first
        order = np.argsort(-sims, kind="stable")
        rank = np.empty(self.total, dtype=np.int32)
        rank[order] = np.arange(1, self.total + 1)
        return rank, order

    def rank_of(self, secret: int, idx: int) -> int:
        return int(self.ranks(secret)[0][idx])

    def at_rank(self, secret: int, r: int) -> int:
        return int(self.ranks(secret)[1][r - 1])

    def public(self, idx: int) -> dict:
        p = self.people[idx]
        return {"id": p["id"], "display_name": p["display_name"], "occupation": p["occupation"]}
