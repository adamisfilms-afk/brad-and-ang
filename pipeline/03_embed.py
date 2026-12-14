"""Step 3 — Embed each person's text (one L2-normalised vector each) -> people.json, embeddings.npy, meta.json

What gets embedded, per person:
  header  "American basketball player, born 1963."   (ADD_HEADER: era + nationality from metadata)
  text    their cleaned Wikipedia intro

LONG_TEXT_MODE:
  "truncate"  header + intro as one passage (the opening sentences dominate)
  "meanpool"  intro split into ~CHUNK_WORDS chunks of whole sentences; each chunk is embedded
              with the header in front, and the chunk vectors are averaged. Every part of the
              intro (e.g. a later career in broadcasting) gets an equal say, and the header's
              era/nationality signal is present in every chunk.
"""
import json, os, re, sys
from datetime import datetime, timezone
import numpy as np
from config import *

sys.path.insert(0, os.path.join(REPO_ROOT, "backend"))
from scoring import NATIONALITY  # noqa: E402  (one shared country -> adjective table)

SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(])")


def header(p: dict) -> str:
    if not ADD_HEADER:
        return ""
    nat = NATIONALITY.get(p.get("country") or "", p.get("country") or "")
    occ = (p.get("occupation") or "").lower()
    who = " ".join(x for x in (nat, occ) if x) or "Person"
    life = ""
    if p.get("birth") is not None:
        life = f", born {p['birth']}" + (f", died {p['death']}" if p.get("death") is not None else "")
    return f"{who[0].upper() + who[1:]}{life}. "


def chunks(text: str) -> list[str]:
    out, cur, n = [], [], 0
    for s in SENTENCE.split(text):
        w = len(s.split())
        if cur and n + w > CHUNK_WORDS:
            out.append(" ".join(cur)); cur, n = [], 0
        cur.append(s); n += w
    if cur:
        out.append(" ".join(cur))
    return out or [text]


def main():
    os.makedirs(ARTIFACT_DIR, exist_ok=True)
    from sentence_transformers import SentenceTransformer
    import torch
    people = json.load(open(os.path.join(DATA_DIR, "pool.json")))
    texts = {d["id"]: d for d in map(json.loads, open(os.path.join(DATA_DIR, "texts.jsonl")))}
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    model = SentenceTransformer(MODEL_NAME, device=device)
    model.max_seq_length = MAX_SEQ_LENGTH

    # Build the passages: one per person (truncate) or several per person (meanpool)
    passages, owner = [], []
    for i, p in enumerate(people):
        h, t = header(p), texts[p["id"]]["text"]
        parts = chunks(t) if LONG_TEXT_MODE == "meanpool" else [t]
        for c in parts:
            passages.append(EMBED_PREFIX + h + c); owner.append(i)
    owner = np.array(owner)
    print(f"{len(passages):,} passages for {len(people):,} people (mode={LONG_TEXT_MODE}, header={ADD_HEADER})")
    print("example:", passages[owner.tolist().index(next(i for i, p in enumerate(people) if p['name'] == 'Charles Barkley'))][:160], "…")

    order = np.argsort([len(x) for x in passages])  # length-sorted batches are much faster
    enc = model.encode([passages[i] for i in order], batch_size=64, show_progress_bar=True, convert_to_numpy=True)
    pv = np.empty_like(enc); pv[order] = enc
    pv /= np.linalg.norm(pv, axis=1, keepdims=True)

    vecs = np.zeros((len(people), pv.shape[1]), dtype=np.float32)
    np.add.at(vecs, owner, pv)                       # sum each person's chunk vectors -> mean after normalising
    vecs /= np.linalg.norm(vecs, axis=1, keepdims=True)
    np.save(os.path.join(ARTIFACT_DIR, "embeddings.npy"), vecs.astype(np.float32))

    excluded = {p["id"] for p in people
                if p["occupation"] in SECRET_EXCLUDE_OCCUPATIONS or p["name"] in SECRET_EXCLUDE_NAMES}
    eligible = [p for p in sorted(people, key=lambda p: -p.get("views", 0)) if p["id"] not in excluded]
    secret_ids = {p["id"] for p in eligible[:SECRET_POOL_SIZE]}
    for p in people:
        p["text_source"] = texts[p["id"]]["source"]
        p["secret_ok"] = p["id"] in secret_ids
    print(f"secret pool: {len(secret_ids)} (excluded {len(excluded)} sensitive people from secrets)")
    json.dump(people, open(os.path.join(ARTIFACT_DIR, "people.json"), "w"), ensure_ascii=False)
    json.dump({"model_name": MODEL_NAME, "dim": int(vecs.shape[1]), "count": len(people),
               "secret_pool_size": SECRET_POOL_SIZE, "built_at": datetime.now(timezone.utc).isoformat(),
               "long_text_mode": LONG_TEXT_MODE, "add_header": ADD_HEADER, "chunk_words": CHUNK_WORDS},
              open(os.path.join(ARTIFACT_DIR, "meta.json"), "w"), indent=2)
    print("embeddings", vecs.shape)


if __name__ == "__main__":
    main()
