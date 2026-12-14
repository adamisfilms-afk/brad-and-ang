"""Loads the vectors once and answers rank questions. Rank 1 = the secret itself.

Ranks are computed only among people of the same gender as the secret: a male
secret is played against men only (anchor: Brad Pitt), a female one against
women only (anchor: Angelina Jolie)."""
import hashlib, json, os, unicodedata
from datetime import date, datetime, timezone
from functools import lru_cache
import numpy as np

DATA_DIR = os.environ.get("DATA_DIR", os.path.join(os.path.dirname(__file__), "data"))
LAUNCH = date(2026, 12, 1)
SALT = os.environ.get("SECRET_SALT", "brad-or-angelina")
# Era adjustment: score = cosine + ERA_WEIGHT * max(0, 1 - |birth-year gap| / ERA_SPAN).
# Contemporaries get up to +ERA_WEIGHT; people ERA_SPAN+ years apart get nothing.
# Tuned on Barkley / Pitt / Streep / Henry / Obama: 0.05 fixes era mix-ups, 0.08 starts to overdo it.
ERA_WEIGHT = float(os.environ.get("ERA_WEIGHT", "0.05"))
ERA_SPAN = float(os.environ.get("ERA_SPAN", "40"))

NATIONALITY = {
    "United States": "American", "United Kingdom": "British", "France": "French", "Germany": "German",
    "Italy": "Italian", "Japan": "Japanese", "Russia": "Russian", "Spain": "Spanish", "Brazil": "Brazilian",
    "Poland": "Polish", "Sweden": "Swedish", "Austria": "Austrian", "Argentina": "Argentine",
    "Ukraine": "Ukrainian", "Netherlands": "Dutch", "Canada": "Canadian", "China": "Chinese",
    "Hungary": "Hungarian", "Belgium": "Belgian", "India": "Indian", "Czechia": "Czech",
    "Switzerland": "Swiss", "Turkey": "Turkish", "Israel": "Israeli", "Romania": "Romanian",
    "Denmark": "Danish", "Egypt": "Egyptian", "Mexico": "Mexican", "Greece": "Greek",
    "Australia": "Australian", "Norway": "Norwegian", "Croatia": "Croatian", "Serbia": "Serbian",
    "Finland": "Finnish", "South Korea": "South Korean", "Iran": "Iranian", "Portugal": "Portuguese",
    "Bosnia and Herzegovina": "Bosnian", "Ireland": "Irish", "Uruguay": "Uruguayan", "Cuba": "Cuban",
    "Vietnam": "Vietnamese", "Algeria": "Algerian", "Chile": "Chilean", "Colombia": "Colombian",
    "Lebanon": "Lebanese", "Slovakia": "Slovak", "Bulgaria": "Bulgarian", "South Africa": "South African",
    "Georgia": "Georgian", "Azerbaijan": "Azerbaijani", "Morocco": "Moroccan", "Iraq": "Iraqi",
    "North Korea": "North Korean", "Belarus": "Belarusian", "Latvia": "Latvian", "Hong Kong": "Hong Kong",
    "Saudi Arabia": "Saudi", "Syria": "Syrian", "New Zealand": "New Zealand", "Nigeria": "Nigerian",
    "Jamaica": "Jamaican", "Venezuela": "Venezuelan", "Peru": "Peruvian", "Pakistan": "Pakistani",
    "Philippines": "Filipino", "Indonesia": "Indonesian", "Taiwan": "Taiwanese", "Thailand": "Thai",
    "Slovenia": "Slovenian", "Lithuania": "Lithuanian", "Estonia": "Estonian", "Kazakhstan": "Kazakh",
    "Armenia": "Armenian", "Tunisia": "Tunisian", "Senegal": "Senegalese", "Cameroon": "Cameroonian",
    "Ghana": "Ghanaian", "Ivory Coast": "Ivorian", "Kenya": "Kenyan", "Ethiopia": "Ethiopian",
    "Iceland": "Icelandic", "Luxembourg": "Luxembourgish", "Montenegro": "Montenegrin",
    "North Macedonia": "Macedonian", "Albania": "Albanian", "Moldova": "Moldovan", "Palestine": "Palestinian",
    "Jordan": "Jordanian", "Libya": "Libyan", "Afghanistan": "Afghan", "Bangladesh": "Bangladeshi",
    "Sri Lanka": "Sri Lankan", "Malaysia": "Malaysian", "Singapore": "Singaporean", "Ecuador": "Ecuadorian",
    "Paraguay": "Paraguayan", "Bolivia": "Bolivian", "Puerto Rico": "Puerto Rican", "Panama": "Panamanian",
    "Dominican Republic": "Dominican", "Costa Rica": "Costa Rican", "Barbados": "Barbadian",
    "Trinidad and Tobago": "Trinidadian",
}


def fold(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c)).lower()


class Engine:
    def __init__(self):
        self.people = json.load(open(os.path.join(DATA_DIR, "people.json")))
        self.meta = json.load(open(os.path.join(DATA_DIR, "meta.json")))
        self.vecs = np.load(os.path.join(DATA_DIR, "embeddings.npy"))
        self.index = {p["id"]: i for i, p in enumerate(self.people)}
        self.gender = [p.get("gender") for p in self.people]
        self.birth = np.array([p["birth"] if p.get("birth") is not None else np.nan for p in self.people])
        self.by_gender = {g: np.array([i for i, x in enumerate(self.gender) if x == g]) for g in ("M", "F")}
        self.secret_pool = [i for i, p in enumerate(self.people) if p.get("secret_ok") and self.gender[i] in ("M", "F")]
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

    # ---- ranks (within the secret's gender) ----
    @lru_cache(maxsize=256)
    def ranks(self, secret: int):
        """Returns (rank, order): rank[i] is i's rank (0 = other gender, not playable);
        order[r-1] is the person at rank r."""
        members = self.by_gender[self.gender[secret]]
        sims = self.vecs[members] @ self.vecs[secret]
        era = np.nan_to_num(np.clip(1 - np.abs(self.birth[members] - self.birth[secret]) / ERA_SPAN, 0, 1))
        sims = sims + ERA_WEIGHT * era
        sims[members == secret] = 9.0  # secret always first
        order = members[np.argsort(-sims, kind="stable")]
        rank = np.zeros(self.total, dtype=np.int32)
        rank[order] = np.arange(1, len(order) + 1)
        return rank, order

    def total_for(self, secret: int) -> int:
        return len(self.by_gender[self.gender[secret]])

    def rank_of(self, secret: int, idx: int) -> int:
        return int(self.ranks(secret)[0][idx])

    def at_rank(self, secret: int, r: int) -> int:
        return int(self.ranks(secret)[1][r - 1])

    def public(self, idx: int) -> dict:
        p = self.people[idx]
        return {"id": p["id"], "display_name": p["display_name"], "occupation": p["occupation"]}

    def describe(self, idx: int) -> str:
        """Final-10 clue, e.g. 'American actor in their 50s' or 'British singer, born in the 1940s (died 2016)'."""
        p = self.people[idx]
        nat = NATIONALITY.get(p.get("country") or "", p.get("country") or "")
        occ = (p.get("occupation") or "famous person").lower()
        who = f"{nat} {occ}".strip()
        who = who[0].upper() + who[1:]
        birth, death = p.get("birth"), p.get("death")
        if birth is None:
            return who
        if death is None:
            age = datetime.now(timezone.utc).year - birth
            return f"{who} in their {age // 10 * 10}s"
        return f"{who}, born in the {birth // 10 * 10}s (died {death})"
