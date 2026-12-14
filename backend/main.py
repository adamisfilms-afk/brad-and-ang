import os, secrets
from datetime import date, datetime, timezone
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from scoring import Engine, fold

eng = Engine()
app = FastAPI(title="Brad or Angelina")
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(CORSMiddleware, allow_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
                   allow_methods=["*"], allow_headers=["*"])

ANCHORS = {"M": "Brad Pitt", "F": "Angelina Jolie"}  # the anchor reveals the secret's gender
ANCHOR_IDS = {g: next(p["id"] for p in eng.people if p["name"] == n) for g, n in ANCHORS.items()}
GENDER_WORD = {"M": "male", "F": "female"}


def secret(game: str) -> int:
    try:
        return eng.secret_for(game)
    except ValueError:
        raise HTTPException(400, "Unknown game")


def person(pid: str) -> int:
    if pid not in eng.index:
        raise HTTPException(404, "Not in the list")
    return eng.index[pid]


@app.get("/api/health")
def health():
    return {"status": "ok", "model": eng.meta["model_name"], "count": eng.total, "built_at": eng.meta["built_at"]}


@app.get("/api/people")
def people():
    """Compact list for client-side autocomplete: [id, display_name, occupation, folded search key, gender]."""
    return {"build": eng.meta["built_at"], "people": [
        [p["id"], p["display_name"], p["occupation"] or "", fold(p["display_name"]), p.get("gender") or ""]
        for p in eng.people]}


@app.get("/api/autocomplete")
def autocomplete(q: str, limit: int = Query(10, le=50)):
    f = fold(q.strip())
    if not f:
        return {"results": []}
    starts = [i for i, p in enumerate(eng.people) if fold(p["display_name"]).startswith(f)]
    words = [i for i, p in enumerate(eng.people) if i not in set(starts) and f" {f}" in " " + fold(p["display_name"])]
    return {"results": [eng.public(i) for i in (starts + words)[:limit]]}


@app.get("/api/daily")
def daily():
    d = datetime.now(timezone.utc).date()
    return {"game": f"d-{d.isoformat()}", "date": d.isoformat(), "number": eng.daily_number(d)}


@app.get("/api/practice")
def practice():
    return {"game": f"p-{secrets.token_urlsafe(8)}"}


@app.get("/api/start")
def start(game: str):
    """Which anchor this game uses. Brad Pitt = male secret, Angelina Jolie = female secret."""
    g = eng.gender[secret(game)]
    return {"gender": g, "anchorId": ANCHOR_IDS[g], "total": eng.total_for(secret(game))}


class Guess(BaseModel):
    game: str
    guessId: str


@app.post("/api/guess")
def guess(g: Guess):
    s, i = secret(g.game), person(g.guessId)
    r = eng.rank_of(s, i)
    if r == 0:
        raise HTTPException(422, f"{eng.people[i]['display_name']} is {GENDER_WORD.get(eng.gender[i], 'not eligible')}")
    return {**eng.public(i), "rank": r, "total": eng.total_for(s), "isWin": r == 1}


@app.get("/api/hint")
def hint(game: str, best: int = Query(0, ge=0), exclude: str = ""):
    """Contexto-style tip: reveal someone roughly halfway between your best rank and the answer."""
    s = secret(game)
    total = eng.total_for(s)
    best = best or 1000
    excluded = {eng.index[x] for x in exclude.split(",") if x in eng.index}
    target = max(2, best // 2) if best > 2 else 2
    r = target
    while r < total and eng.at_rank(s, r) in excluded:
        r += 1
    if r >= best and best > 2:  # nothing new above your best; walk down from 2
        r = 2
        while r < total and eng.at_rank(s, r) in excluded:
            r += 1
    i = eng.at_rank(s, r)
    return {**eng.public(i), "rank": r, "total": total, "isWin": False}


@app.get("/api/clue")
def clue(game: str, proof: str):
    """Final-10 clue about the secret ('American actor in their 50s').
    Only given once you've guessed someone ranked 2-10 (`proof` = that person's id)."""
    s = secret(game)
    r = eng.rank_of(s, person(proof))
    if not 1 <= r <= 10:
        raise HTTPException(403, "Get into the top 10 first")
    return {"clue": eng.describe(s)}


@app.get("/api/reveal")
def reveal(game: str, top: int = Query(100, le=500)):
    """Answer + closest list. Client calls this only after a win or give-up."""
    s = secret(game)
    return {"secret": eng.public(s),
            "closest": [{**eng.public(eng.at_rank(s, r)), "rank": r} for r in range(1, min(top, eng.total_for(s)) + 1)]}


# --- serve the built frontend (single deployable) ---
DIST = os.path.join(os.path.dirname(__file__), "..", "frontend", "dist")
if os.path.isdir(DIST):
    app.mount("/assets", StaticFiles(directory=os.path.join(DIST, "assets")), name="assets")

    @app.get("/{path:path}")
    def spa(path: str):
        f = os.path.join(DIST, path)
        return FileResponse(f if path and os.path.isfile(f) else os.path.join(DIST, "index.html"))
