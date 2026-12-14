"""Single source of truth for pipeline configuration."""
import os

# --- Model (swap here, then re-run 03_embed.py + smoke_test.py) ---
MODEL_NAME = "BAAI/bge-small-en-v1.5"
MAX_SEQ_LENGTH = 512
EMBED_PREFIX = ""            # same prefix for every person (symmetric comparison)
LONG_TEXT_MODE = "meanpool"  # "truncate" | "meanpool" (average ~CHUNK_WORDS chunks of the intro)
CHUNK_WORDS = 80             # meanpool chunk size, in words (whole sentences)
ADD_HEADER = True            # prepend "American basketball player, born 1963." to what gets embedded

# --- Pool ---
MIN_BIRTH_YEAR = 1900        # only people born in this year or later
POOL_SIZE = 12000            # guessable people (top by Pantheon HPI)
SECRET_POOL_SIZE = 1500      # secrets = the most-viewed people on Wikipedia (recognisable)
# Never pick these as the secret (they stay guessable). Edit freely.
SECRET_EXCLUDE_OCCUPATIONS = {"Extremist", "Mafioso", "Pornographic Actor", "Military Personnel", "Occultist"}
SECRET_EXCLUDE_NAMES = {
    # Nazi leadership / Holocaust perpetrators
    "Heinrich Himmler", "Adolf Eichmann", "Josef Mengele", "Reinhard Heydrich", "Martin Bormann",
    "Albert Speer", "Rudolf Höss", "Klaus Barbie", "Amon Göth", "Eva Braun", "Baldur von Schirach",
    "Rudolf Hess", "Hermann Göring", "Joseph Goebbels", "Ernst Kaltenbrunner", "Artur Axmann",
    "Otto Skorzeny", "Erhard Heiden", "Adolf Hitler",
    # mass atrocities
    "Pol Pot", "Saddam Hussein", "Idi Amin", "Slobodan Milošević", "Ratko Mladić", "Radovan Karadžić",
    "Nicolae Ceaușescu", "Augusto Pinochet", "Abu Bakr al-Baghdadi", "Osama bin Laden",
    # notorious sex offenders / killers
    "Jeffrey Epstein", "Ghislaine Maxwell", "Harvey Weinstein", "R. Kelly", "Mark David Chapman",
    "Lee Harvey Oswald", "Charles Manson", "Ted Bundy", "Jeffrey Dahmer",
}
FORCE_INCLUDE = ["Brad Pitt", "Angelina Jolie"]  # anchors must always be in the pool

# --- Wikipedia ---
WIKI_USER_AGENT = "BradOrAngelina/1.0 (hobby semantic guessing game)"
WIKI_RATE_LIMIT_RPS = 4
WIKI_WORKERS = 1             # parallel requests
WIKI_BATCH_SIZE = 20         # API caps exintro extracts at 20 per request
MIN_WORDS = 15

# --- Paths ---
REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CACHE_DIR = os.path.join(REPO_ROOT, "cache")
DATA_DIR = os.path.join(REPO_ROOT, "data")                  # intermediate files
ARTIFACT_DIR = os.path.join(REPO_ROOT, "backend", "data")  # people.json, embeddings.npy, meta.json (shipped)
PANTHEON_URL = "https://storage.googleapis.com/pantheon-public-data/person_2020_update.csv.bz2"
PANTHEON_CSV = os.path.join(DATA_DIR, "raw", "person.csv")
