"""Step 3 — Embed each person's text (one L2-normalised vector each) -> people.json, embeddings.npy, meta.json"""
import json, os
from datetime import datetime, timezone
import numpy as np
from config import *

def main():
    os.makedirs(ARTIFACT_DIR, exist_ok=True)
    from sentence_transformers import SentenceTransformer
    import torch
    people = json.load(open(os.path.join(DATA_DIR, "pool.json")))
    texts = {d["id"]: d for d in map(json.loads, open(os.path.join(DATA_DIR, "texts.jsonl")))}
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    model = SentenceTransformer(MODEL_NAME, device=device)
    model.max_seq_length = MAX_SEQ_LENGTH
    docs = [EMBED_PREFIX + texts[p["id"]]["text"] for p in people]

    if LONG_TEXT_MODE == "meanpool":
        vecs = []
        for d in docs:
            paras = [x for x in d.split(". ") if x.strip()] or [d]
            vecs.append(model.encode(paras, convert_to_numpy=True).mean(0))
        vecs = np.array(vecs)
    else:
        # sort by length for faster batching, then restore order
        order = np.argsort([len(d) for d in docs])
        enc = model.encode([docs[i] for i in order], batch_size=64, show_progress_bar=True, convert_to_numpy=True)
        vecs = np.empty_like(enc); vecs[order] = enc

    vecs = vecs.astype(np.float32)
    vecs /= np.linalg.norm(vecs, axis=1, keepdims=True)
    np.save(os.path.join(ARTIFACT_DIR, "embeddings.npy"), vecs)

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
               "long_text_mode": LONG_TEXT_MODE}, open(os.path.join(ARTIFACT_DIR, "meta.json"), "w"), indent=2)
    print("embeddings", vecs.shape)

if __name__ == "__main__":
    main()
